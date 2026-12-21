"""Night City. A single opaque tile, repeated vertically under the lane markers."""

import math
import random

import pygame


def _tint(rgb, strength):
    return tuple(round(c * strength) for c in rgb)


def _glow(surface, color, x, y, width, height):
    """Stamp light onto the tile, wrapping the falloff at its ends."""
    light = pygame.Surface((128, 128))
    for r in range(64, 0, -1):
        pygame.draw.circle(light, _tint(color, (1 - r / 64) ** 2), (64, 64), r)
    light = pygame.transform.smoothscale(light, (width, height))
    for cy in (y - 600, y, y + 600):
        surface.blit(light, (x - width // 2, cy - height // 2), special_flags=pygame.BLEND_RGB_ADD)


def _tower(s, rng, y, w, h, light, fan):
    """Layer lit facade, parapet, roof fixtures and a neon strip."""
    shadow = (5, 9, 25)
    steel = (54, 72, 110)
    pygame.draw.rect(s, shadow, (-4, y, w + 12, h + 13), border_radius=6)
    for i in range(y + 6, y + h - 4, 6):
        for x in (w - 2, w + 3, w + 8):
            c = _tint(light, rng.choice((.13, .18, .24, .45, .65)))
            s.fill(c, (x, i, 3, 4))
    for i in range(0, w - 3, 7):
        s.fill(_tint(light, rng.uniform(.12, .55)), (i, y + h + 3, 4, 3))
    roof = pygame.Rect(-14, y, w + 14, h)
    pygame.draw.rect(s, steel, roof, border_radius=5)
    pygame.draw.rect(s, (22, 32, 60), roof.inflate(-4, -4), border_radius=4)
    pygame.draw.rect(s, shadow, roof.inflate(-10, -10), 1, border_radius=3)
    for d in (10, 14):
        pygame.draw.lines(s, steel, False, [(0, y + d), (w - d, y + d), (w - d, y + h - 8)])
    for j in range(y + 23, y + h - 24, 35):
        cx, cy = w - 32, j + 10
        s.fill(shadow, (cx - 14, cy - 13, 30, 30))
        s.fill(steel, (cx - 14, cy - 13, 28, 27))
        s.fill((18, 24, 48), (cx - 13, cy - 12, 26, 25))
        if j > y + 23 and j + 62 >= y + h:
            # Grid of skylights on the lower mechanical deck.
            for x in range(cx - 11, cx + 10, 6):
                for v in range(cy - 10, cy + 10, 6):
                    c = _tint(light, rng.choice((.1, .2, .28, .5)))
                    s.fill(c, (x, v, 4, 4))
        elif fan:
            pygame.draw.circle(s, shadow, (cx, cy), 11)
            for angle in range(0, 360, 45):
                a = math.radians(angle)
                end = cx + round(9 * math.cos(a)), cy + round(9 * math.sin(a))
                pygame.draw.line(s, steel, (cx, cy), end, 2)
            pygame.draw.circle(s, (24, 38, 67), (cx, cy), 4)
        else:
            for k in range(-9, 11, 4):
                s.fill(steel, (cx - 10, cy + k, 21, 2))
    if h > 90:
        beacon = (w - 12, y + h - 13)
        pygame.draw.circle(s, shadow, beacon, 6)
        pygame.draw.circle(s, (205, 45, 50), beacon, 3)
        _glow(s, (165, 24, 14), *beacon, 35, 35)
        s.fill((255, 195, 115), (*beacon, 2, 2))
    length = h // 2
    s.fill(light, (w - 3, y + 6, 2, length))
    s.fill(light, (w - 22, y + 2, 20, 2))
    _glow(s, _tint(light, .48), w, y + 13, 58, 95)


def _verge(rng, right):
    s = pygame.Surface((100, 600))
    s.fill((6, 10, 26))
    cyan, pink = (12, 212, 255), (255, 45, 154)
    neon = pink if right else cyan
    for i in range(580):
        color = rng.choice(((24, 41, 79), (40, 74, 120), (144, 98, 79)))
        s.fill(color, (rng.randrange(78), rng.randrange(600), 2, rng.randrange(1, 5)))
    roofs = (95, 155, 108, 72, 170) if right else (158, 95, 140, 123, 84)
    y = 4
    for i, size in enumerate(roofs):
        hue = (cyan, (255, 163, 72), pink, (136, 99, 255), cyan)[i]
        _tower(s, rng, y, rng.randrange(44, 63), size - 22, hue, i % 2 == 0)
        y += size
    # A recessed service channel and metal bridge deck along the building faces.
    for x, color in ((77, (37, 45, 82)), (79, (9, 13, 33)), (87, (42, 48, 77))):
        s.fill(color, (x, 0, 100 - x, 600))
    for y in range(0, 600, 25):
        s.fill((14, 19, 40), (79, y, 21, 2))
        s.fill((78, 84, 119), (89, y + 4, 2, 2))
    for y in range(0, 600, 150):
        for i in (0, 11, 22):
            pygame.draw.line(s, neon, (80, y + 92 + i), (86, y + 86 + i), 3)
        s.fill(_tint(neon, .65), (94, y + 4, 4, 141))
        lamp = y + (107 if right else 36)
        s.fill(neon, (95, lamp - 25, 2, 55))
        s.fill((255, 235, 248), (95, lamp - 18, 2, 37))
        _glow(s, _tint(neon, .6), 95, lamp, 68, 140)
    return pygame.transform.flip(s, right, False)


def make_background():
    """Build the 800×600 road once. Only the lane paint moves independently."""
    rng = random.Random(315)
    road = pygame.Surface((800, 600))
    # Wet asphalt with soft, darker tyre tracks in each of the five lanes.
    for x in range(100, 700):
        d = abs((x - 100) % 120 - 60)
        track = 1 - .32 * math.exp(-((d - 26) / 9) ** 2)
        road.fill(_tint((19, 26, 48), track + rng.uniform(-.04, .04)), (x, 0, 1, 600))
    for _ in range(14600):
        x, y = rng.randrange(100, 700), rng.randrange(600)
        c = _tint(road.get_at((x, y))[:3], rng.uniform(.64, 1.56))
        road.fill(c, (x, y, rng.choice((1, 1, 2, 4)), 1))
    for x, y, c in ((320, 66, (4, 14, 24)), (460, 412, (17, 7, 27))):
        _glow(road, c, x, y, 510, 410)

    for right in (False, True):
        edge, sign = (699, -1) if right else (100, 1)
        neon = (239, 42, 157) if right else (0, 203, 255)
        for d in range(123):
            strength = .32 * math.exp(-d / 29)
            road.fill(_tint(neon, strength), (edge + sign * d, 0, 1, 600),
                      special_flags=pygame.BLEND_RGB_ADD)
        # Pools of reflected light, broken into short glints on the wet road.
        for y in range(107 if right else 36, 600, 150):
            _glow(road, _tint(neon, .45), edge, y, 360, 126)
            for _ in range(260):
                d = 8 + int(rng.random() ** 2 * 133)
                py = int(rng.gauss(y, 8 + d / 8)) % 600
                length = rng.randrange(2, 18)
                px = edge + sign * d - (length if right else 0)
                c = _tint(neon, rng.uniform(.03, .4) * (1 - d / 150))
                road.fill(c, (px, py, length, 1), special_flags=pygame.BLEND_RGB_ADD)
        road.fill(_tint(neon, .92), (edge + sign * 8 - 1, 0, 3, 600))
        road.blit(_verge(rng, right), (700 if right else 0, 0))
    return road
