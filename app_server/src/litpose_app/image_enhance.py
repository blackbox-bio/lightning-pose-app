"""Display-only image enhancement for the Labeler (labels and training data are unchanged).

``clahe`` is the "Texture Boost" from the Ethos labeling GUI: CLAHE (clip limit 3,
16 x 16 tiles) on the lightness channel only, so colors keep their hue. It brings
out fur and skin texture on white mice and in dark or low-contrast frames.
"""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

ENHANCEMENTS = ("clahe",)

CLAHE_CLIP_LIMIT = 3.0
CLAHE_TILE_GRID = (16, 16)
JPEG_QUALITY = 95


def clahe_lightness(bgr: np.ndarray) -> np.ndarray:
    """CLAHE on the L channel of LAB; returns a BGR image of the same size."""
    clahe = cv2.createCLAHE(clipLimit=CLAHE_CLIP_LIMIT, tileGridSize=CLAHE_TILE_GRID)
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
    lightness, a, b = cv2.split(lab)
    lab = cv2.merge((clahe.apply(lightness), a, b))
    return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)


def enhanced_jpeg(path: Path, enhancement: str) -> bytes:
    """Read the image at ``path``, apply ``enhancement`` and encode it as JPEG."""
    if enhancement not in ENHANCEMENTS:
        raise ValueError(f"Unknown enhancement: {enhancement}")
    bgr = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if bgr is None:
        raise FileNotFoundError(path)
    ok, buf = cv2.imencode(
        ".jpg", clahe_lightness(bgr), [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY]
    )
    if not ok:
        raise ValueError(f"Could not encode enhanced image: {path}")
    return buf.tobytes()
