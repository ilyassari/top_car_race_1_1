"""Yakıt göstergesinin üstündeki küçük kanat zıplama göstergesi.

Kanat bekleme sırasında kapalı ve gri başlar; dolum ilerledikçe
açılır ve altınlaşır. Hazır olduğu anda tamamen açık altındır.
Kalkan aktifken gösterge zorla kapalı/soluk tutulur (Game yönetir).
"""

import math

import pygame

WIDTH_PX = 26
HEIGHT_PX = 20

# Kapalı -> açık tüy uçları (üç tüy), kök noktası sol altta.
# Açık hâlin görünür yatay boyutu yaklaşık 24px'tir (FuelBar.WIDTH ile aynı).
_BASE = (3.0, 15.0)
_FEATHERS = (
    ((14.0, 10.0), (21.0, 3.0), 2.2),
    ((16.0, 12.0), (23.0, 7.0), 2.5),
    ((15.0, 14.0), (19.0, 13.0), 2.2),
)

_cache = {}


def _lerp(a, b, t):
    return a + (b - a) * t


def _color(progress):
    """Gri (kapalı) -> altın (açık) renk geçişi, alpha ile birlikte."""
    grey = (150, 150, 150)
    gold = (255, 215, 0)
    r = int(_lerp(grey[0], gold[0], progress))
    g = int(_lerp(grey[1], gold[1], progress))
    b = int(_lerp(grey[2], gold[2], progress))
    alpha = int(150 + 105 * progress)
    return (r, g, b, alpha)


def make_wing_image(progress, flap=0.0):
    """Dolum oranına göre kanat görüntüsü üretir (cache'li).

    progress: 0 (kapalı) .. 1 (tamamen açık/hazır)
    flap:     hazır geçişindeki tek seferlik çırpış etkisi (0..1)
    """
    progress = max(0.0, min(1.0, progress))
    key = (round(progress * 20), round(max(0.0, min(1.0, flap)) * 10))
    if key in _cache:
        return _cache[key]

    image = pygame.Surface((WIDTH_PX, HEIGHT_PX), pygame.SRCALPHA)
    color = _color(progress)
    flap_offset = math.sin(math.pi * max(0.0, min(1.0, flap))) * 2.0

    for closed_tip, open_tip, width in _FEATHERS:
        tip_x = _lerp(closed_tip[0], open_tip[0], progress)
        tip_y = _lerp(closed_tip[1], open_tip[1], progress) - flap_offset
        mid_x = (_BASE[0] + tip_x) / 2
        mid_y = (_BASE[1] + tip_y) / 2
        dx = tip_x - _BASE[0]
        dy = tip_y - _BASE[1]
        length = math.hypot(dx, dy) or 1.0
        perp_x = -dy / length * width
        perp_y = dx / length * width
        points = [
            _BASE,
            (mid_x + perp_x, mid_y + perp_y),
            (tip_x, tip_y),
            (mid_x - perp_x, mid_y - perp_y),
        ]
        pygame.draw.polygon(image, color, points)

    pygame.draw.circle(image, color, (int(_BASE[0]), int(_BASE[1])), 2)
    _cache[key] = image
    return image
