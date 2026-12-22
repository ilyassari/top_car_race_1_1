"""Collectible lightning bolts and the right-hand POWER gauge."""
from functools import cache
import random

import pygame

from settings import (
    GOLD, LANES, MAX_POWER, POWER_BOOST_DRAIN, POWER_IDLE_DRAIN,
    POWER_PER_BOLT, SCREEN_HEIGHT, SCREEN_WIDTH, WHITE,
)

BOOST_KEY = pygame.K_UP


@cache
def lightning_image():
    """Draw the bolt once, with a bright face, amber rim and a dark outline."""
    image = pygame.Surface((144, 192), pygame.SRCALPHA)
    for r in range(70, 10, -2):
        pygame.draw.circle(image, (255, 200, 0, 80 - r), (72, 96), r)
    outline = [(61, 9), (125, 9), (87, 73), (137, 73),
               (36, 184), (57, 110), (8, 110)]
    pygame.draw.polygon(image, (42, 28, 8), outline)
    pygame.draw.polygon(image, (255, 144, 0),
                        [(65, 15), (114, 15), (76, 79), (124, 79),
                         (49, 161), (65, 104), (18, 104)])
    pygame.draw.polygon(image, (255, 227, 24),
                        [(66, 15), (106, 15), (69, 84), (115, 84),
                         (53, 150), (72, 97), (23, 97)])
    pygame.draw.polygon(image, (255, 253, 178),
                        [(66, 15), (106, 15), (72, 25), (23, 97)])
    return pygame.transform.smoothscale(image, (48, 64))


class PowerPickup(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.image = lightning_image()
        self.mask = pygame.mask.from_surface(self.image)
        self.rect = self.image.get_rect(center=(x, y))
        self._y = float(y)

    def update(self, speed):
        self._y += speed
        self.rect.centery = round(self._y)
        if self.rect.top > SCREEN_HEIGHT:
            self.kill()

    @classmethod
    def spawn(cls, player, rivals, fuels, shields, road_speed):
        """Prefer a free lane both at spawn and when the bolt reaches the car."""
        y = -lightning_image().get_height() // 2
        blocked = {item.rect.centerx for group in (fuels, shields) for item in group
                   if abs(item.rect.centery - y) < 120}
        # Rivals travel 2 px/frame slower than road pickups.
        travel = (player.rect.centery - y) * max(1.0, road_speed - 2) / road_speed
        for rival in rivals:
            reach = (player.normal_image.get_height() + rival.rect.height) / 2
            if (abs(rival.rect.centery + travel - player.rect.centery) < reach + 24
                    or abs(rival.rect.centery - y) < rival.rect.height / 2 + 32):
                blocked.add(rival.rect.centerx)
        lanes = [x for x in LANES if x not in blocked]
        return cls(random.choice(lanes), y) if lanes else None


@cache
def _label(width, color):
    font = pygame.font.SysFont("helvetica", 16, bold=True)
    label = pygame.Surface((width, 5 * 21), pygame.SRCALPHA)
    for i, char in enumerate("POWER"):
        letter = font.render(char, True, color)
        label.blit(letter, letter.get_rect(center=(width // 2, 10 + i * 21)))
    return label


class PowerBar:
    """Start empty and mirror the fuel bar across the road."""
    def __init__(self, fuel_rect):
        self.rect = fuel_rect.copy()
        self.rect.centerx = SCREEN_WIDTH - fuel_rect.centerx
        self.max_amount = MAX_POWER
        self.amount = 0.0
        self.boosting = False
        self.flash = 0.0
        self.icon = pygame.transform.smoothscale(lightning_image(), (21, 28))

    def collect(self):
        self.amount = min(self.max_amount, self.amount + POWER_PER_BOLT)
        self.flash = 0.35

    def update(self, dt, requested):
        """Return the powered fraction of this frame, including a partial last frame."""
        if dt <= 0:
            return 0.0
        self.flash = max(0.0, self.flash - dt)
        cost = (POWER_BOOST_DRAIN if requested else POWER_IDLE_DRAIN) * dt
        fraction = min(1.0, self.amount / cost) if requested else 0.0
        self.amount = self.amount - cost if self.amount > cost + 1e-9 else 0.0
        self.boosting = requested and self.amount > 0
        return fraction

    def draw(self, screen):
        r = self.rect
        dark = (30, 30, 30)
        pygame.draw.rect(screen, dark, r)
        fill = r.inflate(-4, -4)
        fill.height = round(fill.height * self.amount / self.max_amount)
        fill.bottom = r.bottom - 2
        pygame.draw.rect(screen, (255, 244, 125) if self.flash else GOLD, fill)
        # Invert the part of the text that sits on top of the yellow fill.
        label = _label(r.width, WHITE)
        pos = label.get_rect(midbottom=(r.centerx, r.bottom - 6))
        screen.blit(label, pos)
        covered = pos.clip(fill)
        if covered.height:
            screen.blit(_label(r.width, dark), covered, covered.move(-pos.x, -pos.y))
        pygame.draw.rect(screen, GOLD if self.boosting else WHITE, r, 1)
        screen.blit(self.icon, self.icon.get_rect(midbottom=(r.centerx, r.top - 4)))
