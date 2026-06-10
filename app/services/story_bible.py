import re
import spacy
from .story_analysis import extract_main_character


def load_spacy_model():
    try:
        return spacy.load("en_core_web_sm")
    except OSError:
        return spacy.blank("en")

nlp = load_spacy_model()


class StoryBible:
    def __init__(self, characters, locations, visual_style, attributes):
        self.characters = characters
        self.locations = locations
        self.visual_style = visual_style
        self.attributes = attributes

    @classmethod
    def from_analysis(cls, narrative: str, style: str, analysis: dict):
        characters = [analysis.get("main_character") or "The protagonist"]
        locations = cls.extract_locations(narrative)
        attributes = cls.extract_attributes(narrative)
        visual_style = style or "Cinematic"
        return cls(characters, locations, visual_style, attributes)

    @staticmethod
    def extract_locations(text: str):
        doc = nlp(text)
        places = [ent.text for ent in doc.ents if ent.label_ in ("GPE", "LOC", "FAC")]
        if places:
            return list(dict.fromkeys(places))
        candidates = re.findall(r"(?:office|boardroom|conference room|lab|retail space|studio|digital workspace|headquarters)", text, flags=re.I)
        return [c.title() for c in candidates] if candidates else ["a modern business environment"]

    @staticmethod
    def extract_attributes(text: str):
        attributes = set()
        lower = text.lower()
        for keyword in ["innovative", "bold", "trustworthy", "human-centered", "agile", "strategic", "customer-centric"]:
            if keyword in lower:
                attributes.add(keyword.title())
        if not attributes:
            attributes = {"Innovative", "Confident", "Professional"}
        return list(attributes)

    def to_dict(self):
        return {
            "characters": self.characters,
            "locations": self.locations,
            "visual_style": self.visual_style,
            "attributes": self.attributes,
        }
