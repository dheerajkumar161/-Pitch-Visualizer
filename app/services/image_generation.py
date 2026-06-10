import os
import io
import uuid
import base64
import urllib.parse
import requests
from pathlib import Path
from dotenv import load_dotenv

from PIL import Image, ImageDraw, ImageFont

load_dotenv()

try:
    import google.generativeai as genai
except ImportError:
    genai = None

try:
    from stability_sdk import client as stability_client
except ImportError:
    stability_client = None

try:
    from diffusers import StableDiffusionPipeline, AutoPipelineForText2Image
    import torch
except ImportError:
    StableDiffusionPipeline = None
    AutoPipelineForText2Image = None
    torch = None

IMAGE_ROOT = Path(__file__).resolve().parent.parent / "static" / "generated"
IMAGE_ROOT.mkdir(parents=True, exist_ok=True)


def _save_image_bytes(image_bytes: bytes, filename: str) -> str:
    path = IMAGE_ROOT / filename
    path.write_bytes(image_bytes)
    return str(path)


def _safe_filename(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}.png"


class BaseImageProvider:
    def generate(self, prompt: str, filename: str) -> str:
        raise NotImplementedError()


class PlaceholderProvider(BaseImageProvider):
    def generate(self, prompt: str, filename: str) -> str:
        # Determine color scheme based on prompt keywords
        prompt_lower = prompt.lower()
        
        # Color schemes for different emotions/tones
        if any(word in prompt_lower for word in ["growth", "success", "revenue", "positive", "winning", "achieve"]):
            bg_colors = [(20, 100, 60), (40, 150, 80), (60, 200, 100), (100, 240, 150)]
            accent = (76, 175, 80)  # Green
            text_color = (240, 255, 240)
        elif any(word in prompt_lower for word in ["challenge", "problem", "crisis", "urgent", "critical"]):
            bg_colors = [(100, 30, 30), (150, 40, 40), (180, 60, 60), (220, 100, 100)]
            accent = (255, 87, 51)  # Red-Orange
            text_color = (255, 245, 230)
        elif any(word in prompt_lower for word in ["innovation", "technology", "digital", "smart", "ai"]):
            bg_colors = [(20, 80, 150), (40, 120, 200), (60, 150, 230), (100, 180, 255)]
            accent = (66, 165, 245)  # Blue
            text_color = (240, 248, 255)
        elif any(word in prompt_lower for word in ["partnership", "collaboration", "team", "together"]):
            bg_colors = [(80, 40, 120), (120, 60, 180), (150, 90, 210), (180, 130, 240)]
            accent = (171, 71, 188)  # Purple
            text_color = (245, 240, 255)
        else:
            # Default: Professional blue
            bg_colors = [(20, 40, 80), (30, 70, 130), (40, 100, 180), (56, 189, 248)]
            accent = (100, 200, 255)  # Cyan
            text_color = (240, 248, 255)
        
        # Create image with gradient background
        image = Image.new("RGB", (1024, 1024), color=bg_colors[0])
        draw = ImageDraw.Draw(image)
        
        # Draw gradient effect
        for i, color in enumerate(bg_colors):
            y_start = i * 256
            draw.rectangle([(0, y_start), (1024, y_start + 256)], fill=color)
        
        # Add decorative accent bar at top
        draw.rectangle([(0, 0), (1024, 15)], fill=accent)
        
        # Add decorative circle in corner
        circle_x, circle_y = 950, 50
        circle_radius = 60
        draw.ellipse(
            [(circle_x - circle_radius, circle_y - circle_radius), 
             (circle_x + circle_radius, circle_y + circle_radius)],
            fill=accent,
            outline=accent
        )
        
        # Add semi-transparent dark overlay for text area
        overlay_img = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
        overlay_draw = ImageDraw.Draw(overlay_img)
        overlay_draw.rectangle([(40, 250), (984, 720)], fill=(0, 0, 0, 180))
        image.paste(overlay_img, (0, 0), overlay_img)
        
        # Load fonts
        try:
            title_font = ImageFont.truetype("arial.ttf", 64)
            subtitle_font = ImageFont.truetype("arial.ttf", 32)
            text_font = ImageFont.truetype("arial.ttf", 22)
        except Exception:
            title_font = ImageFont.load_default()
            subtitle_font = ImageFont.load_default()
            text_font = ImageFont.load_default()
        
        # Draw accent line
        draw.rectangle([(40, 150), (200, 160)], fill=accent)
        
        # Draw title
        draw.text((60, 80), "STORYBOARD", fill=accent, font=title_font)
        
        # Draw main prompt text (truncated and wrapped)
        prompt_lines = prompt[:300].split(". ")
        y_position = 280
        for i, line in enumerate(prompt_lines[:4]):  # Limit to 4 lines
            if y_position > 680:
                break
            if line.strip():
                line_text = line.strip() + ("." if not line.strip().endswith(".") else "")
                draw.multiline_text((60, y_position), line_text, fill=text_color, font=text_font, spacing=8)
                y_position += 100
        
        # Add footer with scene marker
        draw.rectangle([(40, 750), (984, 850)], fill=accent)
        footer_y = 770
        draw.text((60, footer_y), "Pitch Visualizer", fill=bg_colors[0], font=subtitle_font)
        
        # Save image
        output_path = IMAGE_ROOT / filename
        image.save(output_path, format="PNG")
        return str(output_path)


class GeminiProvider(BaseImageProvider):
    def generate(self, prompt: str, filename: str) -> str:
        # Note: Gemini API does not support image generation directly
        # Using Pollinations or Placeholder as fallback.
        raise NotImplementedError("Gemini API does not support direct image generation.")


class StabilityProvider(BaseImageProvider):
    def generate(self, prompt: str, filename: str) -> str:
        if stability_client is None:
            raise RuntimeError("Stability provider is not installed")
        api_key = os.getenv("STABILITY_API_KEY")
        if not api_key:
            raise RuntimeError("STABILITY_API_KEY is not configured")
        stability_api = stability_client.StabilityInference(key=api_key, engine="stable-diffusion-v1", verbose=False)
        result = stability_api.generate(prompt=prompt, width=1024, height=1024, samples=1)
        image_bytes = result.images[0].read()
        return _save_image_bytes(image_bytes, filename)


class HuggingFaceProvider(BaseImageProvider):
    _pipeline = None

    def generate(self, prompt: str, filename: str) -> str:
        if StableDiffusionPipeline is None or torch is None:
            raise RuntimeError("Hugging Face Diffusers provider is not installed")
        
        # Singleton pattern to only load model once
        if HuggingFaceProvider._pipeline is None:
            model_name = os.getenv("HF_MODEL_NAME", "runwayml/stable-diffusion-v1-5")
            print(f"Loading local Hugging Face model: {model_name}...")
            
            # Determine device and dtype
            if torch.cuda.is_available():
                device = "cuda"
                dtype = torch.float16
                print("CUDA is available! Loading model on GPU in float16 mode.")
            else:
                device = "cpu"
                dtype = torch.float32
                print("CUDA is not available. Loading model on CPU in float32 mode.")

            # Optional token
            token = os.getenv("HF_API_TOKEN")
            kwargs = {}
            if token:
                kwargs["use_auth_token"] = token
            
            try:
                if AutoPipelineForText2Image is not None:
                    pipe = AutoPipelineForText2Image.from_pretrained(
                        model_name,
                        torch_dtype=dtype,
                        **kwargs
                    )
                else:
                    pipe = StableDiffusionPipeline.from_pretrained(
                        model_name,
                        torch_dtype=dtype,
                        **kwargs
                    )
            except Exception as e:
                print(f"Failed to load with standard parameters, trying StableDiffusionPipeline: {e}")
                pipe = StableDiffusionPipeline.from_pretrained(
                    model_name,
                    torch_dtype=dtype,
                    **kwargs
                )
                
            pipe = pipe.to(device)
            HuggingFaceProvider._pipeline = (pipe, device, model_name)
        
        pipe, device, model_name = HuggingFaceProvider._pipeline
        
        # Configure inference settings based on model type
        is_turbo = "turbo" in model_name.lower() or "schnell" in model_name.lower()
        if is_turbo:
            steps = 4
            guidance_scale = 1.5
            print(f"Running inference using SD-Turbo settings (4 steps, guidance_scale=1.5) for prompt: {prompt}")
        else:
            steps = 20
            guidance_scale = 7.5
            print(f"Running inference using standard settings (20 steps, guidance_scale=7.5) for prompt: {prompt}")
        
        negative_prompt = """
        blurry, low quality, text, watermark, logo, duplicate people, distorted faces, extra fingers, cartoon, drawing, painting
        """
        
        # Consistent seed generator
        generator = torch.Generator(device=device).manual_seed(42)
        
        # Run inference
        with torch.no_grad():
            image = pipe(
                prompt=prompt,
                negative_prompt=negative_prompt,
                generator=generator,
                num_inference_steps=steps,
                guidance_scale=guidance_scale
            ).images[0]
            
        output_path = IMAGE_ROOT / filename
        image.save(output_path)
        print(f"Image saved successfully to {output_path}")
        return str(output_path)


class PollinationsProvider(BaseImageProvider):
    def generate(self, prompt: str, filename: str) -> str:
        encoded_prompt = urllib.parse.quote(prompt)
        import time
        max_retries = 5
        delay = 2
        
        # We try to load the image from Pollinations with retries
        for attempt in range(max_retries):
            try:
                url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=1024&height=1024&nologo=true&private=true"
                # Add standard browser User-Agent to avoid blocks
                headers = {
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                }
                response = requests.get(url, headers=headers, timeout=30)
                
                if response.status_code == 200:
                    return _save_image_bytes(response.content, filename)
                elif response.status_code in (402, 429):
                    print(f"Pollinations returned status {response.status_code} (busy/rate-limited). Retrying in {delay}s... (Attempt {attempt+1}/{max_retries})")
                    time.sleep(delay)
                    delay *= 1.5
                else:
                    raise RuntimeError(f"Pollinations API returned status {response.status_code}")
            except Exception as e:
                if attempt == max_retries - 1:
                    raise e
                print(f"Pollinations attempt {attempt+1} failed: {e}. Retrying in {delay}s...")
                time.sleep(delay)
                delay *= 1.5
                
        raise RuntimeError("Max retries exceeded for Pollinations API")


class OpenAIProvider(BaseImageProvider):
    def generate(self, prompt: str, filename: str) -> str:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY is not configured")
        
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        data = {
            "model": "dall-e-3",
            "prompt": prompt,
            "n": 1,
            "size": "1024x1024",
            "response_format": "b64_json"
        }
        response = requests.post(
            "https://api.openai.com/v1/images/generations",
            json=data,
            headers=headers,
            timeout=60
        )
        if response.status_code != 200:
            raise RuntimeError(f"OpenAI API error: {response.text}")
        
        res_json = response.json()
        b64_data = res_json["data"][0]["b64_json"]
        image_bytes = base64.b64decode(b64_data)
        return _save_image_bytes(image_bytes, filename)


class ImageGenerator:
    def __init__(self, provider_name: str = None):
        self.provider_name = (provider_name or os.getenv("IMAGE_PROVIDER", "pollinations")).lower()
        self.provider = self._get_provider()

    def _get_provider(self) -> BaseImageProvider:
        if self.provider_name == "gemini":
            return GeminiProvider()
        if self.provider_name == "stability":
            return StabilityProvider()
        if self.provider_name in ("huggingface", "hf", "diffusers"):
            return HuggingFaceProvider()
        if self.provider_name == "openai":
            return OpenAIProvider()
        if self.provider_name == "pollinations":
            return PollinationsProvider()
        return PlaceholderProvider()

    def generate_image(self, prompt: str, scene_id: int) -> str:
        filename = _safe_filename(f"scene_{scene_id}")
        
        # 1. Try primary provider
        try:
            return self.provider.generate(prompt, filename)
        except Exception as e:
            print(f"Primary image provider '{self.provider_name}' failed: {e}")
            
            # 2. Try Pollinations as fallback if primary wasn't Pollinations
            if not isinstance(self.provider, PollinationsProvider):
                try:
                    print("Falling back to Pollinations provider...")
                    return PollinationsProvider().generate(prompt, filename)
                except Exception as pe:
                    print(f"Pollinations fallback failed: {pe}")
            
            # 3. Ultimate fallback: Placeholder
            print("Falling back to Placeholder provider...")
            return PlaceholderProvider().generate(prompt, filename)

