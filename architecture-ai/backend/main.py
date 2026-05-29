# backend/main.py
# Purpose: FastAPI application — all routes, middleware, startup
# Author: ArchVastu Team | Date: 2026-05-27

"""ArchVastu AI FastAPI backend."""

from __future__ import annotations

import io
import logging
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import List

import aiofiles
from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from floorplan.housegan_wrapper import generate_floorplan
from models.schemas import (
    CostEstimateRequest,
    ExtractedConstraints,
    FloorPlanRequest,
    HealthResponse,
    RefineRequest,
    RefineResponse,
    RenameHistoryRequest,
    TextInputRequest,
    ThreeDRequest,
    ThreeDResponse,
    TranscribeResponse,
    VastuCheckRequest,
)
from nlp.bert_extractor import BERTExtractor
from nlp.intent_extractor import extract_constraints
from threed.blender_exporter import export_to_gltf
from threed.wall_detector import detect_walls_from_image
from utils.cost_estimator import estimate_cost
from utils.database import delete_history, get_history, init_db, rename_history, save_history
from utils.logger import setup_logging
from utils.vastu_checker import check_vastu

load_dotenv()
setup_logging()
logger = logging.getLogger("archvastu.main")

APP_NAME = os.getenv("APP_NAME", "ArchVastu AI")
APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
ALLOWED_ORIGINS = os.getenv(
    "ALLOWED_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174"
).split(",")

bert_extractor: BERTExtractor | None = None
whisper_model = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    global bert_extractor, whisper_model
    await init_db()
    logger.info("Database initialized")

    bert_extractor = BERTExtractor()
    if bert_extractor._use_bert:
        logger.info("BERT NER model: LOADED")
    else:
        logger.info("BERT NER model: NOT FOUND, using spaCy fallback")

    try:
        import whisper
        model_size = os.getenv("WHISPER_MODEL_SIZE", "base")
        whisper_model = whisper.load_model(model_size)
        logger.info("Loaded Whisper model: %s", model_size)
    except Exception as exc:
        logger.warning("Whisper not loaded: %s", exc)
        whisper_model = None

    static = Path(__file__).parent / "static"
    static.mkdir(exist_ok=True)
    (static / "models").mkdir(exist_ok=True)
    yield
    logger.info("Application shutdown")


app = FastAPI(title=APP_NAME, version=APP_VERSION, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

static_path = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=str(static_path)), name="static")


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log request method, path, and duration."""
    start = time.perf_counter()
    response = await call_next(request)
    duration = (time.perf_counter() - start) * 1000
    logger.info("%s %s — %.1fms", request.method, request.url.path, duration)
    return response


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Catch unhandled exceptions."""
    logger.exception("Unhandled error on %s: %s", request.url.path, exc)
    return JSONResponse(status_code=500, content={"detail": str(exc)})


@app.get("/api/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    from floorplan.housegan_wrapper import HOUSEGAN_AVAILABLE
    return HealthResponse(
        status="ok",
        app_name=APP_NAME,
        version=APP_VERSION,
        database="connected",
        bert_model="loaded" if bert_extractor and bert_extractor._use_bert else "fallback",
        housegan_model="loaded" if HOUSEGAN_AVAILABLE else "svg_fallback",
        whisper_model="loaded" if whisper_model else "not_loaded",
    )


@app.post("/api/extract-constraints", response_model=ExtractedConstraints)
async def api_extract_constraints(body: TextInputRequest):
    """Extract architectural constraints from text."""
    if not body.text.strip():
        raise HTTPException(status_code=422, detail="Text cannot be empty")
    try:
        if bert_extractor:
            return bert_extractor.extract(body.text)
        return extract_constraints(body.text)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Extraction failed: {exc}") from exc


@app.post("/api/transcribe", response_model=TranscribeResponse)
async def api_transcribe(audio: UploadFile = File(...)):
    """Transcribe audio using Whisper."""
    allowed_prefixes = ("audio/webm", "audio/wav", "audio/x-wav", "audio/mpeg",
                         "audio/mp3", "audio/ogg", "audio/mp4")
    ctype = (audio.content_type or "").split(";")[0].strip()
    if ctype and not any(ctype.startswith(p) for p in allowed_prefixes):
        raise HTTPException(status_code=415, detail=f"Unsupported format: {audio.content_type}")

    data = await audio.read()
    if not data:
        raise HTTPException(status_code=422, detail="Empty audio file")

    if whisper_model is None:
        raise HTTPException(
            status_code=503,
            detail="Whisper not available. Install: pip install openai-whisper",
        )

    try:
        import tempfile
        suffix = ".webm" if "webm" in (audio.content_type or "") else ".wav"
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            tmp.write(data)
            tmp_path = tmp.name

        result = whisper_model.transcribe(tmp_path)
        os.unlink(tmp_path)
        return TranscribeResponse(
            text=result.get("text", "").strip(),
            language=result.get("language", "en"),
            duration=result.get("duration", 0.0) or 0.0,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Transcription failed: {exc}") from exc


@app.post("/api/generate-floorplan")
async def api_generate_floorplan(body: FloorPlanRequest):
    """Generate SVG floor plan from constraints."""
    if body.constraints.validation_errors:
        raise HTTPException(
            status_code=422,
            detail={"errors": body.constraints.validation_errors},
        )
    try:
        result = generate_floorplan(body.constraints, vastu_mode=body.vastu_mode, variation=body.variation)
        vastu = check_vastu(body.constraints)
        cost = estimate_cost(body.constraints)
        await save_history(
            input_text=body.constraints.bhk_label,
            constraints=body.constraints.model_dump(),
            vastu_score=vastu.overall_score,
            cost_total=cost.grand_total_inr,
            svg_preview=result.svg[:500],
        )
        return result
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Generation failed: {exc}") from exc


@app.post("/api/vastu-check")
async def api_vastu_check(body: VastuCheckRequest):
    """Run Vastu compliance check."""
    try:
        return check_vastu(body.constraints, body.room_positions)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/estimate-cost")
async def api_estimate_cost(body: CostEstimateRequest):
    """Estimate construction cost."""
    try:
        return estimate_cost(body.constraints, body.quality_tier.value, body.city)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/refine", response_model=RefineResponse)
async def api_refine(body: RefineRequest):
    """Refine constraints based on conversational follow-up."""
    try:
        delta = extract_constraints(body.user_message)
        prev = body.previous_constraints.model_dump()
        changes: List[str] = []

        for field in [
            "bedrooms", "bathrooms", "kitchen_type", "pooja_room", "balcony",
            "orientation", "total_area_sqft", "style",
        ]:
            new_val = getattr(delta, field)
            old_val = prev.get(field)
            if new_val != old_val and new_val is not None:
                prev[field] = new_val
                changes.append(f"Updated {field}: {old_val} → {new_val}")

        if "add pooja" in body.user_message.lower():
            prev["pooja_room"] = True
            changes.append("Added pooja room")
        if "balcony" in body.user_message.lower() and "add" in body.user_message.lower():
            prev["balcony"] = True
            changes.append("Added balcony")
        if "east" in body.user_message.lower() and "orient" in body.user_message.lower():
            prev["orientation"] = "east"
            changes.append("Changed orientation to east")
        if "bigger" in body.user_message.lower() and "bedroom" in body.user_message.lower():
            area = prev.get("total_area_sqft") or 1000
            prev["total_area_sqft"] = area * 1.15
            changes.append(f"Increased area to {prev['total_area_sqft']:.0f} sqft")

        updated = ExtractedConstraints(**prev)
        from nlp.validator import validate_constraints
        errors, warnings = validate_constraints(updated)
        updated.validation_errors = errors
        updated.validation_warnings = warnings

        return RefineResponse(constraints=updated, change_summary=changes or ["No changes detected"])
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/generate-3d", response_model=ThreeDResponse)
async def api_generate_3d(body: ThreeDRequest):
    """Generate 3D GLTF model from floor plan."""
    try:
        svg_bytes = body.svg.encode("utf-8")
        walls = detect_walls_from_image(svg_bytes, body.constraints.total_area_sqft or 1200)
        url = export_to_gltf(walls, body.constraints, body.svg)
        return ThreeDResponse(gltf_url=url, message="3D model generated")
    except Exception as exc:
        return ThreeDResponse(
            fallback_svg=body.svg,
            message=f"3D export fallback: {exc}",
        )


@app.post("/api/export-pdf")
async def api_export_pdf(body: CostEstimateRequest):
    """Generate a downloadable PDF design report."""
    try:
        from utils.pdf_generator import generate_pdf_report
        vastu = check_vastu(body.constraints)
        cost = estimate_cost(body.constraints, body.quality_tier.value, body.city)
        pdf_bytes = generate_pdf_report(body.constraints, vastu, cost)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": "attachment; filename=archvastu-report.pdf"},
        )
    except ImportError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {exc}") from exc


@app.get("/api/history")
async def api_history():
    """Get generation history."""
    try:
        return await get_history(limit=20)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.patch("/api/history/{entry_id}/name")
async def api_rename_history(entry_id: int, body: RenameHistoryRequest):
    """Rename a saved project in history."""
    name = body.name.strip()[:80]
    if not name:
        raise HTTPException(status_code=422, detail="Name cannot be empty")
    renamed = await rename_history(entry_id, name)
    if not renamed:
        raise HTTPException(status_code=404, detail="History entry not found")
    return {"renamed": True, "id": entry_id, "name": name}


@app.delete("/api/history/{entry_id}")
async def api_delete_history(entry_id: int):
    """Delete a history entry."""
    deleted = await delete_history(entry_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="History entry not found")
    return {"deleted": True, "id": entry_id}
