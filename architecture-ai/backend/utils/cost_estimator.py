# backend/utils/cost_estimator.py
# Purpose: Rule-based construction cost estimator (Indian city rates)
# Author: ArchVastu Team | Date: 2026-05-27

"""Construction cost calculator with 2024 Bengaluru rates and city multipliers."""

from __future__ import annotations

import math
from typing import Dict, List

from models.schemas import CostBreakdown, CostLineItem, ExtractedConstraints, QualityTier

CONSTRUCTION_RATES = {
    "basic": 1400,
    "standard": 1900,
    "premium": 2800,
    "luxury": 4500,
}

BATHROOM_COST = {"basic": 60000, "standard": 85000, "premium": 150000}
KITCHEN_COST = {"basic": 80000, "standard": 160000, "premium": 350000}

ADDITIONAL_COSTS = {
    "flooring_per_sqft": 65,
    "electrical_flat": 45000,
    "plumbing_flat": 55000,
    "painting_per_sqft": 25,
    "doors_per_unit": 8000,
    "windows_per_unit": 5000,
    "pooja_room": 40000,
    "balcony_per_sqft": 800,
    "garden_landscaping": 75000,
    "parking": 150000,
    "servant_quarters": 200000,
}

CITY_MULTIPLIERS = {
    "bengaluru": 1.0,
    "mumbai": 1.35,
    "delhi": 1.25,
    "hyderabad": 0.95,
    "pune": 1.1,
    "chennai": 1.05,
}


def format_inr_indian(amount: float) -> str:
    """
    Format amount in Indian numbering system (lakhs/crores).

    Args:
        amount: Amount in INR

    Returns:
        Formatted string like ₹32,45,000
    """
    amount = round(amount)
    s = str(abs(int(amount)))
    if len(s) <= 3:
        formatted = s
    else:
        last3 = s[-3:]
        rest = s[:-3]
        parts: List[str] = []
        while len(rest) > 2:
            parts.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            parts.insert(0, rest)
        formatted = ",".join(parts) + "," + last3
    prefix = "₹"
    if amount < 0:
        prefix = "-₹"
    if amount >= 1_00_00_000:
        crores = amount / 1_00_00_000
        return f"{prefix}{formatted} ({crores:.2f} Cr)"
    if amount >= 1_00_000:
        lakhs = amount / 1_00_000
        return f"{prefix}{formatted} ({lakhs:.2f} L)"
    return f"{prefix}{formatted}"


def calculate_emi(principal: float, annual_rate: float = 8.5, years: int = 20) -> float:
    """
    Calculate monthly EMI for home loan.

    Args:
        principal: Loan amount in INR
        annual_rate: Annual interest rate percent
        years: Loan tenure in years

    Returns:
        Monthly EMI in INR
    """
    if principal <= 0:
        return 0.0
    r = annual_rate / 12 / 100
    n = years * 12
    if r == 0:
        return principal / n
    emi = principal * r * math.pow(1 + r, n) / (math.pow(1 + r, n) - 1)
    return round(emi, 2)


def _default_area(constraints: ExtractedConstraints) -> float:
    """Estimate area when not specified."""
    if constraints.total_area_sqft:
        return constraints.total_area_sqft
    per_bedroom = 350
    base = 400
    return base + constraints.bedrooms * per_bedroom


def estimate_cost(
    constraints: ExtractedConstraints,
    quality_tier: str = "standard",
    city: str = "bengaluru",
) -> CostBreakdown:
    """
    Compute full construction cost breakdown.

    Args:
        constraints: Architectural constraints
        quality_tier: basic, standard, premium, or luxury
        city: Indian city for rate multiplier

    Returns:
        CostBreakdown with line items and EMI
    """
    tier = quality_tier.lower()
    if tier not in CONSTRUCTION_RATES:
        tier = "standard"

    city_key = city.lower().strip()
    multiplier = CITY_MULTIPLIERS.get(city_key, 1.0)
    area = _default_area(constraints)

    line_items: List[CostLineItem] = []
    structure = 0.0
    finishing = 0.0
    fixtures = 0.0

    rate = CONSTRUCTION_RATES[tier]
    structure_cost = area * rate
    line_items.append(CostLineItem(
        name=f"Structure ({tier.title()} @ ₹{rate}/sqft × {area:.0f} sqft)",
        amount_inr=structure_cost,
        category="structure",
    ))
    structure += structure_cost

    flooring = area * ADDITIONAL_COSTS["flooring_per_sqft"]
    line_items.append(CostLineItem(name="Flooring (tiles)", amount_inr=flooring, category="finishing"))
    finishing += flooring

    painting = area * ADDITIONAL_COSTS["painting_per_sqft"]
    line_items.append(CostLineItem(name="Painting", amount_inr=painting, category="finishing"))
    finishing += painting

    electrical = ADDITIONAL_COSTS["electrical_flat"]
    line_items.append(CostLineItem(name="Electrical work", amount_inr=electrical, category="finishing"))
    finishing += electrical

    plumbing = ADDITIONAL_COSTS["plumbing_flat"]
    line_items.append(CostLineItem(name="Plumbing work", amount_inr=plumbing, category="finishing"))
    finishing += plumbing

    bath_tier = "standard" if tier in ("basic", "standard") else "premium"
    bath_unit = BATHROOM_COST.get(bath_tier, 85000)
    bath_total = constraints.bathrooms * bath_unit
    if constraints.bathrooms > 0:
        line_items.append(CostLineItem(
            name=f"Bathrooms ({constraints.bathrooms} × ₹{bath_unit:,})",
            amount_inr=bath_total,
            category="fixtures",
        ))
        fixtures += bath_total

    if constraints.kitchen:
        kitchen_tier = "standard" if tier != "luxury" else "premium"
        if constraints.kitchen_type == "modular":
            kitchen_tier = "premium"
        k_cost = KITCHEN_COST.get(kitchen_tier, 160000)
        line_items.append(CostLineItem(name=f"Kitchen ({kitchen_tier})", amount_inr=k_cost, category="fixtures"))
        fixtures += k_cost

    num_doors = max(4, constraints.bedrooms + constraints.bathrooms + 2)
    doors = num_doors * ADDITIONAL_COSTS["doors_per_unit"]
    line_items.append(CostLineItem(name=f"Doors ({num_doors} units)", amount_inr=doors, category="fixtures"))
    fixtures += doors

    num_windows = max(6, constraints.bedrooms * 2 + 2)
    windows = num_windows * ADDITIONAL_COSTS["windows_per_unit"]
    line_items.append(CostLineItem(name=f"Windows ({num_windows} units)", amount_inr=windows, category="fixtures"))
    fixtures += windows

    if constraints.pooja_room:
        line_items.append(CostLineItem(name="Pooja room", amount_inr=ADDITIONAL_COSTS["pooja_room"], category="fixtures"))
        fixtures += ADDITIONAL_COSTS["pooja_room"]

    if constraints.balcony:
        balcony_area = area * 0.05
        b_cost = balcony_area * ADDITIONAL_COSTS["balcony_per_sqft"]
        line_items.append(CostLineItem(name="Balcony", amount_inr=b_cost, category="fixtures"))
        fixtures += b_cost

    if constraints.garden:
        line_items.append(CostLineItem(name="Garden landscaping", amount_inr=ADDITIONAL_COSTS["garden_landscaping"], category="fixtures"))
        fixtures += ADDITIONAL_COSTS["garden_landscaping"]

    if constraints.garage:
        line_items.append(CostLineItem(name="Parking/garage", amount_inr=ADDITIONAL_COSTS["parking"], category="fixtures"))
        fixtures += ADDITIONAL_COSTS["parking"]

    if constraints.servant_quarters:
        line_items.append(CostLineItem(name="Servant quarters", amount_inr=ADDITIONAL_COSTS["servant_quarters"], category="fixtures"))
        fixtures += ADDITIONAL_COSTS["servant_quarters"]

    subtotal = structure + finishing + fixtures
    grand_total = subtotal * multiplier

    tier_comparison: Dict[str, float] = {}
    for t in CONSTRUCTION_RATES:
        tier_comparison[t] = round(area * CONSTRUCTION_RATES[t] * multiplier + finishing + fixtures * 0.85, 0)

    loan_amount = grand_total * 0.8
    emi = calculate_emi(loan_amount)

    return CostBreakdown(
        line_items=line_items,
        structure_subtotal=round(structure, 2),
        finishing_subtotal=round(finishing, 2),
        fixtures_subtotal=round(fixtures, 2),
        grand_total_inr=round(grand_total, 2),
        grand_total_formatted=format_inr_indian(grand_total),
        cost_per_sqft=round(grand_total / area, 2) if area else 0,
        quality_tier=tier,
        city=city_key,
        emi_monthly_inr=emi,
        emi_formatted=f"{format_inr_indian(emi)}/month (80% loan, 8.5%, 20yr)",
        tier_comparison=tier_comparison,
    )
