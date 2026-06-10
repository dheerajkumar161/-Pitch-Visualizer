import os
import random
import re
import spacy
try:
    from google import genai
except ImportError:
    genai = None
from .story_bible import StoryBible



def load_spacy_model():
    try:
        return spacy.load("en_core_web_sm")
    except OSError:
        return spacy.blank("en")

nlp = load_spacy_model()

STYLE_TAGS = {
    "Cinematic film": "cinematic realism movie still, detailed film grain, dramatic lighting",
    "Digital art": "vibrant digital art illustration, concept art style",
    "B&W storyboard sketch": "black and white hand-drawn pencil storyboard sketch, rough sketch lines, concept sketch",
    "3D render": "smooth 3D character render, pixar style, octane render style, highly detailed 3D",
    "Watercolor": "expressive watercolor painting, wet-on-wet watercolor technique",
    "Corporate flat": "clean flat design illustration, modern vector art, corporate illustration style"
}

CAMERA_ANGLES = [
    "wide shot",
    "close-up",
    "medium shot",
    "overhead view",
    "dynamic angle",
    "hero perspective",
]

MOODS = [
    "hopeful", "determined", "inspired", "confident", "focused", "uplifting",
]

LIGHTING = [
    "cinematic lighting", "golden hour glow", "soft studio lighting", "high contrast lighting",
]


def extract_scene_action(scene_text: str) -> str:
    doc = nlp(scene_text)
    verbs = [token.lemma_ for token in doc if token.pos_ == "VERB"]
    if verbs:
        return f"{verbs[0]} and drive momentum"
    return "moves the narrative forward"


def truncate_prompt(prompt: str, max_words: int = 60) -> str:
    words = prompt.replace("\n", " ").split()
    return " ".join(words[:max_words])


def get_character_description(bible: StoryBible) -> str:
    character = bible.characters[0] if bible.characters else "The protagonist"
    if "sarah" in character.lower():
        return (
            "Sarah, 32 year old Indian woman, brown skin, black shoulder-length hair, "
            "wearing a beige bakery apron, same character in all storyboard panels"
        )
    else:
        attrs = ", ".join(bible.attributes) if bible.attributes else "professional"
        return f"{character}, same character in all storyboard panels, {attrs}"


def refine_prompt_with_gemini(scene_text: str, style: str, bible: StoryBible, analysis: dict) -> str:
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key or not genai:
        return None
    try:
        client = genai.Client(api_key=api_key)
        
        char_desc = ", ".join(bible.characters) if bible.characters else "protagonist"
        loc_desc = ", ".join(bible.locations) if bible.locations else "modern environment"
        attr_desc = ", ".join(bible.attributes) if bible.attributes else "professional"
        
        prompt = (
            f"You are a professional storyboard director. Refine the following scene sentence "
            f"from a pitch deck into an extremely descriptive keyword-based visual prompt for an image generator (DALL-E 3 or SDXL).\n\n"
            f"Scene Text: \"{scene_text}\"\n"
            f"Art Style: {style}\n"
            f"Characters (for consistency): {char_desc}\n"
            f"Locations (for consistency): {loc_desc}\n"
            f"Attributes/Mood: {attr_desc}\n\n"
            f"Instructions:\n"
            f"1. Make it a concise, keyword-based prompt. Focus on key visual elements: subject, age/ethnicity, clothing, setting, expressions, lighting, style keywords.\n"
            f"2. Keep it under 60 words total to prevent prompt truncation.\n"
            f"3. Strictly adhere to the requested art style ({style}).\n"
            f"4. Do NOT output conversational text, intro, or markdown. Output ONLY the raw keyword-based prompt text."
        )
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )
        if response and response.text:
            return response.text.strip()
    except Exception as e:
        print(f"Gemini prompt refinement failed: {e}")
    return None


def normalize_scene_text_with_spacy(text: str, character: str) -> str:
    if not character or character == "The protagonist":
        return text
    doc = nlp(text)
    words = []
    for token in doc:
        token_text = token.text
        # Replace personal pronoun subjects referring to the character
        if token.lemma_.lower() in ("she", "he", "they", "we", "i", "you") and token.tag_ == "PRP":
            if token.ent_type_ == "":
                token_text = character
        # Replace possessive pronouns
        elif token.lemma_.lower() in ("her", "his", "their", "our", "my", "your") and token.tag_ == "PRP$":
            token_text = f"{character}'s"
        # Replace personal pronoun objects
        elif token.lemma_.lower() in ("her", "him", "them", "us", "me") and token.tag_ == "PRP":
            token_text = character
        
        words.append(token_text + token.whitespace_)
    
    result = "".join(words).strip()
    if result:
        result = result[0].upper() + result[1:]
    return result


def generate_scene_prompt(scene: dict, bible: StoryBible, analysis: dict) -> str:
    character_desc = get_character_description(bible)
    style = STYLE_TAGS.get(bible.visual_style, bible.visual_style)
    
    # 1. Try Gemini prompt refinement
    refined = refine_prompt_with_gemini(scene["text"], bible.visual_style, bible, analysis)
    if refined:
        final_prompt = f"{character_desc}, {refined}, cinematic storyboard frame, {style}, high detail"
        return truncate_prompt(final_prompt)

    # 2. Fall back to local rule-based prompt generator
    character = bible.characters[0] if bible.characters else "The protagonist"
    environment = bible.locations[0] if bible.locations else "a modern business environment"
    
    # Call our new spacy normalizer on scene["text"]
    scene_desc = normalize_scene_text_with_spacy(scene["text"], character)
    
    emotion = analysis.get("emotional_tone", "Balanced")
    mood = random.choice(MOODS)
    camera_angle = random.choice(CAMERA_ANGLES)
    
    final_prompt = (
        f"{character_desc}, {scene_desc}, in {environment}, conveying a {emotion} and {mood} mood, "
        f"{random.choice(LIGHTING)}, {camera_angle}, detailed composition, highly detailed, {style}, consistent artwork."
    )
    return truncate_prompt(final_prompt)


def build_scene_prompts(scenes: list, bible: StoryBible, analysis: dict) -> list:
    return [generate_scene_prompt(scene, bible, analysis) for scene in scenes]

