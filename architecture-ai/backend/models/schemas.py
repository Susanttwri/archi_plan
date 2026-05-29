# backend/models/schemas.py
# Purpose: Pydantic v2 request/response models for ArchVastu AI API
# Author: ArchVastu Team | Date: 2026-05-27

"""All Pydantic schemas for request/response validation."""

from __future__ import annotations

from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class RoomStyle(str, Enum):
    MODERN = "modern"
    TRADITIONAL = "traditional"
    MINIMALIST = "minimalist"
    VILLA = "villa"
    LUXURY = "luxury"
    CONTEMPORARY = "contemporary"
    CLASSIC = "classic"
    APARTMENT = "apartment"


class Direction(str, Enum):
    NORTH = "north"
    SOUTH = "south"
    EAST = "east"
    WEST = "west"
    NORTHEAST = "northeast"
    SOUTHEAST = "southeast"


class QualityTier(str, Enum):
    BASIC = "basic"
    STANDARD = "standard"
    PREMIUM = "premium"
    LUXURY = "luxury"


class ExtractedConstraints(BaseModel):
    """Structured constraints extracted from natural language input."""

    bedrooms: int = Field(2, ge=0, le=10, description="Number of bedrooms")
    bathrooms: int = Field(1, ge=0, le=10, description="Number of bathrooms")
    kitchen: bool = Field(True, description="Whether kitchen is requested")
    kitchen_type: str = Field("closed", description="open, closed, or modular")
    living_room: bool = Field(True, description="Living room present")
    dining_room: bool = Field(False, description="Dining room present")
    pooja_room: bool = Field(False, description="Pooja/mandir room")
    balcony: bool = Field(False, description="Balcony present")
    study_room: bool = Field(False, description="Study/office room")
    servant_quarters: bool = Field(False, description="Servant quarters")
    garden: bool = Field(False, description="Garden area")
    garage: bool = Field(False, description="Garage/parking")
    store_room: bool = Field(False, description="Store/utility room")
    total_area_sqft: Optional[float] = Field(None, description="Total area in sqft")
    orientation: Optional[str] = Field(None, description="Plot/entrance orientation")
    style: str = Field("modern", description="Architectural style")
    bhk_label: str = Field("2BHK", description="BHK label e.g. 3BHK")
    adjacency_rules: List[str] = Field(default_factory=list, description="Adjacency constraints")
    validation_errors: List[str] = Field(default_factory=list)
    validation_warnings: List[str] = Field(default_factory=list)
    confidence_score: float = Field(0.85, ge=0.0, le=1.0)

    model_config = {"json_schema_extra": {
        "example": {
            "bedrooms": 3,
            "bathrooms": 2,
            "kitchen": True,
            "kitchen_type": "open",
            "living_room": True,
            "dining_room": False,
            "pooja_room": True,
            "balcony": True,
            "study_room": False,
            "servant_quarters": False,
            "garden": False,
            "garage": False,
            "store_room": False,
            "total_area_sqft": 1200.0,
            "orientation": "south",
            "style": "modern",
            "bhk_label": "3BHK",
            "adjacency_rules": ["master_bedroom_near_bathroom"],
            "validation_errors": [],
            "validation_warnings": [],
            "confidence_score": 0.92,
        }
    }}


class TextInputRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=500, description="User description")


class TranscribeResponse(BaseModel):
    text: str
    language: str = "en"
    duration: float = 0.0


class ValidationResult(BaseModel):
    is_valid: bool
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


class RoomPosition(BaseModel):
    name: str
    zone: str = Field(..., description="north, south, east, west, northeast, etc.")
    area_sqft: Optional[float] = None


class VastuReport(BaseModel):
    overall_score: int = Field(..., ge=0, le=100)
    grade: str
    compliant_rules: List[str] = Field(default_factory=list)
    violations: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    room_wise_analysis: Dict[str, str] = Field(default_factory=dict)


class VastuCheckRequest(BaseModel):
    constraints: ExtractedConstraints
    room_positions: Optional[Dict[str, str]] = None


class CostLineItem(BaseModel):
    name: str
    amount_inr: float
    category: str


class CostBreakdown(BaseModel):
    line_items: List[CostLineItem]
    structure_subtotal: float
    finishing_subtotal: float
    fixtures_subtotal: float
    grand_total_inr: float
    grand_total_formatted: str
    cost_per_sqft: float
    quality_tier: str
    city: str
    emi_monthly_inr: float
    emi_formatted: str
    tier_comparison: Dict[str, float] = Field(default_factory=dict)


class CostEstimateRequest(BaseModel):
    constraints: ExtractedConstraints
    quality_tier: QualityTier = QualityTier.STANDARD
    city: str = "bengaluru"


class RoomData(BaseModel):
    id: str
    name: str
    type: str
    x: float
    y: float
    width: float
    height: float
    area_sqft: float
    zone: str = "center"


class FloorPlanRequest(BaseModel):
    constraints: ExtractedConstraints
    vastu_mode: bool = True
    variation: int = Field(0, ge=0, le=999, description="Layout variation seed")


class FloorPlanResponse(BaseModel):
    svg: str
    image_base64: Optional[str] = None
    room_data: List[RoomData] = Field(default_factory=list)
    generation_time_ms: float = 0.0


class ThreeDRequest(BaseModel):
    svg: str
    constraints: ExtractedConstraints


class ThreeDResponse(BaseModel):
    gltf_url: Optional[str] = None
    fallback_svg: Optional[str] = None
    message: str = ""


class RefineRequest(BaseModel):
    previous_constraints: ExtractedConstraints
    user_message: str = Field(..., min_length=1, max_length=500)


class RefineResponse(BaseModel):
    constraints: ExtractedConstraints
    change_summary: List[str] = Field(default_factory=list)


class HistoryEntry(BaseModel):
    id: int
    name: Optional[str] = None
    input_text: str
    constraints_json: Dict[str, Any]
    vastu_score: Optional[int] = None
    cost_total: Optional[float] = None
    created_at: str


class RenameHistoryRequest(BaseModel):
    name: str


class HealthResponse(BaseModel):
    status: str
    app_name: str
    version: str
    database: str
    bert_model: str
    housegan_model: str
    whisper_model: str


class ErrorResponse(BaseModel):
    detail: str
    error_code: Optional[str] = None
