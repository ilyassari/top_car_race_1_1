"""Temporary car and paint selection, using the game's menu styles."""
import pygame

from game.paint import MODEL_NAMES, PAINTS, player_image
from settings import DIM, GOLD, SCREEN_WIDTH, WHITE

CENTER = SCREEN_WIDTH // 2


class Garage:
    """Preview a selection without changing the car until it is confirmed."""

    CARS = tuple(pygame.Rect(x - 56, 125, 112, 227)
                 for x in (CENTER - 120, CENTER + 120))
    SWATCHES = tuple(pygame.Rect(CENTER + (i - len(PAINTS) // 2) * 50, 384, 50, 48)
                     for i in range(len(PAINTS)))
    ARROWS = {
        pygame.K_LEFT: pygame.Rect(CENTER - 266, 200, 48, 48),
        pygame.K_RIGHT: pygame.Rect(CENTER + 218, 200, 48, 48),
        pygame.K_UP: pygame.Rect(CENTER - 266, 388, 48, 48),
        pygame.K_DOWN: pygame.Rect(CENTER + 218, 388, 48, 48),
    }
    CONFIRM = pygame.Rect(CENTER - 183, 495, 172, 50)
    BACK = pygame.Rect(CENTER + 11, 495, 172, 50)

    def __init__(self, model_index, paint_index):
        self.model = model_index
        self.paint = paint_index

    def move(self, key):
        if key in (pygame.K_LEFT, pygame.K_RIGHT):
            step = 1 if key == pygame.K_RIGHT else -1
            self.model = (self.model + step) % len(MODEL_NAMES)
        elif key in (pygame.K_UP, pygame.K_DOWN):
            step = 1 if key == pygame.K_DOWN else -1
            self.paint = (self.paint + step) % len(PAINTS)

    def pick(self, pos):
        for key, rect in self.ARROWS.items():
            if rect.collidepoint(pos):
                self.move(key)
                return
        for i, rect in enumerate(self.CARS):
            if rect.collidepoint(pos):
                self.model = i
                return
        for i, rect in enumerate(self.SWATCHES):
            if rect.collidepoint(pos):
                self.paint = i
                return

    def draw(self, renderer):
        screen = renderer.screen
        text = renderer.draw_text
        mouse = pygame.mouse.get_pos()
        screen.blit(renderer.game.overlay, (0, 0))
        text("SELECT CAR", renderer.font_title, WHITE, (CENTER, 69))
        for key, rect in self.ARROWS.items():
            renderer.draw_arrow(rect, key)
        for i, box in enumerate(self.CARS):
            selected = i == self.model
            car = player_image(self.paint, False, i)
            frame = pygame.Rect(box.x, box.y, box.w, 190)
            if selected or box.collidepoint(mouse):
                pygame.draw.rect(screen, GOLD if selected else DIM, frame, 3, 10)
            screen.blit(car, car.get_rect(center=frame.center))
            text(MODEL_NAMES[i], renderer.font_medium, GOLD if selected else WHITE,
                 (box.centerx, box.bottom - 16))

        for i, (rect, (_, rgb)) in enumerate(zip(self.SWATCHES, PAINTS)):
            if self.paint == i or rect.collidepoint(mouse):
                border = GOLD if self.paint == i else DIM
                pygame.draw.aacircle(screen, border, rect.center, 21, 3)
            pygame.draw.aacircle(screen, rgb, rect.center, 15)
        renderer.draw_action_buttons((self.CONFIRM, "Select", "ENTER"),
                                     (self.BACK, "Back", "ESC"))
