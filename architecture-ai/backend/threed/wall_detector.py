# backend/threed/wall_detector.py
# Purpose: OpenCV wall extraction from floor plan images
# Author: ArchVastu Team | Date: 2026-05-27

"""Extract wall segments from 2D floor plan using OpenCV."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import List, Optional, Tuple

try:
    import cv2
    import numpy as np
    OPENCV_AVAILABLE = True
except ImportError:
    OPENCV_AVAILABLE = False


@dataclass
class WallSegment:
    """Single wall segment with metadata."""
    start: Tuple[float, float]
    end: Tuple[float, float]
    is_exterior: bool
    thickness: float
    length_meters: float


def detect_walls_from_image(
    image_bytes: bytes,
    total_area_sqft: float = 1200.0,
) -> List[WallSegment]:
    """
    Detect wall lines from floor plan image using Canny + Hough transform.

    Args:
        image_bytes: PNG/JPEG image bytes
        total_area_sqft: Known total area for scale calibration

    Returns:
        List of WallSegment objects
    """
    if not OPENCV_AVAILABLE:
        return _default_walls(total_area_sqft)

    import numpy as np
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_GRAYSCALE)
    if img is None:
        return _default_walls(total_area_sqft)

    blurred = cv2.GaussianBlur(img, (3, 3), 0)
    edges = cv2.Canny(blurred, 50, 150)
    kernel = np.ones((2, 2), np.uint8)
    edges = cv2.dilate(edges, kernel, iterations=2)

    lines = cv2.HoughLinesP(
        edges, rho=1, theta=np.pi / 180, threshold=80,
        minLineLength=40, maxLineGap=15,
    )

    if lines is None:
        return _default_walls(total_area_sqft)

    h, w = img.shape
    area_sqm = total_area_sqft / 10.764
    pixels_per_meter = math.sqrt((w * h) / area_sqm) if area_sqm > 0 else 50

    segments: List[WallSegment] = []
    for line in lines:
        x1, y1, x2, y2 = line[0]
        length_px = math.hypot(x2 - x1, y2 - y1)
        if length_px < 20:
            continue
        length_m = length_px / pixels_per_meter
        is_ext = (
            min(x1, x2) < 10 or min(y1, y2) < 10
            or max(x1, x2) > w - 10 or max(y1, y2) > h - 10
        )
        segments.append(WallSegment(
            start=(float(x1), float(y1)),
            end=(float(x2), float(y2)),
            is_exterior=is_ext,
            thickness=0.3 if is_ext else 0.2,
            length_meters=length_m,
        ))

    return _merge_lines(segments) if segments else _default_walls(total_area_sqft)


def _merge_lines(segments: List[WallSegment], dist_thresh: float = 5.0) -> List[WallSegment]:
    """Merge nearly duplicate wall segments."""
    if len(segments) <= 1:
        return segments
    merged = [segments[0]]
    for seg in segments[1:]:
        dup = False
        for existing in merged:
            if (
                abs(seg.start[0] - existing.start[0]) < dist_thresh
                and abs(seg.start[1] - existing.start[1]) < dist_thresh
            ):
                dup = True
                break
        if not dup:
            merged.append(seg)
    return merged[:50]


def _default_walls(area_sqft: float) -> List[WallSegment]:
    """Return rectangular default walls when OpenCV unavailable."""
    side = math.sqrt(area_sqft) * 0.3
    return [
        WallSegment((0, 0), (side, 0), True, 0.3, side),
        WallSegment((side, 0), (side, side), True, 0.3, side),
        WallSegment((side, side), (0, side), True, 0.3, side),
        WallSegment((0, side), (0, 0), True, 0.3, side),
    ]
