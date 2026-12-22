"""Capture a screen only when someone explicitly asks Nomi to look at it."""
# SPDX-License-Identifier: Apache-2.0

from io import BytesIO
from typing import Optional

from PIL import Image, ImageGrab


def capture_screen_image(
    max_side: Optional[int] = None,
    image_format: str = "PNG",
    quality: int = 82,
) -> bytes:
    """Return one in-memory image; no screenshot file is written."""

    image = ImageGrab.grab(all_screens=True).convert("RGB")
    if max_side:
        image.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    output = BytesIO()
    if image_format.upper() == "JPEG":
        image.save(output, format="JPEG", quality=quality, optimize=True)
    else:
        image.save(output, format="PNG", optimize=True)
    content = output.getvalue()
    if not content:
        raise RuntimeError("screen capture returned an empty image")
    return content
