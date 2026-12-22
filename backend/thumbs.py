"""Small preview copies of images, so the UI doesn't load full-size files.

Thumbnails are made the first time they're viewed and kept in data/thumbs/.
That folder is only a cache: delete it and it gets rebuilt. Originals in
data/images/ are never modified.
"""
from __future__ import annotations

import logging
import threading
from pathlib import Path

from PIL import Image, ImageOps

from . import config

log = logging.getLogger("genai")

# Largest thumbnail size. Images are scaled to fit, keeping their proportions.
# Results show about 430px wide, so 800 stays sharp on high-DPI screens.
MAX_SIZE = (800, 1600)

# Make one thumbnail at a time: decoding many 4K images at once eats memory.
_lock = threading.Lock()


def _thumb_path(filename: str) -> Path:
    return config.THUMBS_DIR / f"{filename}.webp"


def get_thumb(filename: str) -> Path | None:
    """Return the thumbnail for an image file, creating it if needed.

    Returns None if one can't be made (e.g. an SVG); show the original instead.
    """
    dest = _thumb_path(filename)
    with _lock:
        if dest.exists():
            return dest
        try:
            with Image.open(config.IMAGES_DIR / filename) as original:
                img = ImageOps.exif_transpose(original)  # respect phone-photo rotation
                img.thumbnail(MAX_SIZE)  # keeps proportions, never enlarges
                # Write then rename, so a crash can't leave a half-written file.
                tmp = dest.with_suffix(".tmp")
                img.save(tmp, "WEBP", quality=85)
                tmp.replace(dest)
            return dest
        except Exception as exc:  # noqa: BLE001 - a preview must never break the UI
            log.warning("Could not make a thumbnail for %s: %s", filename, exc)
            return None


def delete_thumb(filename: str) -> None:
    with _lock:
        _thumb_path(filename).unlink(missing_ok=True)
