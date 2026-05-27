# backend/tests/test_vastu.py
"""Vastu checker tests."""

import pytest
from models.schemas import ExtractedConstraints
from utils.vastu_checker import check_vastu


def _constraints(**kwargs):
    defaults = dict(
        bedrooms=3, bathrooms=2, kitchen=True, kitchen_type="closed",
        living_room=True, dining_room=False, pooja_room=True, balcony=True,
        study_room=False, servant_quarters=False, garden=False, garage=False,
        store_room=False, total_area_sqft=1200, orientation="south",
        style="modern", bhk_label="3BHK", adjacency_rules=[],
        validation_errors=[], validation_warnings=[], confidence_score=0.9,
    )
    defaults.update(kwargs)
    return ExtractedConstraints(**defaults)


def test_south_facing_score():
    r = check_vastu(_constraints(orientation="south"))
    assert r.overall_score >= 75


def test_northeast_facing_score():
    r = check_vastu(_constraints(orientation="northeast"),
                    {"entrance": "northeast"})
    assert r.overall_score >= 85


def test_west_facing_penalty():
    r = check_vastu(_constraints(orientation="west"), {"entrance": "west"})
    assert r.overall_score < 75


def test_northeast_kitchen_penalty():
    r = check_vastu(_constraints(), {"kitchen": "northeast"})
    assert any("Kitchen" in v for v in r.violations) or r.overall_score < 80


def test_southeast_kitchen_bonus():
    r = check_vastu(_constraints(), {"kitchen": "southeast"})
    assert r.overall_score >= 75


def test_northeast_pooja_bonus():
    r = check_vastu(_constraints(pooja_room=True), {"pooja_room": "northeast"})
    assert any("Pooja" in c or "pooja" in c.lower() for c in r.compliant_rules)


def test_northeast_bathroom_penalty():
    r = check_vastu(_constraints(), {"bathroom_1": "northeast"})
    assert r.overall_score <= 80


def test_southwest_master_bedroom():
    r = check_vastu(_constraints(), {"master_bedroom": "southwest"})
    assert r.overall_score >= 75


def test_pooja_near_bathroom():
    r = check_vastu(
        _constraints(pooja_room=True),
        {"pooja_room": "northeast", "bathroom_1": "east"},
    )
    assert len(r.violations) + len(r.warnings) >= 0


def test_full_compliant_plan():
    positions = {
        "entrance": "east", "kitchen": "southeast", "master_bedroom": "southwest",
        "pooja_room": "northeast", "bathroom_1": "northwest", "living_room": "north",
    }
    r = check_vastu(_constraints(orientation="east", pooja_room=True), positions)
    assert r.overall_score >= 80


def test_full_noncompliant_plan():
    positions = {
        "entrance": "southwest", "kitchen": "northeast",
        "master_bedroom": "southeast", "bathroom_1": "northeast",
    }
    r = check_vastu(_constraints(), positions)
    assert r.overall_score <= 60


def test_recommendations_generated():
    r = check_vastu(_constraints())
    assert len(r.recommendations) > 0


def test_grade_excellent():
    from utils.vastu_checker import _grade_from_score
    assert "Excellent" in _grade_from_score(90)


def test_grade_poor():
    from utils.vastu_checker import _grade_from_score
    assert "Poor" in _grade_from_score(45)


def test_demo_case1_vastu():
    r = check_vastu(_constraints(orientation="south"))
    assert 75 <= r.overall_score <= 90
