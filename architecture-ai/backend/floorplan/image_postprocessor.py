# backend/floorplan/image_postprocessor.py
# Purpose: Post-process HouseGAN floor plan images
# Author: ArchVastu Team | Date: 2026-05-27

"""Clean and enhance generated floor plan images."""

from __future__ import annotations

import base64
import io
from typing import Optional, Tuple

try:
    import numpy as np
    from PIL import Image, ImageFilter
    CV_AVAILABLE = True
except ImportError:
    CV_AVAILABLE = False


def postprocess_image(image_bytes: bytes, target_size: Tuple[int, int] = (512, 512)) -> bytes:
    """
    Apply denoising and contrast enhancement to floor plan image.

    Args:
        image_bytes: Raw PNG/JPEG bytes
        target_size: Output dimensions

    Returns:
        Processed image bytes
    """
    if not CV_AVAILABLE:
        return image_bytes

    img = Image.open(io.BytesIO(image_bytes)).convert("L")
    img = img.resize(target_size, Image.Resampling.LANCZOS)
    img = img.filter(ImageFilter.MedianFilter(size=3))
    img = img.point(lambda p: 0 if p < 128 else 255)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def image_to_base64(image_bytes: bytes) -> str:
    """Encode image bytes as base64 data URI."""
    b64 = base64.b64encode(image_bytes).decode("ascii")
    return f"data:image/png;base64,{b64}"
