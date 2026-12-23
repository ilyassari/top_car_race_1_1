"""Common constants and asset loading helper."""

import pygame
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"

# 5 strip centers (x coordinates)
LANES = (160, 280, 400, 520, 640)

# A pickup is considered "too close" to another one when they share a lane and
# their vertical centers are within this many pixels. Picked larger than the
# tallest pickup so two items never visually overlap when they reach the car.
PICKUP_MIN_GAP = 140


def pick_free_lane(y, *groups, min_gap=PICKUP_MIN_GAP):
    """Return the lane centers that have no other pickup near ``y``.

    ``groups`` are sprite groups of collectable items (fuel, shields, power
    bolts). A lane is blocked when any item in those groups sits in the same
    lane and its vertical center is within ``min_gap`` of ``y``.
    """
    blocked = set()
    for group in groups:
        for item in group:
            if abs(item.rect.centery - y) < min_gap:
                blocked.add(item.rect.centerx)
    return [lane for lane in LANES if lane not in blocked]


def load_image(name):
    """Load an image from assets/ and cache it."""
    from game.assets import load_image as _load_image
    return _load_image(name)