# backend/tests/test_nlp.py
"""NLP intent extraction tests."""

import pytest
from nlp.intent_extractor import extract_constraints


def test_1bhk_extraction():
    r = extract_constraints("1BHK flat")
    assert r.bedrooms == 1


def test_2bhk_extraction():
    r = extract_constraints("2 BHK apartment")
    assert r.bedrooms == 2


def test_3bhk_extraction():
    r = extract_constraints("3BHK house with 2 bathrooms")
    assert r.bedrooms == 3
    assert r.bathrooms == 2


def test_written_number():
    r = extract_constraints("three bedroom house")
    assert r.bedrooms == 3


def test_double_bedroom():
    r = extract_constraints("double bedroom flat")
    assert r.bedrooms == 2


def test_area_sqft():
    r = extract_constraints("1200 sqft house")
    assert r.total_area_sqft == 1200


def test_area_sq_ft_spaced():
    r = extract_constraints("1200 sq ft flat")
    assert r.total_area_sqft == 1200


def test_area_sqm_conversion():
    r = extract_constraints("120 sq meters flat")
    assert r.total_area_sqft is not None
    assert 1200 < r.total_area_sqft < 1400


def test_area_not_present():
    r = extract_constraints("3BHK house")
    assert r.total_area_sqft is None


def test_south_facing():
    r = extract_constraints("south facing 3BHK")
    assert r.orientation == "south"


def test_north_entrance():
    r = extract_constraints("north entrance flat")
    assert r.orientation == "north"


def test_east_main_door():
    r = extract_constraints("east main door house")
    assert r.orientation == "east"


def test_pooja_room():
    r = extract_constraints("3BHK with pooja room")
    assert r.pooja_room is True


def test_puja_variant():
    r = extract_constraints("puja room in northeast")
    assert r.pooja_room is True


def test_balcony():
    r = extract_constraints("2BHK with balcony")
    assert r.balcony is True


def test_servant_quarters():
    r = extract_constraints("3BHK servant quarters")
    assert r.servant_quarters is True


def test_validation_too_small():
    r = extract_constraints("5 bedroom house in 400 sqft")
    assert len(r.validation_errors) > 0


def test_validation_ok():
    r = extract_constraints("3BHK 1200 sqft")
    assert len(r.validation_errors) == 0


def test_full_sentence():
    text = (
        "3BHK south facing 1200 sqft with 2 bathrooms, pooja room, balcony"
    )
    r = extract_constraints(text)
    assert r.bedrooms == 3
    assert r.bathrooms == 2
    assert r.total_area_sqft == 1200
    assert r.orientation == "south"
    assert r.pooja_room and r.balcony


def test_open_kitchen():
    r = extract_constraints("2BHK flat 800 sqft north-facing open kitchen")
    assert r.kitchen_type == "open"
    assert r.orientation == "north"
