"""Yol şerit çizgileri (görsel dosyasız, pygame ile çizilir)."""

import pygame

_LINE_IMAGE = None


def _lane_line_image():
    """Şerit çizgisinin görüntüsünü bir kez çizer ve cache'ler."""
    global _LINE_IMAGE
    if _LINE_IMAGE is None:
        image = pygame.Surface((10, 90), pygame.SRCALPHA)
        pygame.draw.rect(
            image, (230, 235, 240, 255), (1, 0, 8, 90), border_radius=4
        )
        _LINE_IMAGE = image
    return _LINE_IMAGE


class LaneLine(pygame.sprite.Sprite):
    def __init__(self, x, y):
        super().__init__()
        self.image = _lane_line_image()
        self.rect = self.image.get_rect()
        self.rect.centerx = x
        self.rect.centery = y
        # Rect tamsayı olduğu için kesirli hızlarda birikimi ayrıca tut:
        # böylece şerit çizgileri kayan zemindeki beneklerle aynı hızda akar.
        self._y = float(y)

    def update(self, speed=5, *args, **kwargs):
        if abs(self._y - self.rect.centery) > 1:
            self._y = float(self.rect.centery)
        self._y += speed
        self.rect.centery = int(round(self._y))
        if self.rect.top >= 800:
            self._y -= 1000
            self.rect.centery = int(round(self._y))


def create_lines():
    """Şerit çizgilerini içeren sprite grubunu oluşturur."""
    lines = pygame.sprite.Group()
    for i in range(5):
        for j in range(4):
            x = 220 + 120 * j
            y = i * 200
            lines.add(LaneLine(x, y))
    return lines
