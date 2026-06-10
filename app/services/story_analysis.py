import re
import spacy


def load_spacy_model():
    try:
        return spacy.load("en_core_web_sm")
    except OSError:
        return spacy.blank("en")

nlp = load_spacy_model()

EMOTION_KEYWORDS = {
    "optimistic": ["excited", "energized", "optimistic", "confident", "hopeful"],
    "frustrated": ["frustrated", "struggle", "challenge", "pain", "difficult"],
    "relieved": ["relieved", "resolved", "solved", "resolved", "safe"],
    "inspired": ["inspired", "motivated", "aspirational", "visionary"],
}


def extract_main_character(text: str) -> str:
    doc = nlp(text)
    candidates = [ent.text for ent in doc.ents if ent.label_ in ("PERSON", "ORG")]
    if candidates:
        return candidates[0]

    pronouns = re.findall(r"\b(our team|we|the team|the customer|the founder|the leader|the startup)\b", text, flags=re.I)
    if pronouns:
        return pronouns[0].title()

    noun_chunks = [chunk.text for chunk in doc.noun_chunks if len(chunk.text.split()) < 5]
    return noun_chunks[0] if noun_chunks else "The protagonist"


def extract_business_problem(text: str) -> str:
    problem_phrases = re.findall(r"(?:challenge|problem|pain|obstacle|barrier|issue|bottleneck|risk)[^\.\n]*(?:\.|$)", text, flags=re.I)
    if problem_phrases:
        return problem_phrases[0].strip().rstrip(".")
    sentences = [sent.text.strip() for sent in nlp(text).sents if sent.text.strip()]
    return sentences[0] if sentences else "A critical business challenge"


def extract_key_action(text: str) -> str:
    action_phrases = re.findall(r"(?:help|enable|transform|launch|accelerate|simplify|modernize|reduce|expand|grow)[^\.\n]*(?:\.|$)", text, flags=re.I)
    if action_phrases:
        return action_phrases[0].strip().rstrip(".")
    return "Takes decisive action to change the outcome"


def extract_resolution(text: str) -> str:
    resolution_phrases = re.findall(r"(?:result|outcome|deliver|achieve|complete|secure|win|unlock)[^\.\n]*(?:\.|$)", text, flags=re.I)
    if resolution_phrases:
        return resolution_phrases[-1].strip().rstrip(".")
    return "The team finds a compelling resolution that drives progress"


def extract_outcome(text: str) -> str:
    outcome_phrases = re.findall(r"(?:increase|decrease|improve|boost|save|grow|scale|win|deliver)[^\.\n]*(?:\.|$)", text, flags=re.I)
    if outcome_phrases:
        return outcome_phrases[-1].strip().rstrip(".")
    sentences = [sent.text.strip() for sent in nlp(text).sents if sent.text.strip()]
    return sentences[-1] if sentences else "A measurable business outcome"


def detect_emotional_tone(text: str) -> str:
    lower = text.lower()
    for tone, keywords in EMOTION_KEYWORDS.items():
        if any(keyword in lower for keyword in keywords):
            return tone.title()
    return "Balanced"


def analyze_story(narrative: str) -> dict:
    narrative = narrative.strip()
    return {
        "main_character": extract_main_character(narrative),
        "business_problem": extract_business_problem(narrative),
        "key_action": extract_key_action(narrative),
        "resolution": extract_resolution(narrative),
        "outcome": extract_outcome(narrative),
        "emotional_tone": detect_emotional_tone(narrative),
    }
