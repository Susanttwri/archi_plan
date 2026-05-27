# backend/utils/vastu_checker.py
# Purpose: India-specific Vastu Shastra rule engine (30 rules)
# Author: ArchVastu Team | Date: 2026-05-27

"""Complete Vastu Shastra compliance checker integrated into the generation pipeline."""

from __future__ import annotations

from typing import Dict, List, Optional

from models.schemas import ExtractedConstraints, VastuReport

BASE_SCORE = 60

ZONE_ALIASES = {
    "ne": "northeast",
    "nw": "northwest",
    "se": "southeast",
    "sw": "southwest",
    "n": "north",
    "s": "south",
    "e": "east",
    "w": "west",
}


def _normalize_zone(zone: Optional[str]) -> str:
    """Normalize zone string to lowercase canonical form."""
    if not zone:
        return "center"
    z = zone.lower().strip().replace("-", "").replace("_", "")
    return ZONE_ALIASES.get(z, z)


def _grade_from_score(score: int) -> str:
    """Map numeric score to human-readable grade."""
    if score >= 85:
        return "Excellent (85+)"
    if score >= 70:
        return "Good (70-84)"
    if score >= 55:
        return "Average (55-69)"
    return "Poor (<55)"


def _default_room_positions(constraints: ExtractedConstraints) -> Dict[str, str]:
    """
    Assign default Vastu zones when explicit positions are not provided.
    Uses orientation and room flags to place rooms logically.
    """
    orient = _normalize_zone(constraints.orientation or "north")
    positions: Dict[str, str] = {
        "entrance": orient,
        "living_room": "north" if orient != "north" else "east",
        "kitchen": "southeast",
        "master_bedroom": "southwest",
        "bedroom_2": "west",
        "bedroom_3": "northwest",
        "guest_bedroom": "northwest",
        "children_bedroom": "west",
        "bathroom_1": "northwest",
        "bathroom_2": "west",
        "pooja_room": "northeast",
        "dining_room": "west",
        "balcony": "north",
        "staircase": "south",
        "brahmasthan": "center",
    }
    if constraints.pooja_room:
        positions["pooja_room"] = "northeast"
    if constraints.kitchen_type == "open":
        positions["kitchen"] = "southeast"
    return positions


def check_vastu(
    constraints: ExtractedConstraints,
    room_positions: Optional[Dict[str, str]] = None,
) -> VastuReport:
    """
    Evaluate floor plan constraints against 30 Vastu rules.

    Args:
        constraints: Extracted architectural constraints
        room_positions: Optional dict mapping room name to zone

    Returns:
        VastuReport with score, violations, and recommendations
    """
    score = BASE_SCORE
    compliant: List[str] = []
    violations: List[str] = []
    warnings: List[str] = []
    recommendations: List[str] = []
    room_analysis: Dict[str, str] = {}

    positions = _default_room_positions(constraints)
    explicit_layout = room_positions is not None and len(room_positions) >= 3
    if room_positions:
        for k, v in room_positions.items():
            positions[k] = _normalize_zone(v)

    entrance = _normalize_zone(positions.get("entrance", constraints.orientation or "north"))
    kitchen = _normalize_zone(positions.get("kitchen", "southeast"))
    master = _normalize_zone(positions.get("master_bedroom", "southwest"))
    pooja = _normalize_zone(positions.get("pooja_room", "northeast"))
    bath1 = _normalize_zone(positions.get("bathroom_1", "northwest"))
    living = _normalize_zone(positions.get("living_room", "north"))
    brahmasthan = _normalize_zone(positions.get("brahmasthan", "center"))
    staircase = _normalize_zone(positions.get("staircase", "south"))

    # ─── ENTRANCE (Rules 1-5) ───────────────────────────────────────────
    entrance_scores = {
        "northeast": 20, "east": 15, "north": 15, "south": 5, "west": -10,
        "southwest": -20, "southeast": 5,
    }
    delta = entrance_scores.get(entrance, 0)
    score += delta
    if delta >= 15:
        compliant.append(f"Rule 1: {entrance.title()} entrance is auspicious (+{delta})")
        room_analysis["entrance"] = "Excellent — prosperity direction"
    elif delta < 0:
        violations.append(f"Rule 1: {entrance.title()} entrance is less ideal ({delta} pts)")
        room_analysis["entrance"] = "Needs remedy — consider NE or East entrance"
        recommendations.append("Relocate main door to East or Northeast if plot allows")
        score -= 8
    else:
        warnings.append(f"Rule 1: {entrance.title()} entrance is acceptable with remedies")
        room_analysis["entrance"] = "Acceptable with Vastu remedies"

    if entrance == "southwest":
        violations.append("Rule 5: Entrance in Southwest corner — severe violation")
        score -= 15
        recommendations.append("Avoid southwest entrance; use northeast or east instead")

    recommendations.append("Rule 4: Main door should open inward, clockwise")
    warnings.append("Rule 3: Ensure proper threshold (doorstep) at main entrance")

    # ─── KITCHEN (Rules 6-10) ─────────────────────────────────────────────
    kitchen_scores = {
        "southeast": 15, "northwest": 5, "northeast": -25, "southwest": -20,
        "south": -10, "east": 5,
    }
    kd = kitchen_scores.get(kitchen, 0)
    score += kd if explicit_layout else min(max(0, kd), 4)
    if kd >= 10:
        compliant.append(f"Rule 6: Kitchen in {kitchen.title()} — Agni zone ideal (+{kd})")
        room_analysis["kitchen"] = "Ideal — Southeast (Agni) placement"
    elif kd <= -20:
        violations.append(f"Rule 6: Kitchen in {kitchen.title()} — strictly avoid ({kd})")
        room_analysis["kitchen"] = "Violation — relocate to Southeast"
        recommendations.append("Move kitchen to Southeast corner for Vastu compliance")
    else:
        warnings.append(f"Rule 6: Kitchen in {kitchen.title()} — suboptimal ({kd})")
        room_analysis["kitchen"] = "Acceptable with adjustments"

    recommendations.append("Rule 7: Kitchen sink should face East")
    recommendations.append("Rule 8: Cooking platform should face East when possible")
    if bath1 == "northeast" or _normalize_zone(positions.get("bathroom_2")) == "northeast":
        warnings.append("Rule 9: Keep kitchen wall separate from bathroom")

    # ─── BEDROOM (Rules 11-15) ────────────────────────────────────────────
    master_scores = {"southwest": 12, "south": 8, "west": 5, "southeast": -15, "northeast": -10}
    md = master_scores.get(master, 0)
    score += md if explicit_layout else min(max(0, md), 3)
    if md >= 10:
        compliant.append(f"Rule 11: Master bedroom in {master.title()} — stability (+{md})")
        room_analysis["master_bedroom"] = "Ideal — Southwest for stability"
    elif md < 0:
        violations.append(f"Rule 11: Master bedroom in {master.title()} — health risk ({md})")
        room_analysis["master_bedroom"] = "Relocate to Southwest"
        recommendations.append("Place master bedroom in Southwest for stability")

    recommendations.append("Rule 12: Sleep with head towards South or East")
    recommendations.append("Rule 13: Avoid mirror directly facing the bed")
    if constraints.bedrooms >= 2:
        recommendations.append("Rule 14: Children's room in West/Northwest is favorable")
    recommendations.append("Rule 15: Guest room in Northwest is ideal")

    # ─── BATHROOM (Rules 16-18) ───────────────────────────────────────────
    bath_scores = {"northwest": 10, "west": 8, "northeast": -25, "southeast": -10, "southwest": -5}
    bd = bath_scores.get(bath1, 0)
    score += bd if explicit_layout else min(max(0, bd), 3)
    if bd >= 8:
        compliant.append(f"Rule 16: Bathroom in {bath1.title()} — ideal (+{bd})")
        room_analysis["bathroom"] = "Good placement"
    elif bd <= -20:
        violations.append(f"Rule 16: Bathroom in {bath1.title()} — most inauspicious ({bd})")
        room_analysis["bathroom"] = "Critical — never place bathroom in Northeast"
        recommendations.append("Relocate bathroom to Northwest or West")

    if constraints.pooja_room and bath1 in ("northeast", "east") and pooja in ("northeast", "east"):
        violations.append("Rule 17: Bathroom should not share wall with pooja room")
        score -= 20
        recommendations.append("Separate pooja room from bathroom walls")

    if brahmasthan != "center" and "living" not in brahmasthan:
        warnings.append("Rule 18: Avoid heavy bathroom placement at house center")

    # ─── POOJA (Rules 19-21) ──────────────────────────────────────────────
    if constraints.pooja_room:
        pooja_scores = {"northeast": 15, "east": 8, "north": 8, "south": -15, "southwest": -10}
        pd = pooja_scores.get(pooja, 0)
        score += pd if explicit_layout else min(max(0, pd), 3)
        if pd >= 10:
            compliant.append(f"Rule 19: Pooja room in {pooja.title()} — auspicious (+{pd})")
            room_analysis["pooja_room"] = "Highly auspicious placement"
        elif pd < 0:
            violations.append(f"Rule 19: Pooja room in {pooja.title()} — avoid ({pd})")
            recommendations.append("Place pooja room in Northeast corner")
        recommendations.append("Rule 21: Pooja room door ideally faces East")

    # ─── LIVING (Rules 22-24) ─────────────────────────────────────────────
    living_scores = {"north": 10, "east": 10, "northeast": 12, "southeast": -5, "southwest": -5}
    ld = living_scores.get(living, 0)
    score += ld if explicit_layout else min(max(0, ld), 3)
    if ld >= 10:
        compliant.append(f"Rule 22: Living room in {living.title()} — ideal (+{ld})")
        room_analysis["living_room"] = "Excellent for guests and family"
    recommendations.append("Rule 23: Main sofa should face East or South")
    recommendations.append("Rule 24: Place heavy furniture on South or West walls")

    # ─── GENERAL (Rules 25-30) ────────────────────────────────────────────
    if brahmasthan == "center":
        compliant.append("Rule 25: Brahmasthan (center) kept open/light")
    else:
        warnings.append("Rule 25: Keep center of house (Brahmasthan) open and light")
        score -= 5

    recommendations.append("Rule 26: Avoid exposed beams at center of rooms")
    if staircase == "northeast":
        violations.append("Rule 27: Staircase in Northeast — avoid")
        score -= 15
        recommendations.append("Move staircase away from Northeast corner")
    else:
        recommendations.append("Rule 27: Keep staircase away from Northeast corner")

    recommendations.append("Rule 28: Windows on East/North bring morning light")
    recommendations.append("Rule 29: Square or rectangular plot shape is ideal")
    if kitchen == "northeast" or master == "northeast":
        violations.append("Rule 30: Northeast zone should not be heavy/blocked")
        score -= 10
    elif entrance in ("west", "southwest"):
        score -= 5
        warnings.append("Rule 30: Review overall directional balance for this plot")
    else:
        compliant.append("Rule 30: Northeast zone not excessively blocked")

    score = max(0, min(100, score))

    if not recommendations:
        recommendations.append("Consult a Vastu expert for plot-specific remedies")

    return VastuReport(
        overall_score=score,
        grade=_grade_from_score(score),
        compliant_rules=compliant,
        violations=violations,
        warnings=warnings,
        recommendations=recommendations,
        room_wise_analysis=room_analysis,
    )
