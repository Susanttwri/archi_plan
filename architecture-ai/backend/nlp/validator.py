# backend/nlp/validator.py
# Purpose: Architectural constraint validation
# Author: ArchVastu Team | Date: 2026-05-27

"""Validate extracted constraints against architectural feasibility rules."""

from __future__ import annotations

from typing import List, Tuple

from models.schemas import ExtractedConstraints

MIN_SQFT_PER_BEDROOM = 250
MIN_TOTAL_SQFT = 400
MAX_BEDROOMS_FOR_AREA = {400: 1, 600: 2, 900: 3, 1200: 4, 2000: 5}


def validate_constraints(constraints: ExtractedConstraints) -> Tuple[List[str], List[str]]:
    """
    Validate constraints and return errors and warnings.

    Args:
        constraints: Extracted constraint object

    Returns:
        Tuple of (errors, warnings)
    """
    errors: List[str] = []
    warnings: List[str] = []

    area = constraints.total_area_sqft
    beds = constraints.bedrooms

    if area is not None:
        min_required = beds * MIN_SQFT_PER_BEDROOM
        if area < min_required:
            errors.append(
                f"{area:.0f} sqft is insufficient for {beds} bedrooms. "
                f"Minimum {MIN_SQFT_PER_BEDROOM} sqft per bedroom required. "
                f"Suggested minimum: {min_required:.0f} sqft."
            )
        if area < MIN_TOTAL_SQFT:
            errors.append(f"Total area {area:.0f} sqft is below minimum habitable {MIN_TOTAL_SQFT} sqft.")

        for threshold, max_beds in sorted(MAX_BEDROOMS_FOR_AREA.items()):
            if area <= threshold and beds > max_beds:
                warnings.append(
                    f"{beds} bedrooms in {area:.0f} sqft may feel cramped; "
                    f"recommended max {max_beds} bedrooms for this area."
                )
                break

    if constraints.bathrooms > constraints.bedrooms + 2:
        warnings.append("Unusually high bathroom count for bedroom count.")

    if constraints.bedrooms > 6:
        errors.append("Maximum 6 bedrooms supported for residential plans.")

    if not constraints.kitchen:
        warnings.append("No kitchen specified; default kitchen will be included.")

    if constraints.confidence_score < 0.6:
        warnings.append("Low extraction confidence — please verify extracted values.")

    return errors, warnings
