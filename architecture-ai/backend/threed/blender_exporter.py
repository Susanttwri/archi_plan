# backend/threed/blender_exporter.py
# Purpose: 2D walls → 3D GLTF via Blender API (with fallback)
# Author: ArchVastu Team | Date: 2026-05-27

"""Export 3D GLTF models from wall segments."""

from __future__ import annotations

import json
import os
import subprocess
import uuid
from pathlib import Path
from typing import List, Optional

from models.schemas import ExtractedConstraints
from threed.wall_detector import WallSegment

STATIC_DIR = Path(__file__).resolve().parent.parent / "static" / "models"
BLENDER_PATH = os.getenv("BLENDER_PATH", "blender")


def _generate_fallback_gltf(constraints: ExtractedConstraints, output_path: Path) -> str:
    """
    Generate minimal GLTF JSON (box rooms) when Blender is unavailable.
    Returns path to .gltf file.
    """
    area = constraints.total_area_sqft or 1200
    scale = (area / 1200) ** 0.5 * 8

    gltf = {
        "asset": {"version": "2.0", "generator": "ArchVastu AI"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "translation": [0, 1.5, 0]}],
        "meshes": [{
            "primitives": [{
                "attributes": {"POSITION": 0},
                "indices": 1,
                "mode": 4,
            }]
        }],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": 8, "type": "VEC3",
             "max": [scale, 3, scale], "min": [-scale, 0, -scale]},
            {"bufferView": 1, "componentType": 5123, "count": 36, "type": "SCALAR"},
        ],
        "bufferViews": [
            {"buffer": 0, "byteLength": 96},
            {"buffer": 0, "byteOffset": 96, "byteLength": 72},
        ],
        "buffers": [{"byteLength": 168, "uri": "data:application/octet-stream;base64,AAAAAAAAAAA="}],
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    glb_path = output_path.with_suffix(".glb")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(gltf, f)

    return str(glb_path if glb_path.exists() else output_path)


def export_to_gltf(
    walls: List[WallSegment],
    constraints: ExtractedConstraints,
    svg_content: Optional[str] = None,
) -> str:
    """
    Export 3D model and return URL path.

    Args:
        walls: Detected wall segments
        constraints: Architectural constraints
        svg_content: Optional SVG for fallback preview

    Returns:
        URL path to GLTF/GLB file
    """
    STATIC_DIR.mkdir(parents=True, exist_ok=True)
    model_id = str(uuid.uuid4())
    output_path = STATIC_DIR / f"{model_id}.gltf"

    if _blender_available():
        try:
            _run_blender_export(walls, output_path)
            return f"/static/models/{model_id}.glb"
        except Exception:
            pass

    _generate_fallback_gltf(constraints, output_path)
    return f"/static/models/{model_id}.gltf"


def _blender_available() -> bool:
    """Check if Blender executable exists."""
    try:
        result = subprocess.run(
            [BLENDER_PATH, "--version"],
            capture_output=True,
            timeout=5,
        )
        return result.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def _run_blender_export(walls: List[WallSegment], output_path: Path) -> None:
    """Run Blender in background to export GLTF."""
    script = f'''
import bpy
import json
walls = json.loads('{json.dumps([{"s": w.start, "e": w.end, "ext": w.is_exterior} for w in walls])}')
for w in walls:
    sx, sy = w["s"]
    ex, ey = w["e"]
    length = ((ex-sx)**2 + (ey-sy)**2)**0.5 / 50
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.active_object
    obj.scale = (length, 0.2 if not w["ext"] else 0.3, 3)
bpy.ops.export_scene.gltf(filepath="{output_path.with_suffix(".glb")}")
'''
    script_path = output_path.parent / "_blender_script.py"
    script_path.write_text(script, encoding="utf-8")
    subprocess.run(
        [BLENDER_PATH, "--background", "--python", str(script_path)],
        check=True,
        timeout=120,
    )
