"""Yakıt göstergesi (FuelBar) ve yakıt bidonu (Fuel)."""

import random

import pygame

from settings import BASE_DRAIN_PER_SEC, BOOST_FUEL_EXTRA, LANES
from game.assets import load_image
from game.utils import pick_free_lane

MAX_FUEL = 500.0
FUEL_BAR_HEIGHT = 280

_label_image = None

# Etiket harflerinin rengi: oyunun başında (gösterge doluyken) görünen
# koyu ton; doluluk değişse de hep bu renk kullanılır.
LABEL_COLOR = (35, 35, 35)


def _fuel_label_image(width):
    """Göstergenin içine dikey yazılan 'FUEL' etiketi (gölgesiz, plakasız)."""
    global _label_image
    if _label_image is None or _label_image.get_width() != width:
        font = pygame.font.SysFont("helvetica", 16, bold=True)
        image = pygame.Surface((width, 88), pygame.SRCALPHA)
        y = 6
        for char in "FUEL":
            letter = font.render(char, True, LABEL_COLOR)
            image.blit(
                letter,
                ((width - letter.get_width()) // 2, y),
            )
            y += 21
        _label_image = image
    return _label_image


class FuelBar(pygame.sprite.Sprite):
    """Sol taraftaki dikey yakıt göstergesi.

    v1'den farkı: her karede yeni Surface oluşturmak yerine sabit
    boyutlu yüzey üzerine yeniden çizer.
    """

    WIDTH = 24

    def __init__(self, x=45, bottom=580):
        super().__init__()
        self.max_amount = MAX_FUEL
        self.amount = MAX_FUEL

        self.image = pygame.Surface(
            (self.WIDTH, FUEL_BAR_HEIGHT), pygame.SRCALPHA
        )
        self.rect = self.image.get_rect()
        self.rect.centerx = x
        self.rect.bottom = bottom
        self._draw()

    @property
    def is_empty(self):
        return self.amount <= 0

    def add(self, amount):
        self.amount = min(self.max_amount, self.amount + amount)

    def spend(self, amount):
        """amount kadar yakıt harcar. Yeterli yakıt varsa True döner."""
        if self.amount < amount:
            return False
        self.amount -= amount
        return True

    def _draw(self):
        self.image.fill((0, 0, 0, 0))
        # Gövde
        pygame.draw.rect(
            self.image, (30, 30, 30, 180),
            (0, 0, self.WIDTH, FUEL_BAR_HEIGHT),
        )
        # Doluluk oranı
        ratio = max(0.0, min(1.0, self.amount / self.max_amount))
        fill_h = int(FUEL_BAR_HEIGHT * ratio)
        color = (200, 200, 200) if self.amount > 200 else (250, 0, 0)
        if fill_h > 0:
            pygame.draw.rect(
                self.image, color,
                (2, FUEL_BAR_HEIGHT - fill_h, self.WIDTH - 4, fill_h),
            )
        # Göstergenin içine dikey "FUEL" etiketi (en altta, plakasız/gölgesiz)
        label = _fuel_label_image(self.WIDTH)
        label_y = FUEL_BAR_HEIGHT - label.get_height() - 5
        self.image.blit(
            label, ((self.WIDTH - label.get_width()) // 2, label_y)
        )
        pygame.draw.rect(
            self.image, (255, 255, 255),
            (0, 0, self.WIDTH, FUEL_BAR_HEIGHT), 1,
        )

    def update(self, dt=1 / 60, world_speed=5, boost_fraction=0.0):
        # Hız arttıkça yakıt tüketimi de artar.
        drain = BASE_DRAIN_PER_SEC * (world_speed / 5.0) * dt
        self.amount -= drain * (1.0 + BOOST_FUEL_EXTRA * boost_fraction)
        self._draw()


class Fuel(pygame.sprite.Sprite):
    """Yerden toplanan yakıt bidonu."""

    def __init__(self, x, y):
        super().__init__()
        self.image = load_image("images/fuel.png")
        self.rect = self.image.get_rect()
        self.rect.centerx = x
        self.rect.bottom = y
        self.amount = random.randint(60, 120)

    def _respawn(self, y_min, y_max, *blocker_groups):
        self.rect.centery = random.randint(y_min, y_max)
        # Aynı şeritte ve yakın yükseklikte başka toplanabilir varsa
        # oraya doğma; boş bir şerit seç.
        free = pick_free_lane(self.rect.centery, *blocker_groups)
        self.rect.centerx = random.choice(free) if free else random.choice(LANES)
        self.amount = random.randint(60, 120)

    def gathered(self, *blocker_groups):
        """Toplandıktan sonra yukarıda yeniden doğar."""
        self._respawn(-5000, -3000, *blocker_groups)

    def update(self, speed=5, *args, blockers=(), **kwargs):
        self.rect.centery += speed
        if self.rect.top >= 800:
            self._respawn(-4000, -2000, *blockers)
