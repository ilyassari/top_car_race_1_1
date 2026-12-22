"""Twin boost jets, rendered in the same local coordinates as the car."""

import math
import random
from functools import cache

import pygame


@cache
def _trails(frame):
    # Double resolution for fine streaks. Black contributes nothing on additive blit.
    jets = pygame.Surface((320, 288))
    sparks = pygame.Surface(jets.get_size())
    rng = random.Random(183)
    for side in (-1, 1):
        x = 160 + side * 41
        pulse = math.sin(math.tau * frame / 16 + side)
        # Nested tapered bands, from diffuse red light to the white-hot core.
        for r in range(63, 0, -1):
            hot = 1 + .06 * pulse
            color = (min(255, round(400 * math.exp(-(r / 29) ** 2))),
                     min(255, round(291 * math.exp(-(r / (13 * hot)) ** 2))),
                     round(235 * math.exp(-(r / (5 * hot)) ** 2)))
            neck = round(.55 * r)
            end = round(.7 * r)
            pygame.draw.polygon(jets, color, (
                (x - neck, 30 - neck // 2), (x + neck, 30 - neck // 2),
                (x + side * 6 + r, 92), (x + side * 23 + end, 282),
                (x + side * 23 - end, 282), (x + side * 6 - r, 92),
            ))
        for _ in range(33):
            offset = rng.choice((-1, 1)) * rng.randrange(8, 63)
            t = (rng.random() + frame / 16) % 1
            width = 1 - abs(offset) / 72
            power = round(220 * width * math.sin(math.pi * t))
            y = int(t * 192) + 35
            length = rng.randrange(32, 113)
            start = x + offset + side * (y - 40) // 10
            drift = round((side * .1 + offset / 520) * length)
            pygame.draw.line(sparks, (power, power // 2, power // 8),
                             (start, y), (start + drift, y + length), rng.choice((1, 2)))
    jets.blit(sparks, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    return pygame.transform.smoothscale(jets, (160, 144))


def draw_exhaust(screen, player, play_time, camera_y):
    """Anchor a pair of trails at the rear bumper, including tilt and jumps."""
    base = player.jump_image if player.is_airborne else player.normal_image
    scale = base.get_width() / 80
    angle = round(player.tilt)
    jets = _trails(int(play_time * 32) % 16)
    if angle or scale != 1:
        jets = pygame.transform.rotozoom(jets, angle, scale)
    # The bumper is 20 px below the top of the unscaled 144 px sprite.
    rear = pygame.Vector2(0, base.get_height() / 2 + 52 * scale).rotate(-angle)
    center = (player.rect.centerx + rear.x, player.rect.centery - camera_y + rear.y)
    screen.blit(jets, jets.get_rect(center=center), special_flags=pygame.BLEND_RGB_ADD)
