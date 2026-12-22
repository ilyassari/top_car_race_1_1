"""Sun-baked canyon highway. Paint one looping section when first selected."""
from math import cos, sin, tau
from random import Random

import pygame

from settings import LANES, ROAD_LEFT, ROAD_RIGHT, SCREEN_WIDTH, SCREEN_HEIGHT


def _sandstone(tile, rng, x, y, radius):
    outline = []
    for i in range(9):
        a = i * tau / 9
        r = radius * rng.uniform(.72, 1.15)
        outline.append((r * cos(a), r * sin(a) * .85))
    for dx, dy, size, color in (
        (7, 9, 1.12, "#ac562e"), (1, 3, 1, "#803828"), (0, 0, 1, "#a54125"),
        (-1, -3, .97, "#d26530"), (-2, -4, .87, "#a54823"),
        (-3, -6, .86, "#ffb45c"), (-2, -5, .76, "#e98237"),
        (-4, -7, .52, "#f39544"),
    ):
        points = [(x + dx + px * size, y + dy + py * size) for px, py in outline]
        pygame.draw.polygon(tile, color, points)


def _cactus(tile, x, y):
    # Rounded arms and ribs, with an offset shadow on the sand.
    for dx, dy, color, width in ((7, 9, "#ad5b30", 13), (0, 0, "#1c523a", 13),
                                 (-1, -1, "#40884b", 9), (-3, -2, "#9ac85e", 3)):
        for path in (((0, 19), (0, -22)), ((0, 7), (-14, 3), (-14, -8)),
                     ((0, -3), (14, -7), (14, -17))):
            points = [(x + dx + px, y + dy + py) for px, py in path]
            pygame.draw.lines(tile, color, False, points, width)
            for point in points:
                pygame.draw.circle(tile, color, point, width // 2)
    for dx, dy in ((1, -23), (14, -19), (-13, -9)):
        pygame.draw.circle(tile, "#dd4442", (x + dx, y + dy), 4)
        pygame.draw.circle(tile, "#ffbd4a", (x + dx - 1, y + dy - 1), 2)


def make_background():
    rng = Random(338)
    tile = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
    tile.fill("#eda34e")
    for y in range(SCREEN_HEIGHT):
        drift = round(10 * sin(y * tau / 150) + 4 * sin(y * tau / 60))
        for x, direction in ((0, 1), (799, -1)):
            for width, color in ((46 + drift, "#e18b3d"), (30 + drift, "#da7935"),
                                 (13 - drift // 2, "#ce6d31")):
                pygame.draw.line(tile, color, (x, y), (x + direction * width, y))
    for _ in range(1850):
        x = rng.randrange(100)
        if rng.random() < .5:
            x = 799 - x
        y = rng.randrange(600)
        color = rng.choice(("#ffc578", "#ed953f", "#bf6329", "#ffc169"))
        pygame.draw.ellipse(tile, color, (x, y, rng.randint(2, 8), rng.randint(1, 3)))

    pygame.draw.rect(tile, "#48404a", (ROAD_LEFT, 0, ROAD_RIGHT - ROAD_LEFT, 600))
    for lane in LANES:
        for x in (lane - 28, lane + 8):
            pygame.draw.rect(tile, "#433c46", (x, 0, 20, 600))
            for _ in range(48):
                mark = x + rng.randrange(20)
                y = rng.randrange(555)
                pygame.draw.line(tile, "#403943", (mark, y), (mark, y + rng.randrange(8, 45)))
    for _ in range(6900):
        x, y = rng.randrange(101, 699), rng.randrange(600)
        color = rng.choice(("#594e52", "#53484d", "#393540", "#635450"))
        pygame.draw.rect(tile, color, (x, y, rng.randint(1, 2), 1))
    for x, sign in ((100, 1), (699, -1)):
        for y in range(600):
            length = round(12 + 6 * sin(tau * y / 120)) + rng.randint(-3, 6)
            for i in range(length):
                if rng.random() < .85 - i / 27:
                    tile.set_at((x + sign * i, y), rng.choice(("#736052", "#926845", "#635353")))
        for y in range(0, 600, 25):
            color = "#ffe4af" if y % 50 else "#cb402e"
            pygame.draw.rect(tile, color, (x - 10 if sign == 1 else x + 1, y, 10, 25))
        pygame.draw.line(tile, "#ffc765", (x + sign * 8, 0), (x + sign * 8, 599), 5)

    for x, y in ((44, 49), (32, 221), (53, 407), (750, 155), (763, 335), (734, 507)):
        _sandstone(tile, rng, x, y, 25)
        _sandstone(tile, rng, x + 15, y + 22, 12)
        _sandstone(tile, rng, x - 14, y + 26, 7)
    for x, y in ((54, 152), (35, 327), (46, 539), (742, 58), (757, 247), (749, 445)):
        _cactus(tile, x, y)
    return tile
