"""Asset loading helper: images, sounds, fonts cached and loaded once."""
import sys
from pathlib import Path

import pygame

from settings import ASSETS_DIR

ASSET_ROOT = Path(__file__).resolve().parent.parent / "assets"
_image_cache = {}
_sound_cache = {}
_font_cache = {}


def load_image(name):
    """Load an image from assets/ and cache it."""
    if name not in _image_cache:
        surface = pygame.image.load(str(ASSETS_DIR / name))
        try:
            surface = surface.convert_alpha()
        except pygame.error:
            pass
        _image_cache[name] = surface
    return _image_cache[name]


def set_windows_app_id():
    """Group this game separately from Python before SDL creates its window."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        set_id = ctypes.WinDLL("shell32").SetCurrentProcessExplicitAppUserModelID
        set_id.argtypes = [ctypes.c_wchar_p]
        set_id.restype = ctypes.HRESULT
        set_id("TopCarRace.Game")
    except (ImportError, AttributeError, OSError):
        # SDL can still set the window icon without Windows taskbar grouping.
        pass


def window_icon():
    """Fit the classic red car diagonally into the square title-bar icon."""
    car = pygame.transform.rotate(load_image("images/red_car.png"), -45)
    body = car.subsurface(car.get_bounding_rect())
    return pygame.transform.smoothscale(body, (32, 32))


def load_sound(name):
    """Load a sound from assets/ and cache it. Returns None if missing."""
    try:
        if name not in _sound_cache:
            _sound_cache[name] = pygame.mixer.Sound(str(ASSETS_DIR / name))
        return _sound_cache[name]
    except (pygame.error, FileNotFoundError):
        return None


def get_font(name, size):
    """Get a pygame Font, cached by (name, size)."""
    key = (name, size)
    if key not in _font_cache:
        try:
            _font_cache[key] = pygame.font.SysFont(name, size)
        except pygame.error:
            _font_cache[key] = pygame.font.SysFont("helvetica", size)
    return _font_cache[key]


def clear_caches():
    """Clear all asset caches (useful for testing/reloading)."""
    _image_cache.clear()
    _sound_cache.clear()
    _font_cache.clear()