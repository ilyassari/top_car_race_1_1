"""Rendering for Top Car Race 1.1."""
import math
import pygame

from game.wing_indicator import make_wing_image
from settings import (
    SCREEN_WIDTH, SCREEN_HEIGHT, WHITE, RED, GOLD, DIM, LABEL_COLOR,
    FONT_TITLE_SIZE, FONT_LARGE_SIZE, FONT_MEDIUM_SIZE, FONT_SMALL_SIZE, FONT_TINY_SIZE,
    WING_GAP_ABOVE_FUEL_BAR,
)
from game.virtual_keyboard import KEY_OK, KEY_DELETE, KEY_SPACE


class Renderer:
    """Handles all drawing, separated from game logic."""

    def __init__(self, game):
        self.game = game
        from main import HIGHSCORE_LABELS
        self.screen = game.screen
        # Fonts
        self.font_title = pygame.font.SysFont("helvetica", FONT_TITLE_SIZE, bold=True)
        self.font_large = pygame.font.SysFont("helvetica", FONT_LARGE_SIZE, bold=True)
        self.font_medium = pygame.font.SysFont("helvetica", FONT_MEDIUM_SIZE)
        self.font_small = pygame.font.SysFont("helvetica", FONT_SMALL_SIZE)
        self.font_tiny = pygame.font.SysFont("helvetica", FONT_TINY_SIZE)
        # Pre-loaded assets (from game)
        self.keys_image = game.keys_image
        self.player_shadow_base = game.player_shadow_base
        self.shield_bubble_base = game.shield_bubble_base
        # Labels used in highscore screen
        self.HIGHSCORE_LABELS = HIGHSCORE_LABELS

        self.score = game.score
        self.highscore = game.highscore
        self.virtual_keyboard = game.virtual_keyboard
        self._pending_highscores = []
        self._pending_values = {}
        self._just_broken = []
        self.input = game.input


    # ------------------------------------------------------------------ #
    # Generic text helpers
    # ------------------------------------------------------------------ #
    def draw_text(self, text, font, color, center):
        surface = font.render(text, True, color)
        pos = (center[0] - surface.get_width() // 2,
               center[1] - surface.get_height() // 2)
        self.screen.blit(surface, pos)
        return surface

    def draw_text_left(self, text, font, color, x, center_y):
        surface = font.render(text, True, color)
        self.screen.blit(surface, (x, center_y - surface.get_height() // 2))
        return surface

    def format_highscore_value(self, category, value):
        if category == "distance_m":
            return f"{int(value)} m"
        if category == "duration":
            total_seconds = max(0, int(value))
            return f"{total_seconds // 60:02d}:{total_seconds % 60:02d}"
        return str(int(value))

    # ------------------------------------------------------------------ #
    # World
    # ------------------------------------------------------------------ #
    def draw_world(self):
        game = self.game
        offset = int(game.score.distance) % SCREEN_HEIGHT
        self.screen.blit(game.background, (0, offset - SCREEN_HEIGHT))
        self.screen.blit(game.background, (0, offset))
        game.decor.draw(self.screen)
        game.signs.draw(self.screen)
        game.all_lines.draw(self.screen)
        game.rivals.draw(self.screen)
        game.fuels.draw(self.screen)
        game.shields.draw(self.screen)
        self.draw_player_shadow()
        self.screen.blit(game.player.image, game.player.rect)
        self.draw_shield_bubble()
        self.screen.blit(game.fuel_bar.image, game.fuel_bar.rect)
        self.draw_jump_wing()

    def draw_player_shadow(self):
        game = self.game
        if game.player.is_airborne:
            height = math.sin(math.pi * game.player.jump_progress)
        else:
            height = 0.0
        scale = 1.0 - 0.35 * height
        if scale >= 0.99:
            shadow = self.player_shadow_base.copy()
        else:
            size = (max(1, int(84 * scale)), max(1, int(28 * scale)))
            shadow = pygame.transform.smoothscale(self.player_shadow_base, size)
        shadow.set_alpha(int(150 - 80 * height))
        rect = shadow.get_rect(
            center=(game.player.rect.centerx, game.player.rect.bottom + 3)
        )
        self.screen.blit(shadow, rect)

    def draw_jump_wing(self):
        game = self.game
        shielded = game.shield_time_left > 0
        progress = 0.0 if shielded else game.player.jump_recharge_progress
        flap = 0.0
        if game.jump_ready_pulse > 0 and not shielded:
            flap = (0.35 - game.jump_ready_pulse) / 0.35
        wing = make_wing_image(progress, flap)
        rect = wing.get_rect(
            centerx=game.fuel_bar.rect.centerx,
            bottom=game.fuel_bar.rect.top - WING_GAP_ABOVE_FUEL_BAR,
        )
        self.screen.blit(wing, rect)

    def draw_shield_bubble(self):
        game = self.game
        if game.shield_time_left <= 0:
            return
        bubble = self.shield_bubble_base.copy()
        if game.shield_time_left < 1.0:
            alpha = 80 if int(game.shield_time_left * 8) % 2 == 0 else 170
        else:
            alpha = int(165 + 15 * math.sin(game.play_time * 6))
        bubble.set_alpha(max(0, min(255, alpha)))
        rect = bubble.get_rect(center=game.player.rect.center)
        self.screen.blit(bubble, rect)

    # ------------------------------------------------------------------ #
    # HUD
    # ------------------------------------------------------------------ #
    def draw_hud(self):
        game = self.game
        self.draw_text(f"Score: {game.score.score}",
                       self.font_medium, WHITE, (120, 30))
        self.draw_text(f"Best: {max(game._best_score(), game.score.score)}",
                       self.font_small, WHITE, (120, 58))

    # ------------------------------------------------------------------ #
    # Menu
    # ------------------------------------------------------------------ #
    def draw_menu(self):
        game = self.game
        self.screen.blit(game.overlay, (0, 0))
        self.draw_text("TOP CAR RACE 1.1", self.font_title, WHITE,
                        (SCREEN_WIDTH // 2, 120))
        best = max(game._best_score(), game.score.score)
        self.draw_text(f"Best: {best}", self.font_medium, GOLD,
                        (SCREEN_WIDTH // 2, 180))
        keys_rect = game.keys_image.get_rect(center=(SCREEN_WIDTH // 2, 285))
        self.screen.blit(game.keys_image, keys_rect)
        controls = [
            "1 : Records    2 : Pause    3 : Music",
        ]
        for i, line in enumerate(controls):
            self.draw_text(line, self.font_small, WHITE,
                           (SCREEN_WIDTH // 2, 400 + i * 28))
        if int(game.state_time * 60) % 90 < 55:
            self.draw_text("Press ENTER to Start", self.font_large, (120, 255, 120),
                           (SCREEN_WIDTH // 2, 520))

    # ------------------------------------------------------------------ #
    # Highscores
    # ------------------------------------------------------------------ #
    def draw_highscores(self):
        game = self.game
        self.screen.blit(game.overlay, (0, 0))
        self.draw_text("RECORDS", self.font_title, WHITE,
                       (SCREEN_WIDTH // 2, 100))
        y = 205
        for category in ("score", "distance_m", "duration", "rivals"):
            entry = game.highscore.entry(category)
            self.draw_text_left(self.HIGHSCORE_LABELS[category], self.font_medium,
                                WHITE, 130, y)
            self.draw_text_left(
                self.format_highscore_value(category, entry["value"]),
                self.font_medium, GOLD, 420, y)
            self.draw_text_left(
                entry["name"] or "-", self.font_medium,
                WHITE if entry["name"] else DIM, 580, y)
            y += 30
            pygame.draw.line(self.screen, (255, 255, 255, 90),
                            (120, y), (680, y), 1)
            y += 38
        self.draw_text("Back to Menu: ESC / Q", self.font_medium, WHITE,
                       (SCREEN_WIDTH // 2, 540))

    # ------------------------------------------------------------------ #
    # Name entry
    # ------------------------------------------------------------------ #
    def draw_name_entry(self):
        game = self.game
        self.screen.blit(game.overlay, (0, 0))
        gold = (255, 215, 0)
        self.draw_text("NEW RECORD!", self.font_title, gold,
                       (SCREEN_WIDTH // 2, 72))
        y = 128
        for category in game._pending_highscores:
            self.draw_text(
                f"{self.HIGHSCORE_LABELS[category]}: "
                f"{self.format_highscore_value(category, game._pending_values.get(category, 0))}",
                self.font_medium, WHITE, (SCREEN_WIDTH // 2, y))
            y += 28

        vk = game.virtual_keyboard
        slot_w, slot_h, slot_gap = 46, 56, 10
        slots_w = 6 * slot_w + 5 * slot_gap
        slot_x = (SCREEN_WIDTH - slots_w) // 2
        slot_y = 240
        blink_on = int(game.state_time * 2) % 2 == 0
        for i in range(6):
            rect = pygame.Rect(slot_x + i * (slot_w + slot_gap), slot_y,
                               slot_w, slot_h)
            current = i == len(vk.chars)
            border = gold if (current and blink_on) else (200, 200, 200)
            pygame.draw.rect(self.screen, (20, 20, 20), rect, border_radius=8)
            pygame.draw.rect(self.screen, border, rect, 3, border_radius=8)
            letter = vk.chars[i] if i < len(vk.chars) else "_"
            if letter == " ":
                letter = "·"
            color = WHITE if i < len(vk.chars) else (140, 140, 140)
            self.draw_text(letter, self.font_large, color, rect.center)
        self.draw_text(f"{len(vk.chars)}/6 letters", self.font_small,
                       gold if vk.is_complete else (170, 170, 170),
                       (SCREEN_WIDTH // 2, slot_y + slot_h + 16))

        origin = game._vk_origin()
        for row, col, key, rect in vk.key_rects(origin):
            selected = (row, col) == (vk.row, vk.col)
            if key == KEY_OK:
                fill = (40, 160, 70) if vk.is_complete else (60, 60, 60)
            elif key == KEY_DELETE:
                fill = (150, 45, 45)
            elif key == KEY_SPACE:
                fill = (70, 90, 140)
            else:
                fill = (45, 45, 45)
            if selected:
                fill = gold
            pygame.draw.rect(self.screen, fill, rect, border_radius=8)
            pygame.draw.rect(self.screen, (255, 255, 255), rect, 2,
                             border_radius=8)
            if len(key) > 3:
                font = self.font_tiny
            elif len(key) > 1:
                font = self.font_small
            else:
                font = self.font_medium
            self.draw_text(key, font, (0, 0, 0) if selected else WHITE,
                           rect.center)

        self.draw_text(
            "Ok keys: navigate    ENTER/SPACE: select    "
            "BACKSPACE: delete    ESC: exit",
            self.font_small, WHITE, (SCREEN_WIDTH // 2, 548))

    # ------------------------------------------------------------------ #
    # Countdown overlay
    # ------------------------------------------------------------------ #
    def draw_countdown(self, text):
        self.screen.blit(self.game.overlay, (0, 0))
        self.draw_text(text, self.font_title, WHITE,
                       (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
