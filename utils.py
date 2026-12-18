"""Common constants and asset loading helper."""

import pygame
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"

# 5 strip centers (x coordinates)
LANES = (160, 280, 400, 520, 640)

def load_image(name):
    """Load an image from assets/ and cache it."""
    from assets_manager import load_image as _load_image
    return _load_image(name)