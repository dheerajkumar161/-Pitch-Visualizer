import os
import io
import json
import asyncio
from fastapi import APIRouter, Request, Form
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from dotenv import load_dotenv
from app.services.segmentation import segment_narrative
from app.services.story_analysis import analyze_story
from app.services.story_bible import StoryBible
from app.services.prompt_engineering import build_scene_prompts
from app.services.image_generation import ImageGenerator
from app.services.director_mode import generate_director_notes
from app.services.impact_scoring import score_story
from app.services.export_service import build_json_payload, build_pdf_bytes

load_dotenv()


router = APIRouter()
TEMPLATES_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "templates"))
templates = Jinja2Templates(directory=TEMPLATES_DIR)
IMAGE_DIRECTORY = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "static", "generated"))
STATIC_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "static"))
os.makedirs(IMAGE_DIRECTORY, exist_ok=True)


class GenerateRequest(BaseModel):
    narrative: str
    style: str = "Cinematic"


STYLE_OPTIONS = [
    "Cinematic film",
    "Digital art",
    "B&W storyboard sketch",
    "3D render",
    "Watercolor",
    "Corporate flat"
]


@router.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse("home.html", {"request": request, "styles": STYLE_OPTIONS})


@router.post("/generate", response_class=HTMLResponse)
def generate(request: Request, narrative: str = Form(""), style: str = Form("Cinematic")):
    narrative = narrative.strip()
    if not narrative:
        return templates.TemplateResponse(
            "home.html",
            {"request": request, "styles": STYLE_OPTIONS, "error": "Please enter a narrative with 3 to 10 sentences."},
        )

    scenes = segment_narrative(narrative)
    analysis = analyze_story(narrative)
    bible = StoryBible.from_analysis(narrative, style, analysis)
    prompts = build_scene_prompts(scenes, bible, analysis)

    image_generator = ImageGenerator()
    storyboard_scenes = []
    for scene, prompt in zip(scenes, prompts):
        image_path = image_generator.generate_image(prompt, scene["id"])
        relative_path = "/static" + os.path.abspath(image_path).replace(STATIC_ROOT, "").replace("\\", "/")
        director_notes = generate_director_notes(scene["text"], style)
        storyboard_scenes.append(
            {
                "id": scene["id"],
                "title": scene["title"],
                "text": scene["text"],
                "prompt": prompt,
                "image_path": relative_path,
                "director_notes": director_notes,
            }
        )

    scores = score_story(narrative)
    summary = {
        "summary_sentence": f"{analysis['main_character']} turns a business challenge into a clear, visual story about growth and outcome.",
        "takeaways": [
            f"Keep the customer problem front and center.",
            f"Use consistent visual style to reinforce trust.",
            f"Show the solution and outcome clearly in every scene.",
        ],
        "sales_message": f"Transform your pitch into a memorable storyboard that shows the business value behind every step.",
    }

    context = {
        "request": request,
        "narrative": narrative,
        "style": style,
        "analysis": analysis,
        "bible": bible.to_dict(),
        "scenes": storyboard_scenes,
        "scores": scores,
        "summary": summary,
    }

    return templates.TemplateResponse("storyboard.html", context)


@router.post("/export/json", response_class=JSONResponse)
def export_json(payload: dict):
    return JSONResponse(content=build_json_payload(payload), headers={"Content-Disposition": "attachment; filename=storyboard.json"})


@router.post("/export/pdf")
def export_pdf(payload: dict):
    pdf_data = build_pdf_bytes(payload)
    return StreamingResponse(
        io.BytesIO(pdf_data),
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=storyboard.pdf"},
    )


@router.post("/api/generate-stream")
async def generate_stream(request: GenerateRequest):
    narrative = request.narrative.strip()
    style = request.style

    async def event_generator():
        try:
            # 1. Segment narrative
            scenes = segment_narrative(narrative)
            if not scenes:
                yield f"data: {json.dumps({'event': 'error', 'message': 'Could not segment narrative.'})}\n\n"
                return

            # 2. Analyze story
            analysis = analyze_story(narrative)

            # 3. Create story bible
            bible = StoryBible.from_analysis(narrative, style, analysis)

            # Send initial structure immediately so UI can display placeholder panels
            init_data = {
                "event": "init",
                "scenes": [
                    {
                        "id": scene["id"],
                        "title": scene["title"],
                        "text": scene["text"]
                    } for scene in scenes
                ],
                "bible": bible.to_dict(),
                "analysis": analysis
            }
            yield f"data: {json.dumps(init_data)}\n\n"
            await asyncio.sleep(0.05)

            # 4. Generate prompts, images, and notes one by one
            image_generator = ImageGenerator()
            storyboard_scenes = []

            for scene in scenes:
                # Refine prompt for this scene
                from app.services.prompt_engineering import generate_scene_prompt
                prompt = await asyncio.to_thread(generate_scene_prompt, scene, bible, analysis)

                # Send the prompt refined event
                yield f"data: {json.dumps({'event': 'prompt_refined', 'scene_id': scene['id'], 'prompt': prompt})}\n\n"
                await asyncio.sleep(0.05)

                # Generate image for this prompt
                try:
                    # Run image generation in a background thread to prevent blocking
                    image_path = await asyncio.to_thread(image_generator.generate_image, prompt, scene["id"])
                    relative_path = "/static" + os.path.abspath(image_path).replace(STATIC_ROOT, "").replace("\\", "/")
                except Exception as ie:
                    print(f"Failed to generate image for scene {scene['id']}: {ie}")
                    relative_path = ""

                # Generate director notes
                director_notes = generate_director_notes(scene["text"], style)

                scene_data = {
                    "id": scene["id"],
                    "title": scene["title"],
                    "text": scene["text"],
                    "prompt": prompt,
                    "image_path": relative_path,
                    "director_notes": director_notes
                }
                storyboard_scenes.append(scene_data)

                # Send scene completion event
                yield f"data: {json.dumps({'event': 'scene_complete', 'scene_id': scene['id'], 'scene': scene_data})}\n\n"
                await asyncio.sleep(0.05)

            # 5. Build final impact scores and summary
            scores = score_story(narrative)
            summary = {
                "summary_sentence": f"{analysis['main_character']} turns a business challenge into a clear, visual story about growth and outcome.",
                "takeaways": [
                    "Keep the customer problem front and center.",
                    "Use consistent visual style to reinforce trust.",
                    "Show the solution and outcome clearly in every scene."
                ],
                "sales_message": "Transform your pitch into a memorable storyboard that shows the business value behind every step."
            }

            final_data = {
                "event": "complete",
                "scores": scores,
                "summary": summary,
                "scenes": storyboard_scenes
            }
            yield f"data: {json.dumps(final_data)}\n\n"

        except Exception as e:
            import traceback
            traceback.print_exc()
            yield f"data: {json.dumps({'event': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")

