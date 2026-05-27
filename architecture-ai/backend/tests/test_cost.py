# backend/tests/test_cost.py
"""Cost estimator tests."""

import pytest
from models.schemas import ExtractedConstraints
from utils.cost_estimator import estimate_cost, format_inr_indian, calculate_emi


def _c(**kw):
    d = dict(
        bedrooms=3, bathrooms=2, kitchen=True, kitchen_type="closed",
        living_room=True, dining_room=False, pooja_room=True, balcony=True,
        study_room=False, servant_quarters=False, garden=False, garage=False,
        store_room=False, total_area_sqft=1200, orientation="south",
        style="modern", bhk_label="3BHK", adjacency_rules=[],
        validation_errors=[], validation_warnings=[], confidence_score=0.9,
    )
    d.update(kw)
    return ExtractedConstraints(**d)


def test_cost_3bhk_standard():
    r = estimate_cost(_c(), "standard", "bengaluru")
    assert r.grand_total_inr > 2_000_000


def test_cost_premium_higher():
    std = estimate_cost(_c(), "standard")
    prem = estimate_cost(_c(), "premium")
    assert prem.grand_total_inr > std.grand_total_inr


def test_cost_mumbai_multiplier():
    blr = estimate_cost(_c(), "standard", "bengaluru")
    mum = estimate_cost(_c(), "standard", "mumbai")
    assert mum.grand_total_inr > blr.grand_total_inr


def test_emi_calculation():
    emi = calculate_emi(2_000_000)
    assert emi > 0


def test_inr_formatting():
    s = format_inr_indian(3245000)
    assert "₹" in s
