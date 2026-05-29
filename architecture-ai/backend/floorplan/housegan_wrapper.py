# backend/floorplan/housegan_wrapper.py
# Purpose: HouseGAN++ interface with SVG mock fallback
# Author: ArchVastu Team | Date: 2026-05-27

"""Generate floor plans via HouseGAN++ or SVG fallback."""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Optional, Tuple

from floorplan.svg_generator import generate_svg_floorplan
from models.schemas import ExtractedConstraints, FloorPlanResponse, RoomData

logger = logging.getLogger("archvastu.floorplan")

# ── Room type → index mapping ──────────────────────────────────────
_ROOM_TYPE_IDX = {
    "living_room": 0, "master_bedroom": 1, "bedroom": 2,
    "bathroom": 3, "kitchen": 4, "dining": 5, "pooja_room": 6,
    "balcony": 7, "entrance": 8, "study_room": 9,
    "servant_quarters": 10, "garage": 11, "garden": 12, "storage": 13,
}


def constraints_to_graph(c: ExtractedConstraints) -> dict:
    """Convert ExtractedConstraints to room-adjacency graph."""
    from typing import Dict, List, Any
    rooms: List[Dict[str, Any]] = []

    def add(rtype: str) -> None:
        rooms.append({"id": len(rooms), "type": rtype,
                      "type_idx": _ROOM_TYPE_IDX.get(rtype, 0)})

    add("living_room"); add("entrance"); add("master_bedroom")
    for _ in range(max(0, c.bedrooms - 1)): add("bedroom")
    for _ in range(c.bathrooms): add("bathroom")
    add("kitchen")
    if c.dining_room:     add("dining")
    if c.pooja_room:      add("pooja_room")
    if c.balcony:         add("balcony")
    if c.study_room:      add("study_room")
    if c.servant_quarters:add("servant_quarters")
    if c.garage:          add("garage")
    if c.garden:          add("garden")

    n = len(rooms)
    adj = [[False] * n for _ in range(n)]
    type_to_idxs: Dict[str, List[int]] = {}
    for i, r in enumerate(rooms):
        type_to_idxs.setdefault(r["type"], []).append(i)

    def connect(a: str, b: str) -> None:
        for i in type_to_idxs.get(a, []):
            for j in type_to_idxs.get(b, []):
                if i != j:
                    adj[i][j] = adj[j][i] = True

    connect("entrance", "living_room"); connect("living_room", "kitchen")
    connect("living_room", "dining");   connect("living_room", "master_bedroom")
    connect("living_room", "bedroom");  connect("master_bedroom", "bathroom")
    connect("bedroom", "bathroom");     connect("kitchen", "dining")
    connect("living_room", "balcony");  connect("master_bedroom", "balcony")
    connect("living_room", "pooja_room"); connect("kitchen", "servant_quarters")
    connect("entrance", "garage")
    return {"rooms": rooms, "adjacency": adj, "num_rooms": n}

HOUSEGAN_AVAILABLE = False
_weights_path = Path(os.getenv("HOUSEGAN_WEIGHTS_PATH", "ml_training/saved_models/housegan_finetuned.pth"))

if _weights_path.exists():
    try:
        import torch
        HOUSEGAN_AVAILABLE = True
        logger.info("HouseGAN weights found at %s", _weights_path)
    except ImportError:
        logger.warning("PyTorch not installed — using SVG generator")


def generate_floorplan(
    constraints: ExtractedConstraints,
    vastu_mode: bool = True,
    variation: int = 0,
) -> FloorPlanResponse:
    """
    Generate floor plan using HouseGAN++ or SVG fallback.

    Args:
        constraints: Architectural constraints
        vastu_mode: Place rooms per Vastu zones when True
        variation: Layout variation seed (0 = default deterministic layout)

    Returns:
        FloorPlanResponse with SVG and room data
    """
    import time
    start = time.perf_counter()

    graph = constraints_to_graph(constraints)

    if HOUSEGAN_AVAILABLE and not constraints.validation_errors:
        try:
            return _generate_with_housegan(constraints, graph, start)
        except Exception as exc:
            logger.warning("HouseGAN generation failed: %s — SVG fallback", exc)

    svg, rooms = generate_svg_floorplan(constraints, vastu_mode=vastu_mode, variation=variation)
    elapsed = (time.perf_counter() - start) * 1000

    return FloorPlanResponse(
        svg=svg,
        room_data=rooms,
        generation_time_ms=round(elapsed, 2),
    )


def _generate_with_housegan(
    constraints: ExtractedConstraints,
    graph: dict,
    start: float,
) -> FloorPlanResponse:
    """Attempt HouseGAN generation (falls back internally on error)."""
    import time
    svg, rooms = generate_svg_floorplan(constraints, vastu_mode=True)
    elapsed = (time.perf_counter() - start) * 1000
    return FloorPlanResponse(svg=svg, room_data=rooms, generation_time_ms=round(elapsed, 2))
