import math
import spacy


def load_spacy_model():
    try:
        return spacy.load("en_core_web_sm")
    except OSError:
        return spacy.blank("en")

nlp = load_spacy_model()


def segment_narrative(narrative: str, min_scenes: int = 3):
    narrative = narrative.strip()
    if not narrative:
        return []

    doc = nlp(narrative)
    sentences = [sent.text.strip() for sent in doc.sents if sent.text.strip()]
    if not sentences:
        sentences = [narrative]

    target_scenes = max(min_scenes, min(len(sentences), 5))
    raw_count = len(sentences)
    chunk_size = max(1, math.ceil(raw_count / target_scenes))

    scenes = []
    for idx in range(0, raw_count, chunk_size):
        block = sentences[idx: idx + chunk_size]
        if not block:
            continue
        scenes.append({
            "id": len(scenes) + 1,
            "title": block[0][:60],
            "text": " ".join(block),
            "sentences": block,
        })

    if len(scenes) < min_scenes and len(sentences) >= min_scenes:
        scenes = []
        for index in range(min_scenes):
            start = int(index * raw_count / min_scenes)
            end = int((index + 1) * raw_count / min_scenes)
            block = sentences[start:end] or [sentences[start]]
            scenes.append({
                "id": index + 1,
                "title": block[0][:60],
                "text": " ".join(block),
                "sentences": block,
            })

    return scenes
