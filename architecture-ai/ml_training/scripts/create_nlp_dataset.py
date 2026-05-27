"""
File: ml_training/scripts/create_nlp_dataset.py
Purpose: Create annotated NLP training dataset for architectural intent extraction.
         Generates 500 sentences with BIO-tagged named entities for fine-tuning BERT.
Author: ArchVastu Team | Date: 2026-05-27
"""

import json
import random
from pathlib import Path

SENTENCE_TEMPLATES = [
    "I need a {bhk} house with {bathroom_count} bathrooms",
    "I want a {bhk} flat {area} sq ft {direction} facing",
    "Build me a {bhk} bungalow {style} style {area} sqft",
    "Design a {bhk} apartment under {area} square feet",
    "{bedroom_count} bedroom house with {bathroom_count} bathrooms and {kitchen_type} kitchen",
    "I want {bedroom_count} bedrooms, {bathroom_count} washrooms, a pooja room and balcony",
    "2BHK flat with pooja room near entrance, {direction} facing, {area} sqft",
    "3BHK with servant quarters, {bedroom_count} attached bathrooms, south facing",
    "Design a Vastu-compliant {bhk} home with kitchen in southeast",
    "Something around {area} square feet, {bhk} is fine, I prefer {direction} facing",
    "Not too big, {area} sqft maximum, need {bedroom_count} rooms and {bathroom_count} baths",
    "{bhk} chahiye, pooja room ke saath, {direction} facing, {area} sqft",
    "I am planning a {style} {bhk} house {area} sqft {direction} facing with pooja room",
    "Compact {bhk} flat {area} square feet modular kitchen balcony",
    "Luxury villa style {bhk} {area} sqft with garden and garage",
]

BHK_VARIANTS = ["1BHK", "2BHK", "3BHK", "4BHK", "1 BHK", "2 BHK", "3 BHK"]
DIRECTION_VARIANTS = ["north", "south", "east", "west", "northeast", "north-facing", "south-facing"]
AREA_VARIANTS = [400, 500, 600, 700, 800, 900, 1000, 1100, 1200, 1400, 1500, 1600, 1800, 2000, 2400]
STYLE_VARIANTS = ["modern", "contemporary", "traditional", "minimalist", "luxury", "villa"]
KITCHEN_TYPES = ["open", "closed", "modular"]


def generate_sentence() -> dict:
    """Generate one annotated sentence with character-level BIO tags."""
    template = random.choice(SENTENCE_TEMPLATES)
    bhk = random.choice(BHK_VARIANTS)
    beds = int(bhk[0]) if bhk[0].isdigit() else random.randint(1, 4)
    baths = random.randint(1, min(beds + 1, 4))
    area = random.choice(AREA_VARIANTS)
    direction = random.choice(DIRECTION_VARIANTS)
    style = random.choice(STYLE_VARIANTS)
    kitchen = random.choice(KITCHEN_TYPES)

    text = template.format(
        bhk=bhk, bathroom_count=baths, bedroom_count=beds,
        area=area, direction=direction, style=style, kitchen_type=kitchen,
    )
    tokens = text.split()
    labels = ["O"] * len(tokens)

    for i, tok in enumerate(tokens):
        tl = tok.lower().replace("-", "")
        if "bhk" in tl or (tl.isdigit() and i + 1 < len(tokens) and "bhk" in tokens[i + 1].lower()):
            labels[i] = "B-ROOM_COUNT"
        elif tl in ("bedroom", "bedrooms", "washroom", "washrooms", "bathroom", "bathrooms"):
            labels[i] = "B-ROOM_TYPE"
        elif tl in ("kitchen", "pooja", "balcony", "garden", "garage"):
            labels[i] = "B-ROOM_TYPE"
        elif tl.isdigit() and i > 0 and tokens[i - 1].lower() in ("sq", "under", "around"):
            labels[i] = "B-AREA_VALUE"
        elif tl in ("sqft", "feet") or (tl == "ft" and i > 0):
            labels[i] = "B-AREA_UNIT"
        elif tl.replace("-facing", "").replace("-", "") in ("north", "south", "east", "west", "northeast"):
            labels[i] = "B-DIRECTION"
        elif tl in STYLE_VARIANTS:
            labels[i] = "B-STYLE"

    return {"tokens": tokens, "labels": labels, "text": text}


def main():
    """Generate 500 samples and split into train/val/test."""
    random.seed(42)
    samples = [generate_sentence() for _ in range(500)]

    n = len(samples)
    train_end = int(n * 0.7)
    val_end = train_end + int(n * 0.15)

    splits = {
        "nlp_train.json": samples[:train_end],
        "nlp_val.json": samples[train_end:val_end],
        "nlp_test.json": samples[val_end:],
    }

    out_dir = Path(__file__).resolve().parent.parent / "data" / "annotations"
    out_dir.mkdir(parents=True, exist_ok=True)

    for filename, data in splits.items():
        path = out_dir / filename
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        print(f"Saved {len(data)} samples to {path}")

    print("Dataset creation complete.")


if __name__ == "__main__":
    main()
