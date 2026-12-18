"""Arka planı pygame çizimleriyle üretir (resim dosyası kullanmaz).

Çim zemin, asfalt yol, lastik izleri ve kenar çizgileri kodla çizilir.
Hareket eden şerit çizgileri lane.py'de ayrıca çizilir.
"""

import random

import pygame

from settings import LANES, ROAD_LEFT, ROAD_RIGHT

GRASS = (24, 92, 44)
GRASS_DARK = (18, 74, 36)
GRASS_LIGHT = (34, 112, 54)
ASPHALT = (22, 38, 58)
ASPHALT_DARK = (18, 32, 50)
ASPHALT_LIGHT = (30, 48, 70)
EDGE_LINE = (215, 220, 225)


def _draw_wrapped_rect(surface, color, x, y, w, h):
    """Benekleri yukarı/aşağı sararak çizer (zemin sonsuz aksın)."""
    height = surface.get_height()
    for yy in (y - height, y, y + height):
        pygame.draw.rect(surface, color, (x, yy, w, h))


def make_background(width=800, height=600):
    """800x600 arka plan fayansını oluşturup döndürür.

    Benekler üst-alt sarılarak çizildiği için fayans dikeyde sorunsuz
    tekrarlanır; oyun mesafeye bağlı ofsetle iki kopya çizerek zemini
    şeritlerle aynı hızda kaydırır.
    """
    rng = random.Random(42)  # her açılışta aynı görünüm
    surface = pygame.Surface((width, height))

    # Çim zemin + benekler
    surface.fill(GRASS)
    for _ in range(900):
        x = rng.randrange(width)
        if ROAD_LEFT <= x < ROAD_RIGHT:
            continue  # yolun üstüne çim çizme
        y = rng.randrange(height)
        color = GRASS_DARK if rng.random() < 0.5 else GRASS_LIGHT
        size = rng.randint(2, 5)
        _draw_wrapped_rect(surface, color, x, y, size, size)

    # Asfalt yol
    pygame.draw.rect(
        surface, ASPHALT, (ROAD_LEFT, 0, ROAD_RIGHT - ROAD_LEFT, height)
    )

    # Lastik izleri (her şeridin ortasında koyu şerit)
    for lane_x in LANES:
        pygame.draw.rect(
            surface, ASPHALT_DARK, (lane_x - 24, 0, 48, height)
        )

    # Asfalt benekleri
    for _ in range(600):
        x = rng.randint(ROAD_LEFT, ROAD_RIGHT - 1)
        y = rng.randrange(height)
        color = ASPHALT_DARK if rng.random() < 0.5 else ASPHALT_LIGHT
        size = rng.randint(2, 4)
        _draw_wrapped_rect(surface, color, x, y, size, size)

    # Yol kenar çizgileri (kesintisiz)
    pygame.draw.rect(surface, EDGE_LINE, (ROAD_LEFT + 5, 0, 6, height))
    pygame.draw.rect(surface, EDGE_LINE, (ROAD_RIGHT - 11, 0, 6, height))

    return surface
