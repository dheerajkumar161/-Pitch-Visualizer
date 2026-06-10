import random

CAMERA_NOTES = [
    "Wide Shot",
    "Close-Up",
    "Medium Shot",
    "Overhead Perspective",
    "Hero Angle",
]

LIGHTING_NOTES = [
    "Golden Hour",
    "Soft Studio Glow",
    "High Contrast",
    "Warm Ambient Light",
    "Balanced Cinematic Lighting",
]

EMOTIONS = [
    "Confidence",
    "Relief",
    "Determination",
    "Inspiration",
    "Success",
    "Focus",
]

FOCUS_NOTES = [
    "Customer celebrating improved results",
    "Team collaborating on a strategic launch",
    "Leader solving a key business challenge",
    "Product driving customer confidence",
    "Story of transformation and momentum",
]


def generate_director_notes(scene_text: str, style: str) -> dict:
    keywords = scene_text.lower()
    emotion = "Success" if "success" in keywords or "improve" in keywords else "Determination"
    if "challenge" in keywords or "problem" in keywords:
        emotion = "Tension"
    if "celebrate" in keywords or "win" in keywords:
        emotion = "Joy"

    return {
        "camera": random.choice(CAMERA_NOTES),
        "lighting": random.choice(LIGHTING_NOTES),
        "emotion": emotion,
        "focus": random.choice(FOCUS_NOTES),
    }
