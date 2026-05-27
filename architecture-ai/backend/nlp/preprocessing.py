# backend/nlp/preprocessing.py
# Purpose: Text normalization for Indian housing NLP
# Author: ArchVastu Team | Date: 2026-05-27

"""Preprocess user input before constraint extraction."""

import re
from typing import Tuple

WORD_NUMBERS = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
    "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20,
    "single": 1, "double": 2, "triple": 3,
}

TYPO_FIXES = {
    "soth": "south", "noth": "north", "eest": "east", "wst": "west",
    "bathrom": "bathroom", "bathroms": "bathrooms", "hose": "house",
    "sqft": "sq ft", "sqft.": "sq ft",
}


def normalize_text(text: str) -> str:
    """
    Normalize casing, whitespace, and common typos.

    Args:
        text: Raw user input

    Returns:
        Cleaned lowercase text
    """
    t = text.strip().lower()
    t = re.sub(r"\s+", " ", t)
    for typo, fix in TYPO_FIXES.items():
        t = re.sub(rf"\b{typo}\b", fix, t)
    t = re.sub(r"(\d+)\s*bhk", r"\1 bhk", t)
    t = re.sub(r"(\d+)bhk", r"\1 bhk", t)
    return t


def expand_written_numbers(text: str) -> str:
    """Replace written numbers with digits where unambiguous."""
    result = text
    for word, num in WORD_NUMBERS.items():
        result = re.sub(rf"\b{word}\b", str(num), result)
    hundred_match = re.search(r"(\d+)\s*hundred", result)
    if hundred_match:
        base = int(hundred_match.group(1)) * 100
        result = re.sub(r"\d+\s*hundred", str(base), result, count=1)
    return result


def preprocess(text: str) -> Tuple[str, str]:
    """
    Full preprocessing pipeline.

    Returns:
        Tuple of (normalized_text, original_text)
    """
    original = text.strip()
    normalized = normalize_text(original)
    normalized = expand_written_numbers(normalized)
    return normalized, original
