import re


def build_score(value: int, label: str, narrative: str) -> dict:
    explanation = {
        "Clarity": "The story is organized and easy to follow.",
        "Emotional Impact": "The narrative uses emotion and momentum to connect with the audience.",
        "Persuasiveness": "The story includes a clear problem and compelling solution.",
        "Business Value": "The pitch highlights measurable impact and strategic value.",
    }.get(label, "This score evaluates an important storytelling dimension.")
    return {
        "label": label,
        "score": max(0, min(100, value)),
        "explanation": explanation,
    }


def score_story(narrative: str) -> list:
    words = narrative.split()
    length = max(1, len(words))
    clauses = len(re.findall(r"[\.\!\?]", narrative))
    clarity = min(100, 40 + clauses * 10)
    emotional_impact = min(100, 30 + sum(1 for token in ["joy", "challenge", "success", "hope", "confidence", "relief"] if token in narrative.lower()) * 15)
    persuasiveness = min(100, 30 + int(length / 2))
    business_value = min(100, 30 + sum(1 for token in ["growth", "ROI", "revenue", "save", "scale", "efficiency", "productivity"] if token in narrative.lower()) * 18)

    return [
        build_score(clarity, "Clarity", narrative),
        build_score(emotional_impact, "Emotional Impact", narrative),
        build_score(persuasiveness, "Persuasiveness", narrative),
        build_score(business_value, "Business Value", narrative),
    ]
