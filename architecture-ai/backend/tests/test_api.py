# backend/tests/test_api.py
"""API integration tests."""

import pytest
from httpx import ASGITransport, AsyncClient
from main import app


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest.mark.asyncio
async def test_health_endpoint(client):
    r = await client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_extract_constraints_valid(client):
    r = await client.post("/api/extract-constraints", json={"text": "3BHK 1200 sqft south facing"})
    assert r.status_code == 200
    data = r.json()
    assert data["bedrooms"] == 3


@pytest.mark.asyncio
async def test_extract_constraints_empty(client):
    r = await client.post("/api/extract-constraints", json={"text": "   "})
    assert r.status_code == 422


@pytest.mark.asyncio
async def test_vastu_check(client):
    c = {
        "bedrooms": 3, "bathrooms": 2, "kitchen": True, "kitchen_type": "closed",
        "living_room": True, "dining_room": False, "pooja_room": True, "balcony": True,
        "study_room": False, "servant_quarters": False, "garden": False, "garage": False,
        "store_room": False, "total_area_sqft": 1200, "orientation": "south",
        "style": "modern", "bhk_label": "3BHK", "adjacency_rules": [],
        "validation_errors": [], "validation_warnings": [], "confidence_score": 0.9,
    }
    r = await client.post("/api/vastu-check", json={"constraints": c})
    assert r.status_code == 200
    assert r.json()["overall_score"] > 0


@pytest.mark.asyncio
async def test_cost_estimate(client):
    c = {
        "bedrooms": 3, "bathrooms": 2, "kitchen": True, "kitchen_type": "closed",
        "living_room": True, "dining_room": False, "pooja_room": True, "balcony": True,
        "study_room": False, "servant_quarters": False, "garden": False, "garage": False,
        "store_room": False, "total_area_sqft": 1200, "orientation": "south",
        "style": "modern", "bhk_label": "3BHK", "adjacency_rules": [],
        "validation_errors": [], "validation_warnings": [], "confidence_score": 0.9,
    }
    r = await client.post("/api/estimate-cost", json={"constraints": c, "quality_tier": "standard"})
    assert r.status_code == 200
    assert r.json()["grand_total_inr"] > 0


@pytest.mark.asyncio
async def test_generate_floorplan(client):
    c = {
        "bedrooms": 3, "bathrooms": 2, "kitchen": True, "kitchen_type": "closed",
        "living_room": True, "dining_room": False, "pooja_room": True, "balcony": True,
        "study_room": False, "servant_quarters": False, "garden": False, "garage": False,
        "store_room": False, "total_area_sqft": 1200, "orientation": "south",
        "style": "modern", "bhk_label": "3BHK", "adjacency_rules": [],
        "validation_errors": [], "validation_warnings": [], "confidence_score": 0.9,
    }
    r = await client.post("/api/generate-floorplan", json={"constraints": c})
    assert r.status_code == 200
    assert "<svg" in r.json()["svg"]


@pytest.mark.asyncio
async def test_refine_add_room(client):
    prev = {
        "bedrooms": 2, "bathrooms": 1, "kitchen": True, "kitchen_type": "closed",
        "living_room": True, "dining_room": False, "pooja_room": False, "balcony": False,
        "study_room": False, "servant_quarters": False, "garden": False, "garage": False,
        "store_room": False, "total_area_sqft": 800, "orientation": "north",
        "style": "modern", "bhk_label": "2BHK", "adjacency_rules": [],
        "validation_errors": [], "validation_warnings": [], "confidence_score": 0.9,
    }
    r = await client.post("/api/refine", json={
        "previous_constraints": prev,
        "user_message": "add pooja room",
    })
    assert r.status_code == 200
    assert r.json()["constraints"]["pooja_room"] is True


@pytest.mark.asyncio
async def test_history(client):
    r = await client.get("/api/history")
    assert r.status_code == 200
    assert isinstance(r.json(), list)
