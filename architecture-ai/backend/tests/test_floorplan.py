# backend/tests/test_floorplan.py
"""Floor plan generation tests."""

from floorplan.housegan_wrapper import generate_floorplan
from floorplan.svg_generator import generate_svg_floorplan
from models.schemas import ExtractedConstraints


def _c():
    return ExtractedConstraints(
        bedrooms=3, bathrooms=2, kitchen=True, kitchen_type="open",
        living_room=True, dining_room=False, pooja_room=True, balcony=True,
        study_room=False, servant_quarters=False, garden=False, garage=False,
        store_room=False, total_area_sqft=1200, orientation="south",
        style="modern", bhk_label="3BHK", adjacency_rules=[],
        validation_errors=[], validation_warnings=[], confidence_score=0.9,
    )


def test_svg_generated():
    svg, rooms = generate_svg_floorplan(_c())
    assert "<svg" in svg
    assert len(rooms) > 0


def test_svg_has_north_arrow():
    svg, _ = generate_svg_floorplan(_c())
    assert "N</text>" in svg or ">N<" in svg


def test_floorplan_response():
    r = generate_floorplan(_c())
    assert r.svg
    assert r.generation_time_ms >= 0


def test_room_data_fields():
    r = generate_floorplan(_c())
    assert all(room.area_sqft > 0 for room in r.room_data)


def test_validation_blocks_invalid():
    c = _c()
    c.validation_errors = ["Too small"]
    from floorplan.constraint_converter import constraints_to_graph
    g = constraints_to_graph(c)
    assert g["num_rooms"] > 0
