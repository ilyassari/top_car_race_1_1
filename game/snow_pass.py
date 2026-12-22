"""A repeating section of the alpine road, painted once at map load."""
from math import cos, sin, tau
from random import Random

import pygame


def _pine(surface, rng, x, y, radius):
    """Overlapping whorls of boughs, with the sun coming from the upper left."""
    for level, scale in enumerate((1, .70, .44, .23)):
        r = scale * radius
        x, y = x - radius * .025, y - radius * .075
        count = 12 - level * 2
        phase = rng.random()
        branches = []
        for i in range(count):
            angle = phase + tau * (i + rng.uniform(-.18, .18)) / count
            length = r * rng.uniform(.80, 1.12)
            dx, dy = cos(angle) * length, sin(angle) * length
            branches.append((dx, dy, .34 + .04 * level))
        for layer in range(3):
            for dx, dy, spread in branches:
                light = dx + dy < 0
                palette = (("#103a46", "#327573", "#f7ffff") if light else
                           ("#153349", "#18515b", "#afcddd"))
                w = spread * (1, .89, .78)[layer]
                k = (1, .95, rng.uniform(.66, .90))[layer]
                points = [(0, 0), (.68, w), (.61, .52*w), (.88, .61*w),
                          (.78, .27*w), (1, 0), (.8, -.3*w), (.9, -.68*w),
                          (.59, -.53*w), (.69, -w)]
                pygame.draw.polygon(surface, palette[layer], [
                    (x + (a*dx - b*dy)*k, y + (a*dy + b*dx)*k - layer)
                    for a, b in points
                ])
    pygame.draw.circle(surface, "#ffffff", (int(x), int(y)), radius * .09)


def _bank(rng):
    # Work at 2x for smooth silhouettes. Wrap the overscan onto the opposite edge.
    bank = pygame.Surface((200, 1500), pygame.SRCALPHA)
    for i in range(90):
        x, y = rng.randrange(200), rng.randrange(150, 1350)
        pygame.draw.ellipse(bank, rng.choice(("#c7deef", "#ebf8ff")),
                            (x - 36, y, rng.randrange(34, 96), rng.randrange(12, 38)))
    drifts = [(y, rng.randint(22, 38)) for y in range(150, 1350, 20)]
    for x, color in ((174, "#9abbd4"), (166, "#fbffff"), (150, "#deeffb")):
        for y, r in drifts:
            pygame.draw.circle(bank, color, (x, y), r)

    for _ in range(11):
        x, y = rng.randint(8, 131), rng.randrange(150, 1350)
        for r in (rng.randint(11, 25), rng.randint(6, 12)):
            pygame.draw.ellipse(bank, "#a4c1de", (x-r, y-r//3, 3*r, 2*r))
            pygame.draw.polygon(bank, "#49617c", [(x-r, y), (x, y-r), (x+r, y),
                                (x+r//2, y+r), (x-r//2, y+r)])
            pygame.draw.polygon(bank, "#f5fcff", [(x-r, y), (x-r//2, y-r), (x+r//2, y-r),
                                (x+r, y), (x, y+r//3)])
            x, y = x-r, y+r

    trees = []
    for i in range(5):
        y = 150 + 240*i + rng.randint(-71, 71)
        trees.extend([(rng.randrange(10, 55), y, rng.randrange(56, 76)),
                      (rng.randrange(86, 116), y + rng.randrange(50, 84), rng.randrange(34, 52))])
    for x, y, r in trees:
        pygame.draw.ellipse(bank, "#91b1cf", (x-r+15, y-r+30, 2*r, 2*r))
    crowns = pygame.Surface(bank.get_size(), pygame.SRCALPHA)
    for x, y, r in sorted(trees, key=lambda p: p[1]):
        _pine(crowns, rng, x, y, r)

    for y in range(245, 1345, 200):
        pygame.draw.ellipse(bank, "#89a9c7", (167, y-2, 31, 16))
        pygame.draw.rect(bank, "#334966", (166, y-42, 16, 48), border_radius=5)
        for i, color in enumerate(("#ee3344", "#fffefe", "#dd2135", "#e7f2fe")):
            pygame.draw.rect(bank, color, (169, y-40 + 10*i, 10, 10))
        pygame.draw.rect(bank, "#ff8c76", (169, y-40, 3, 9))

    snow = pygame.Surface((200, 1200))
    snow.fill("#deeffb")
    for layer in (bank, crowns):
        for offset in (-150, -1350, 1050):
            snow.blit(layer, (0, offset))
    return pygame.transform.smoothscale(snow, (100, 600))


def make_background():
    """Build the opaque 800 x 600 tile. Lane dividers move independently."""
    rng = Random(8127)
    tile = pygame.Surface((800, 600))
    tile.blit(_bank(rng), (0, 0))
    tile.blit(pygame.transform.flip(_bank(rng), True, False), (700, 0))

    # A thin film of powder between the tire tracks.
    for x in range(100, 700):
        distance = abs(abs((x-100) % 120 - 60) - 30)
        frost = int(11 * min(1, distance / 17) + max(0, 20-min(x-100, 699-x))*2)
        shade = 43 + frost + rng.randrange(-2, 3)
        pygame.draw.line(tile, (shade, shade+22, shade+42), (x, 0), (x, 599))
    for _ in range(6500):
        x, y = rng.randrange(100, 700), rng.randrange(600)
        value = rng.randrange(-13, 19)
        color = tuple(c + value for c in tile.get_at((x, y))[:3])
        pygame.draw.rect(tile, color, (x, y, 1, rng.choice((1, 1, 1, 2, 3))))
    for edge, direction in ((100, 1), (699, -1)):
        for _ in range(470):
            x = edge + direction * int(rng.random()**3 * 24)
            y = rng.randrange(600)
            pygame.draw.circle(tile, rng.choice(("#8aa7bb", "#b2c7d7", "#dceffa")),
                               (x, y), 1 if abs(x-edge) > 4 else 2)
        pygame.draw.rect(tile, "#ecf9ff", (edge+direction*8-2, 0, 5, 600))
    return tile
