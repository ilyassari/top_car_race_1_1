"""Kalkan power-up'ı öğesi (shield.png görselinden ölçeklenir)."""

import random

import pygame

from settings import LANES
from game.assets import load_image

_pickup_image = None


def pickup_image():
    """Yerdeki kalkan öğesinin küçük hâli (bir kez üretilip cache'lenir)."""
    global _pickup_image
    if _pickup_image is None:
        original = load_image("images/shield.png")
        _pickup_image = pygame.transform.smoothscale(original, (56, 56))
    return _pickup_image


class ShieldPickup(pygame.sprite.Sprite):
    """Yakıt gibi toplanan kalkan öğesi.

    Toplandıktan sonra uzak yukarıda yeniden doğar; koruma süresi ve
    çarpışmada kırılma mantığı Game sınıfındadır.
    """

    def __init__(self, x, y):
        super().__init__()
        self.image = pickup_image()
        self.rect = self.image.get_rect()
        self.rect.centerx = x
        self.rect.centery = y

    def _respawn(self):
        # Benzinin yaklaşık iki katı seyrek gelsin diye mesafe iki katı
        # (toplanınca benzin -5000..-3000 doğar, kalkan -10000..-6000).
        self.rect.centerx = random.choice(LANES)
        self.rect.centery = random.randint(-10000, -6000)

    def gathered(self):
        self._respawn()

    def update(self, speed=5, *args, **kwargs):
        self.rect.centery += speed
        if self.rect.top >= 800:
            self.rect.centerx = random.choice(LANES)
            self.rect.centery = random.randint(-8000, -5000)
