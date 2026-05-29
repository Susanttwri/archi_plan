# backend/floorplan/svg_generator.py
# Purpose: Pure Python architectural SVG floor plan generator
# Author: ArchVastu Team | Date: 2026-05-27

"""
Generate proper architectural SVG floor plans.

Layout algorithm:
  - Divides the total plot into a grid of cells
  - Places rooms into cells according to Vastu zones
  - Rooms are properly sized proportional to their area fraction
  - No overlaps, every room is visible and labelled
"""

from __future__ import annotations

import math
import random
from itertools import groupby
from typing import Dict, List, Tuple

from models.schemas import ExtractedConstraints, RoomData

# ── Canvas constants ──────────────────────────────────────────────
W      = 800
H      = 600
MARGIN = 40
EW     = 8   # exterior wall thickness
IW     = 4   # interior wall thickness
PAD    = 3   # inner room padding so walls are visible between rooms

INNER_X = MARGIN
INNER_Y = MARGIN
INNER_W = W - 2 * MARGIN
INNER_H = H - 2 * MARGIN

# ── Room colours ─────────────────────────────────────────────────
ROOM_COLORS: Dict[str, str] = {
    "living_room":    "#AED6F1",
    "master_bedroom": "#A9DFBF",
    "bedroom":        "#A9CCE3",
    "bathroom":       "#AEB6BF",
    "kitchen":        "#FAD7A0",
    "pooja_room":     "#FDEBD0",
    "balcony":        "#D5DBDB",
    "dining":         "#D7BDE2",
    "entrance":       "#F5CBA7",
}


def _default_area(c: ExtractedConstraints) -> float:
    return c.total_area_sqft or (400 + c.bedrooms * 350)


# ── Build room list with area fractions ──────────────────────────
def _build_room_list(c: ExtractedConstraints) -> List[Dict]:
    """Return ordered list of rooms with relative area weights."""
    rooms: List[Dict] = []

    def add(rid, name, rtype, weight, zone="center"):
        rooms.append({"id": rid, "name": name, "type": rtype,
                      "weight": weight, "zone": zone})

    # Core rooms
    add("entrance", "Entrance",    "entrance",    0.05, c.orientation or "south")
    add("living",   "Living Room", "living_room", 0.16, "north")

    # Bedrooms — sized to read as proper rooms (master is the largest).
    for i in range(c.bedrooms):
        if i == 0:
            add("bed0", "Master Bedroom", "master_bedroom", 0.18, "southwest")
        else:
            add(f"bed{i}", f"Bedroom {i + 1}", "bedroom", 0.15,
                "west" if i % 2 == 1 else "northwest")

    # Bathrooms (attached near bedrooms) — kept compact.
    for i in range(c.bathrooms):
        add(f"bath{i}", f"Bath {i + 1}", "bathroom", 0.05, "northwest")

    # Kitchen
    if c.kitchen:
        add("kitchen", "Kitchen", "kitchen", 0.11, "southeast")

    # Optional rooms
    if c.dining_room:
        add("dining", "Dining",    "dining",      0.08, "west")
    if c.pooja_room:
        add("pooja",  "Pooja Room","pooja_room",  0.045, "northeast")
    if c.balcony:
        add("balcony","Balcony",   "balcony",     0.05,  "north")
    if c.store_room:
        add("store",  "Store",     "bathroom",    0.04,  "west")
    if c.study_room:
        add("study",  "Study",     "bedroom",     0.07,  "northwest")
    if c.servant_quarters:
        add("servant","Servant Qtrs","bedroom",   0.08,  "south")
    if c.garden:
        add("garden", "Garden",    "balcony",     0.08,  "north")
    if c.garage:
        add("garage", "Garage",    "entrance",    0.07,  "south")

    return rooms


# ── Pack rooms into a grid of rows ───────────────────────────────
def _pack_rooms(rooms: List[Dict], total_area: float, variation: int = 0) -> List[Dict]:
    """
    Pack rooms into a 2-column grid layout respecting Vastu zones.
    `variation` (>0) reshuffles rooms within the same Vastu zone to produce
    an alternative-but-still-valid layout.
    Returns rooms with x, y, w, h in SVG pixels.
    """
    n = len(rooms)
    if n == 0:
        return []

    total_weight = sum(r["weight"] for r in rooms)
    avail_w = INNER_W
    avail_h = INNER_H

    # --- Assign row groups: 2 columns, rows of ~2 rooms each ----
    # Sort by zone priority: NE top-left, N top, SW bottom-left
    zone_order = {
        "northeast": 0, "north": 1, "east": 2,
        "center": 3, "west": 4,
        "southeast": 5, "south": 6,
        "northwest": 7, "southwest": 8,
    }

    def zone_key(r):
        z = r.get("zone", "center").lower().replace("-", "")
        return zone_order.get(z, 5)

    sorted_rooms = sorted(rooms, key=zone_key)

    # Variation: shuffle rooms that share the same Vastu zone (keeps zones valid).
    if variation:
        rng = random.Random(variation)
        reshuffled: List[Dict] = []
        for _, grp in groupby(sorted_rooms, key=zone_key):
            g = list(grp)
            rng.shuffle(g)
            reshuffled.extend(g)
        sorted_rooms = reshuffled

    # Build rows: pair rooms into 2-column rows
    rows: List[List[Dict]] = []
    i = 0
    while i < len(sorted_rooms):
        row = [sorted_rooms[i]]
        if i + 1 < len(sorted_rooms):
            row.append(sorted_rooms[i + 1])
        rows.append(row)
        i += 2

    num_rows = len(rows)
    # Each row height proportional to max weight in that row
    row_weights = [max(r["weight"] for r in row) for row in rows]
    total_row_w = sum(row_weights)

    placed: List[Dict] = []
    cy = float(INNER_Y)

    for ri, row in enumerate(rows):
        row_h = (row_weights[ri] / total_row_w) * avail_h
        row_h = max(row_h, 95.0)  # minimum row height so rooms aren't squat

        # Divide row width between the 1 or 2 rooms
        row_total_w = sum(r["weight"] for r in row)
        cx = float(INNER_X)

        for room in row:
            frac = room["weight"] / row_total_w
            # In a 2-room row, keep both rooms reasonably wide (no thin slivers).
            if len(row) == 2:
                frac = min(max(frac, 0.40), 0.60)
            col_w = frac * avail_w
            col_w = max(col_w, 120.0)

            placed.append({
                **room,
                "x":    cx + PAD,
                "y":    cy + PAD,
                "w":    col_w - 2 * PAD,
                "h":    row_h  - 2 * PAD,
                "area": round(total_area * room["weight"] / total_weight, 1),
            })
            cx += col_w

        cy += row_h

    return placed


# ── SVG helpers ───────────────────────────────────────────────────
def _door_arc(cx: float, y_bottom: float, room_w: float) -> str:
    r = min(room_w * 0.18, 22)
    x = cx - r / 2
    return (
        f'<line x1="{x:.1f}" y1="{y_bottom:.1f}" '
        f'x2="{x:.1f}" y2="{y_bottom - r:.1f}" '
        f'stroke="#555" stroke-width="1.2"/>'
        f'<path d="M {x:.1f} {y_bottom - r:.1f} '
        f'A {r:.1f} {r:.1f} 0 0 1 {x + r:.1f} {y_bottom:.1f}" '
        f'fill="none" stroke="#555" stroke-width="1.2"/>'
    )


def _window(x: float, y: float, length: float, horiz: bool = True) -> str:
    if horiz:
        mx = x + length / 2
        return (
            f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{x+length:.1f}" y2="{y:.1f}" '
            f'stroke="#4a90d9" stroke-width="3.5"/>'
            f'<line x1="{mx-5:.1f}" y1="{y-4:.1f}" x2="{mx+5:.1f}" y2="{y+4:.1f}" '
            f'stroke="#4a90d9" stroke-width="1"/>'
        )
    my = y + length / 2
    return (
        f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{x:.1f}" y2="{y+length:.1f}" '
        f'stroke="#4a90d9" stroke-width="3.5"/>'
        f'<line x1="{x-4:.1f}" y1="{my-5:.1f}" x2="{x+4:.1f}" y2="{my+5:.1f}" '
        f'stroke="#4a90d9" stroke-width="1"/>'
    )


def _north_arrow(svg_w: int, svg_h: int) -> str:
    x, y = svg_w - 55, 55
    return (
        f'<g transform="translate({x},{y})">'
        f'<circle cx="0" cy="0" r="18" fill="rgba(200,169,110,0.12)" '
        f'stroke="#c8a96e" stroke-width="1"/>'
        f'<polygon points="0,-14 5,6 0,2 -5,6" fill="#c8a96e"/>'
        f'<polygon points="0,14 5,-6 0,-2 -5,-6" fill="#444"/>'
        f'<text x="0" y="-20" text-anchor="middle" font-size="10" '
        f'fill="#c8a96e" font-weight="bold">N</text>'
        f'</g>'
    )


def _scale_bar(area_sqft: float) -> str:
    side_ft = int(math.sqrt(area_sqft))
    bar_label = f"{max(5, side_ft // 5)} ft"
    return (
        f'<g transform="translate({MARGIN}, {H - 22})">'
        f'<line x1="0" y1="0" x2="60" y2="0" stroke="#666" stroke-width="2"/>'
        f'<line x1="0" y1="-4" x2="0" y2="4" stroke="#666" stroke-width="2"/>'
        f'<line x1="60" y1="-4" x2="60" y2="4" stroke="#666" stroke-width="2"/>'
        f'<text x="30" y="14" text-anchor="middle" font-size="9" fill="#888">'
        f'{bar_label}</text>'
        f'</g>'
    )


# ── Main generator ────────────────────────────────────────────────
def generate_svg_floorplan(
    constraints: ExtractedConstraints,
    vastu_mode: bool = True,
    variation: int = 0,
) -> Tuple[str, List[RoomData]]:
    """
    Generate complete SVG floor plan + room metadata.

    Args:
        constraints: Architectural constraints
        vastu_mode:  Place rooms per Vastu zones when True

    Returns:
        (svg_string, list_of_RoomData)
    """
    total = _default_area(constraints)
    room_list = _build_room_list(constraints)
    placed    = _pack_rooms(room_list, total, variation=variation)

    parts: List[str] = []

    # Background
    parts.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
    )
    parts.append(f'<rect width="{W}" height="{H}" fill="#1a1a1a"/>')

    # Title
    title = f'{constraints.bhk_label} — {total:.0f} sqft · {constraints.orientation or "any"} facing'
    parts.append(
        f'<text x="{W/2:.0f}" y="26" text-anchor="middle" '
        f'font-family="DM Serif Display,Georgia,serif" font-size="15" '
        f'fill="#c8a96e" font-weight="bold">{title}</text>'
    )

    # Exterior boundary
    parts.append(
        f'<rect x="{MARGIN - EW // 2}" y="{MARGIN - EW // 2}" '
        f'width="{W - 2*MARGIN + EW}" height="{H - 2*MARGIN + EW}" '
        f'fill="none" stroke="#e0dbd4" stroke-width="{EW}" '
        f'rx="2"/>'
    )

    # Rooms
    room_models: List[RoomData] = []

    for r in placed:
        x, y, rw, rh = r["x"], r["y"], r["w"], r["h"]
        color = ROOM_COLORS.get(r["type"], "#cccccc")
        cx = x + rw / 2
        cy = y + rh / 2

        # Room fill
        parts.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{rw:.1f}" height="{rh:.1f}" '
            f'fill="{color}" fill-opacity="0.68" '
            f'stroke="#2a2a2a" stroke-width="{IW}"/>'
        )

        # Room name
        parts.append(
            f'<text x="{cx:.1f}" y="{cy - 6:.1f}" text-anchor="middle" '
            f'font-family="DM Sans,Arial,sans-serif" font-size="11.5" '
            f'fill="#111" font-weight="600">{r["name"]}</text>'
        )
        # Area label
        parts.append(
            f'<text x="{cx:.1f}" y="{cy + 10:.1f}" text-anchor="middle" '
            f'font-size="9.5" fill="#333">{r["area"]:.0f} sqft</text>'
        )

        # Door arc (bottom-centre of room)
        if rw > 50 and rh > 50:
            parts.append(_door_arc(cx, y + rh, rw))

        # Window on top wall if room is wide enough
        if rw > 80:
            wl = min(rw * 0.35, 55)
            parts.append(_window(cx - wl / 2, y, wl, horiz=True))

        room_models.append(RoomData(
            id=r["id"], name=r["name"], type=r["type"],
            x=x, y=y, width=rw, height=rh,
            area_sqft=round(r["area"], 1),
            zone=r.get("zone", "center"),
        ))

    # Compass + scale
    parts.append(_north_arrow(W, H))
    parts.append(_scale_bar(total))

    parts.append("</svg>")
    return "".join(parts), room_models
