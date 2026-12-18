"""Yol kenarı dekorları: ağaç, çam, çalı, kaya ve kilometre tabelaları.

Dekorlar şerit çizgileriyle aynı hızda hareket eder; böylece yol
kenarında gerçekten ilerliyormuş hissi verir. Ekranın altına
çıkınca üstte, en üstteki dekorun belirli bir aralık üstünde
yeniden doğarlar. Tabelalar yeniden doğmaz; mesafe eşikleri
geçildikçe oyundan (Game) yenileri üretilir.
"""

import random

import pygame

ROAD_LEFT = 100
ROAD_RIGHT = 700

LEFT_SIDE = (28, 78)     # sol çim alanında merkez aralığı
RIGHT_SIDE = (722, 772)  # sağ çim alanında merkez aralığı

_images = None


def _make_images():
    images = {}

    # --- Geniş yapraklı ağaç (tepeden görünüm) ---
    img = pygame.Surface((56, 56), pygame.SRCALPHA)
    pygame.draw.rect(img, (110, 75, 40), (25, 25, 6, 8))  # gövde
    for cx, cy, r, color in (
        (28, 22, 19, (26, 102, 48)),
        (17, 32, 14, (34, 122, 56)),
        (39, 32, 14, (22, 90, 42)),
        (28, 38, 15, (40, 138, 64)),
    ):
        pygame.draw.circle(img, color, (cx, cy), r)
        pygame.draw.circle(img, (16, 70, 34), (cx, cy), r, 2)
    images["tree"] = img

    # --- Çam ağacı (iç içe halkalar) ---
    img = pygame.Surface((52, 56), pygame.SRCALPHA)
    pygame.draw.rect(img, (100, 68, 36), (24, 28, 5, 7))
    for r, color in (
        (24, (18, 76, 40)),
        (18, (24, 96, 50)),
        (12, (32, 116, 60)),
        (6, (44, 140, 72)),
    ):
        pygame.draw.circle(img, color, (26, 28), r)
    images["pine"] = img

    # --- Çalı ---
    img = pygame.Surface((46, 32), pygame.SRCALPHA)
    for cx, cy, r, color in (
        (14, 20, 10, (36, 126, 58)),
        (26, 14, 12, (44, 142, 66)),
        (36, 21, 10, (30, 108, 50)),
    ):
        pygame.draw.circle(img, color, (cx, cy), r)
        pygame.draw.circle(img, (20, 88, 40), (cx, cy), r, 2)
    images["bush"] = img

    # --- Kaya ---
    img = pygame.Surface((46, 34), pygame.SRCALPHA)
    pygame.draw.polygon(
        img, (130, 135, 140),
        [(6, 26), (12, 10), (26, 5), (40, 13), (42, 27)],
    )
    pygame.draw.polygon(
        img, (165, 170, 175),
        [(14, 12), (26, 7), (36, 14), (28, 18), (16, 18)],
    )
    pygame.draw.line(img, (95, 100, 105), (16, 26), (26, 18), 2)
    images["rock"] = img

    return images


def _images_dict():
    global _images
    if _images is None:
        _images = _make_images()
    return _images


def _random_side_x(image):
    half = image.get_width() // 2
    if random.random() < 0.5:
        lo = max(LEFT_SIDE[0], half)
        return random.randint(lo, LEFT_SIDE[1])
    return random.randint(RIGHT_SIDE[0], 800 - half)


class Decor(pygame.sprite.Sprite):
    KINDS = ("tree", "pine", "bush", "rock")

    def __init__(self, x, y, kind=None):
        super().__init__()
        self.kind = kind or random.choice(self.KINDS)
        self.image = _images_dict()[self.kind]
        self.rect = self.image.get_rect()
        self.rect.centerx = x
        self.rect.centery = y

    def _respawn(self, group):
        others = [d for d in group if d is not self] if group else []
        if others:
            new_y = min(d.rect.centery for d in others) - random.randint(150, 250)
        else:
            new_y = -100
        self.kind = random.choice(self.KINDS)
        self.image = _images_dict()[self.kind]
        x = _random_side_x(self.image)
        self.rect = self.image.get_rect(center=(x, new_y))

    def update(self, speed=5, group=None, *args, **kwargs):
        self.rect.centery += speed
        if self.rect.top > 650:
            self._respawn(group)


_sign_images = {}


def make_sign_image(text):
    """Kilometre tabelasının görüntüsünü üretir (yazıya göre cache'li)."""
    if text not in _sign_images:
        image = pygame.Surface((76, 64), pygame.SRCALPHA)
        # Direk
        pygame.draw.rect(image, (100, 70, 40), (36, 40, 4, 22))
        # Tabla
        pygame.draw.rect(
            image, (30, 90, 160), (3, 3, 70, 38), border_radius=5
        )
        pygame.draw.rect(
            image, (255, 255, 255), (3, 3, 70, 38), 3, border_radius=5
        )
        font = pygame.font.SysFont("helvetica", 16, bold=True)
        label = font.render(text, True, (255, 255, 255))
        image.blit(
            label,
            ((76 - label.get_width()) // 2, 14),
        )
        _sign_images[text] = image
    return _sign_images[text]


class RoadSign(pygame.sprite.Sprite):
    """Yol kenarında akan kilometre tabelası (örn. '500 m')."""

    def __init__(self, text, x, y):
        super().__init__()
        self.text = text
        self.image = make_sign_image(text)
        self.rect = self.image.get_rect()
        self.rect.centerx = x
        self.rect.centery = y

    def update(self, speed=5, *args, **kwargs):
        self.rect.centery += speed
