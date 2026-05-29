# backend/nlp/intent_extractor.py
# Purpose: spaCy + rule-based NLP constraint extraction (demo mode, no GPU)
# Author: ArchVastu Team | Date: 2026-05-27

"""Extract architectural constraints from natural language using spaCy EntityRuler."""

from __future__ import annotations

import re
from typing import List, Optional, Tuple

from models.schemas import ExtractedConstraints
from nlp.preprocessing import preprocess
from nlp.validator import validate_constraints

try:
    import spacy
    from spacy.language import Language
    SPACY_AVAILABLE = True
except ImportError:
    SPACY_AVAILABLE = False
    Language = None  # type: ignore

_nlp: Optional["Language"] = None

BHK_PATTERNS = [
    (r"\b(\d)\s*[-]?\s*bhk\b", lambda m: int(m.group(1))),
    (r"\b(\d)\s*bedroom", lambda m: int(m.group(1))),
    (r"\b(\d)\s*bedrooms", lambda m: int(m.group(1))),
    (r"\b(one|two|three|four|five)\s*bedroom", lambda m: {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5}[m.group(1)]),
    (r"\bsingle\s+bedroom\b", lambda m: 1),
    (r"\bdouble\s+bedroom\b", lambda m: 2),
]

ORIENTATION_PATTERNS = [
    (r"\b(north|south|east|west)[\s-]*facing\b", 1),
    (r"\b(north|south|east|west)\s+entrance\b", 1),
    (r"\b(north|south|east|west)\s+main\s+door\b", 1),
    (r"\b(north|south|east|west)\s+side\s+main\s+door\b", 1),
    (r"\b(northeast|northwest|southeast|southwest)[\s-]*facing\b", 1),
    (r"\bentrance\s+(?:should\s+be\s+)?(north|south|east|west)\b", 1),
]

STYLE_KEYWORDS = {
    "modern": "modern", "contemporary": "contemporary", "traditional": "traditional",
    "classic": "classic", "minimalist": "minimalist", "luxury": "luxury",
    "villa": "villa", "apartment": "apartment",
}

ROOM_KEYWORDS = {
    "pooja_room": ["pooja room", "puja room", "mandir", "pooja", "puja"],
    "balcony": ["balcony", "terrace"],
    "study_room": ["study room", "office room"],
    "servant_quarters": ["servant quarters", "servant room"],
    "garden": ["garden"],
    "garage": ["garage", "parking"],
    "store_room": ["store room", "utility room"],
    "dining_room": ["dining room", "dining"],
    "living_room": ["living room", "drawing room", "hall"],
}


def _load_spacy() -> Optional["Language"]:
    """Load spaCy model with custom EntityRuler patterns."""
    global _nlp
    if _nlp is not None:
        return _nlp
    if not SPACY_AVAILABLE:
        return None
    try:
        nlp = spacy.load("en_core_web_sm")
    except OSError:
        return None

    if "entity_ruler" not in nlp.pipe_names:
        ruler = nlp.add_pipe("entity_ruler", before="ner")
        patterns = [
            {"label": "BHK", "pattern": [{"LOWER": {"REGEX": r"^\d$"}}, {"LOWER": "bhk"}]},
            {"label": "ROOM", "pattern": [{"LOWER": "pooja"}, {"LOWER": "room"}]},
            {"label": "ROOM", "pattern": [{"LOWER": "open"}, {"LOWER": "kitchen"}]},
            {"label": "ORIENT", "pattern": [{"LOWER": {"IN": ["north", "south", "east", "west"]}}, {"LOWER": "facing"}]},
        ]
        ruler.add_patterns(patterns)
    _nlp = nlp
    return _nlp


def _extract_bhk(text: str) -> Tuple[int, str]:
    """Extract bedroom count and BHK label."""
    for pattern, handler in BHK_PATTERNS:
        m = re.search(pattern, text, re.I)
        if m:
            beds = handler(m) if callable(handler) else int(m.group(1))
            return beds, f"{beds}BHK"
    m = re.search(r"\b(\d)\s*bhk\b", text.replace("-", ""))
    if m:
        beds = int(m.group(1))
        return beds, f"{beds}BHK"
    return 2, "2BHK"


def _extract_area(text: str) -> Optional[float]:
    """Extract total area in sqft."""
    patterns: List[Tuple[str, bool]] = [
        (r"(\d+(?:\.\d+)?)\s*(?:sq\s*ft|sqft|square\s*feet)", False),
        (r"(\d+(?:\.\d+)?)\s*sq\s*m(?:eters?)?", True),
        (r"under\s+(\d+)\s+square\s+feet", False),
        (r"around\s+(\d+)\s+sq", False),
        (r"(\d+)sqft", False),
    ]
    for pattern, is_sqm in patterns:
        m = re.search(pattern, text, re.I)
        if m:
            val = float(m.group(1))
            if is_sqm:
                val *= 10.764
            return val
    return None


def _extract_orientation(text: str) -> Optional[str]:
    """Extract plot/entrance orientation."""
    for pattern, _ in ORIENTATION_PATTERNS:
        m = re.search(pattern, text, re.I)
        if m:
            orient = m.group(1).lower()
            if orient in ("northeast", "northwest", "southeast", "southwest"):
                return orient
            return orient
    return None


def _extract_bathrooms(text: str) -> int:
    """Extract bathroom count."""
    patterns = [
        r"(\d+)\s*(?:bathrooms?|washrooms?|toilets?)",
        r"(\d+)\s*bath",
        r"attached\s+bathrooms?",
    ]
    for p in patterns:
        m = re.search(p, text, re.I)
        if m:
            return max(1, int(m.group(1)))
    if "attached bathroom" in text:
        beds, _ = _extract_bhk(text)
        return max(1, beds)
    beds, _ = _extract_bhk(text)
    return max(1, beds - 1) if beds > 1 else 1


def _extract_style(text: str) -> str:
    """Detect architectural style."""
    for kw, style in STYLE_KEYWORDS.items():
        if kw in text:
            return style
    return "modern"


def _extract_kitchen(text: str) -> Tuple[bool, str]:
    """Detect kitchen presence and type."""
    has_kitchen = any(k in text for k in ["kitchen", "modular"])
    if "open kitchen" in text or "open plan kitchen" in text:
        return True, "open"
    if "modular kitchen" in text:
        return True, "modular"
    if has_kitchen:
        return True, "closed"
    return True, "closed"


def _has_room(text: str, keywords: List[str]) -> bool:
    """Check if any room keyword appears in text."""
    return any(kw in text for kw in keywords)


def _extract_adjacency(text: str) -> List[str]:
    """Extract adjacency rules from text."""
    rules: List[str] = []
    if re.search(r"master\s+bedroom.*(?:near|next to|attached).*bath", text):
        rules.append("master_bedroom_near_bathroom")
    if "master bedroom away from road" in text:
        rules.append("master_bedroom_away_from_road")
    if "kitchen not facing north" in text:
        rules.append("kitchen_not_north")
    if "open plan kitchen" in text or "open kitchen" in text:
        rules.append("open_plan_kitchen")
    if "northeast corner" in text and "pooja" in text:
        rules.append("pooja_room_northeast")
    return rules


def extract_constraints(text: str) -> ExtractedConstraints:
    """
    Extract architectural constraints from natural language.

    Args:
        text: User description in English or Hinglish

    Returns:
        ExtractedConstraints with validation results
    """
    normalized, _ = preprocess(text)
    _load_spacy()

    bedrooms, bhk_label = _extract_bhk(normalized)
    bathrooms = _extract_bathrooms(normalized)
    area = _extract_area(normalized)
    orientation = _extract_orientation(normalized)
    style = _extract_style(normalized)
    kitchen, kitchen_type = _extract_kitchen(normalized)

    living = _has_room(normalized, ROOM_KEYWORDS["living_room"]) or True
    dining = _has_room(normalized, ROOM_KEYWORDS["dining_room"])
    pooja = _has_room(normalized, ROOM_KEYWORDS["pooja_room"])
    balcony = _has_room(normalized, ROOM_KEYWORDS["balcony"])
    study = _has_room(normalized, ROOM_KEYWORDS["study_room"])
    servant = _has_room(normalized, ROOM_KEYWORDS["servant_quarters"])
    garden = _has_room(normalized, ROOM_KEYWORDS["garden"])
    garage = _has_room(normalized, ROOM_KEYWORDS["garage"])
    store = _has_room(normalized, ROOM_KEYWORDS["store_room"])

    if "spacious living" in normalized:
        living = True

    adjacency = _extract_adjacency(normalized)
    confidence = 0.75
    if area and orientation:
        confidence = 0.92
    elif area or orientation:
        confidence = 0.85

    constraints = ExtractedConstraints(
        bedrooms=bedrooms,
        bathrooms=bathrooms,
        kitchen=kitchen,
        kitchen_type=kitchen_type,
        living_room=living,
        dining_room=dining,
        pooja_room=pooja,
        balcony=balcony,
        study_room=study,
        servant_quarters=servant,
        garden=garden,
        garage=garage,
        store_room=store,
        total_area_sqft=area,
        orientation=orientation,
        style=style,
        bhk_label=bhk_label,
        adjacency_rules=adjacency,
        confidence_score=confidence,
    )

    errors, warnings = validate_constraints(constraints)
    constraints.validation_errors = errors
    constraints.validation_warnings = warnings

    return constraints
