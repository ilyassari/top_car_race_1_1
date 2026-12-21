"""Map selection and cached road surfaces shared by previews and gameplay."""
from functools import cache

import pygame

from game import background, desert, night_city, snow_pass
from game.decor import Decor
from game.lane import create_lines
from settings import DIM, GOLD, SCREEN_WIDTH, WHITE


MAPS = (
    ("Classic", background.make_background),
    ("Desert Run", desert.make_background),
    ("Snow Pass", snow_pass.make_background),
    ("Night City", night_city.make_background),
)
CENTER = SCREEN_WIDTH // 2


@cache
def road_surface(index):
    return MAPS[index][1]().convert()


@cache
def _preview(index):
    road = road_surface(index).copy()
    if index == 0:
        # Sample the original moving roadside props without using race randomness.
        for i, kind in enumerate(("tree", "bush", "pine", "rock", "bush", "tree", "pine", "tree")):
            prop = Decor(49 if i % 2 == 0 else 751, 35 + 46 * i, kind)
            road.blit(prop.image, prop.rect)
    create_lines().draw(road)
    return pygame.transform.smoothscale(road.subsurface((0, 0, 800, 360)), (264, 119))


class MapSelect:
    BOXES = tuple(pygame.Rect(CENTER - 286 + 300 * (i % 2), 111 + 171 * (i // 2),
                              272, 127) for i in range(len(MAPS)))
    CONFIRM = pygame.Rect(CENTER - 174, 471, 348, 48)
    BACK = pygame.Rect(CENTER - 94, 531, 188, 36)

    def __init__(self, index, car):
        self.index = index
        self.car = pygame.transform.smoothscale(car, (26, 54))

    def move(self, key):
        step = {pygame.K_LEFT: -1, pygame.K_RIGHT: 1, pygame.K_UP: -2, pygame.K_DOWN: 2}
        self.index = (self.index + step.get(key, 0)) % len(MAPS)

    def pick(self, pos):
        for i, box in enumerate(self.BOXES):
            if box.inflate(0, 32).move(0, 16).collidepoint(pos):
                self.index = i
                return

    def draw(self, renderer):
        screen = renderer.screen
        text = renderer.draw_text
        mouse = pygame.mouse.get_pos()
        screen.blit(renderer.game.overlay, (0, 0))
        text("SELECT MAP", renderer.font_title, WHITE, (CENTER, 59))
        for i, box in enumerate(self.BOXES):
            chosen = i == self.index
            hover = box.inflate(0, 32).move(0, 16).collidepoint(mouse)
            color = GOLD if chosen else DIM if hover else (50, 60, 72)
            pygame.draw.rect(screen, color, box, border_radius=6)
            screen.blit(_preview(i), (box.x + 4, box.y + 4))
            screen.blit(self.car, self.car.get_rect(center=(box.centerx, box.centery + 18)))
            text(MAPS[i][0], renderer.font_medium, GOLD if chosen else WHITE,
                 (box.centerx, box.bottom + 18))
        text("Press ENTER to Select", renderer.font_large,
             WHITE if self.CONFIRM.collidepoint(mouse) else (120, 255, 120),
             self.CONFIRM.center)
        back = "Back to Player (ESC)" if renderer.game.initial_setup else "Back to Menu: ESC"
        text(back, renderer.font_small,
             GOLD if self.BACK.collidepoint(mouse) else WHITE, self.BACK.center)
