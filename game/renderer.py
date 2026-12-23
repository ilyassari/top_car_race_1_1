"""Rendering for TOP CAR RACE 2."""
import math
import pygame

from game.assets import load_image
from game.exhaust import draw_exhaust
from game.wing_indicator import make_wing_image
from settings import (
    GAME_TITLE, SCREEN_WIDTH, SCREEN_HEIGHT, WHITE, RED, GOLD, DIM, LABEL_COLOR,
    FONT_TITLE_SIZE, FONT_LARGE_SIZE, FONT_MEDIUM_SIZE, FONT_SMALL_SIZE, FONT_TINY_SIZE,
    WING_GAP_ABOVE_FUEL_BAR,
)
from game.highscore import NAME_LENGTH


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
        self.key_font = pygame.font.SysFont("helvetica", 24, bold=True)
        self.control_frames = self._menu_keycaps(game.keys_image)
        self.control_rect = game.keys_image.get_rect(center=(SCREEN_WIDTH // 2, 285))
        self.splash = self._splash_art()
        self.menu_controls = (("1", "Records"), ("2", "Music"),
                              ("3", "Select Car"), ("4", "Select Map"))
        gap = 24
        self.shortcut_font = pygame.font.SysFont("helvetica", 22)
        widths = [36 + 7 + self.shortcut_font.size(text)[0] for _, text in self.menu_controls]
        x = (SCREEN_WIDTH - sum(widths) - gap * (len(widths) - 1)) // 2
        self.menu_buttons = []
        for width in widths:
            self.menu_buttons.append(pygame.Rect(x, 369, width, 38))
            x += width + gap
        (self.records_button, self.music_button,
         self.car_button, self.map_button) = self.menu_buttons
        green = (120, 255, 120)
        self.start_prefix = self.font_large.render("Start with", True, green)
        self.start_suffix = self.font_large.render("or a driving key", True, green)
        self.enter_width = self.key_font.size("ENTER")[0] + 28
        prompt_width = self.start_prefix.get_width() + self.enter_width + self.start_suffix.get_width() + 20
        self.start_button = pygame.Rect(0, 493, prompt_width, 54)
        self.start_button.centerx = SCREEN_WIDTH // 2
        self.profile_button = pygame.Rect(SCREEN_WIDTH // 2 - 145, 24, 290, 40)
        self.retry_button = pygame.Rect(SCREEN_WIDTH // 2 - 174, 462, 164, 48)
        self.menu_button = pygame.Rect(SCREEN_WIDTH // 2 + 10, 462, 164, 48)
        self.resume_button = pygame.Rect(SCREEN_WIDTH // 2 - 105, 276, 210, 52)
        self.pause_menu_button = pygame.Rect(SCREEN_WIDTH // 2 - 105, 348, 210, 52)
        self.player_shadow_base = game.player_shadow_base
        self.shield_bubble_base = game.shield_bubble_base
        # Labels used in highscore screen
        self.HIGHSCORE_LABELS = HIGHSCORE_LABELS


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
    def draw_world(self, track_only=False, show_boost=False):
        game = self.game
        camera_y = round(game.camera_y)
        offset = (int(game.score.distance) - camera_y) % SCREEN_HEIGHT
        self.screen.blit(game.background, (0, offset - SCREEN_HEIGHT))
        self.screen.blit(game.background, (0, offset))
        groups = (game.decor, game.signs, game.all_lines)
        if not track_only:
            groups += (game.rivals, game.fuels, game.shields, game.power_pickups)
        self.screen.blits(((s.image, (s.rect.x, s.rect.y - camera_y))
                           for group in groups for s in group), doreturn=False)
        if track_only:
            return
        # Blink only the car and its effects. Race time freezes during pause.
        if not game.start_protected or game.play_time % 0.4 < 0.26:
            car = game.player.rect.move(0, -camera_y)
            self.draw_player_shadow(car)
            if show_boost:
                draw_exhaust(self.screen, game.player, game.play_time, camera_y)
            self.screen.blit(game.player.image, car)
            if not game.start_protected:
                self.draw_shield_bubble(car)
        self.screen.blit(game.fuel_bar.image, game.fuel_bar.rect)
        self.draw_jump_wing()
        game.power_bar.draw(self.screen)

    def draw_player_shadow(self, car):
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
            center=(car.centerx, car.bottom + 3)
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

    def draw_shield_bubble(self, car):
        game = self.game
        if game.shield_time_left <= 0:
            return
        bubble = self.shield_bubble_base.copy()
        if game.shield_time_left < 1.0:
            alpha = 80 if int(game.shield_time_left * 8) % 2 == 0 else 170
        else:
            alpha = int(165 + 15 * math.sin(game.play_time * 6))
        bubble.set_alpha(max(0, min(255, alpha)))
        rect = bubble.get_rect(center=car.center)
        self.screen.blit(bubble, rect)

    # ------------------------------------------------------------------ #
    # HUD
    # ------------------------------------------------------------------ #
    def draw_mute(self):
        x, y = SCREEN_WIDTH - 47, 12
        pygame.draw.rect(self.screen, (14, 19, 30), (x, y, 39, 32), border_radius=8)
        pygame.draw.polygon(self.screen, WHITE, (
            (x + 8, y + 13), (x + 13, y + 13), (x + 19, y + 8),
            (x + 19, y + 24), (x + 13, y + 19), (x + 8, y + 19)))
        pygame.draw.line(self.screen, RED, (x + 23, y + 12), (x + 30, y + 20), 2)
        pygame.draw.line(self.screen, RED, (x + 30, y + 12), (x + 23, y + 20), 2)

    def draw_hud(self):
        game = self.game
        # Keep the whole left lane visible, even against bright traffic.
        pygame.draw.rect(self.screen, (14, 19, 30), (8, 10, 86, 108), border_radius=8)
        best = max(game._best_score(), game.score.score)
        for label, value, color, y in (("SCORE", game.score.score, WHITE, 28),
                                       ("BEST", best, GOLD, 78)):
            self.draw_text(label, self.font_tiny, (192, 204, 220), (51, y))
            self.draw_text(str(value), self.font_medium, color, (51, y + 21))

    def draw_damage_hud(self, damage: int, max_damage: int = 6):
        """6 can puanını 3 yıldız olarak gösterir (her yıldız 2 puan)."""
        stars = 3
        star_radius = 12
        gap = 28
        start_x = SCREEN_WIDTH - 40 - (stars - 1) * gap
        y = 32
        for i in range(stars):
            pts = self._star_points((start_x + i * gap, y), star_radius)
            if damage >= 2 * (i + 1):
                pygame.draw.polygon(self.screen, GOLD, pts)
            elif damage == 2 * i + 1:
                # Yarım yıldız (sadece sol tarafı boyalı)
                pts_left = [pts[0], pts[1], pts[2], pts[3], pts[9]]
                pygame.draw.polygon(self.screen, GOLD, pts_left)
                pygame.draw.polygon(self.screen, (120, 120, 120), pts, 1)
            else:
                pygame.draw.polygon(self.screen, (120, 120, 120), pts, 1)

    @staticmethod
    def _star_points(center, radius):
        """5 noktalı yıldız köşe noktaları."""
        import math
        pts = []
        for i in range(10):
            angle = math.radians(90 + i * 36)
            r = radius if i % 2 == 0 else radius / 2
            pts.append((center[0] + r * math.cos(angle),
                        center[1] - r * math.sin(angle)))
        return pts

    # ------------------------------------------------------------------ #
    # Menu
    # ------------------------------------------------------------------ #
    @staticmethod
    def _splash_art():
        cover = load_image("images/cover.png")
        # Center the original artwork and fill the window without stretching.
        screen = pygame.Rect(0, 0, SCREEN_WIDTH, SCREEN_HEIGHT)
        crop = screen.fit(cover.get_rect())
        return pygame.transform.smoothscale(cover.subsurface(crop), screen.size).convert()

    def draw_splash(self):
        self.screen.blit(self.splash, (0, 0))
        y = SCREEN_HEIGHT - 45
        center = SCREEN_WIDTH // 2
        pulse = (1 + math.cos(self.game.state_time * 4)) / 2
        color = (255, 215 + round(40 * pulse), round(225 * pulse))
        prompt = self.font_large.render("Press any button", True, color)
        pos = prompt.get_rect(center=(center, y))
        outline = self.font_large.render("Press any button", True, (18, 12, 18))
        for dx in (-2, 0, 2):
            for dy in (-2, 0, 2):
                self.screen.blit(outline, pos.move(dx, dy))
        self.screen.blit(prompt, pos)
        for side in (-1, 1):
            for i, tint in enumerate((GOLD, (206, 80, 16), (138, 34, 24))):
                x = center + side * (prompt.get_width() // 2 + 23 + i * 13)
                pygame.draw.polygon(self.screen, tint,
                                    ((x, y - 10), (x + 8, y - 10),
                                     (x, y + 10), (x - 8, y + 10)))

    def _menu_keycaps(self, original):
        """Animate all three rows together, keeping the white key faces intact."""
        keys = original.copy()
        width = keys.get_width()
        # The original artwork already has all three arrows.
        text = self.font_small.render("SPACE", True, (51, 51, 51))
        keys.blit(text, text.get_rect(center=(width // 2, 97)))

        frames = []
        base_height = 13  # include the rounded lower corners in the moving base
        for depth in range(8):
            frame = pygame.Surface(keys.get_size(), pygame.SRCALPHA)
            for top, bottom in ((0, 41), (41, 81), (81, 122)):
                split = bottom - base_height
                frame.blit(keys, (0, top + depth), (0, top, width, split - top))
                base = keys.subsurface((0, split, width, base_height))
                base = pygame.transform.smoothscale(base, (width, base_height - depth))
                frame.blit(base, (0, split + depth))
            frames.append(frame)
        return frames

    @staticmethod
    def _key_depth(t):
        """Ease down, hold for a beat, then release."""
        phase = max(0.0, min(1.0, t / 0.13, (0.50 - t) / 0.17))
        return round(7 * phase * phase * (3 - 2 * phase))

    def _draw_key_face(self, cap, depth, face, base):
        shadow = cap.copy()
        shadow.height += 8
        shadow.y += depth
        shadow.height -= depth
        pygame.draw.rect(self.screen, base, shadow, border_radius=7)
        front = cap.move(0, depth)
        pygame.draw.rect(self.screen, face, front, border_radius=7)
        return front

    def _draw_key(self, label, font, cap, depth, face, base, ink):
        front = self._draw_key_face(cap, depth, face, base)
        self.draw_text(label, font, ink, front.center)

    def draw_arrow(self, rect, key):
        """Draw a keycap and rotate its arrow to match the bound key."""
        dx, dy = {pygame.K_LEFT: (-1, 0), pygame.K_RIGHT: (1, 0),
                  pygame.K_UP: (0, -1), pygame.K_DOWN: (0, 1)}[key]
        cap = rect.copy()
        cap.height -= 8
        depth = 3 if rect.collidepoint(pygame.mouse.get_pos()) else 0
        x, y = self._draw_key_face(cap, depth, WHITE, DIM).center
        arrow = ((-10, -4), (0, -4), (0, -10), (11, 0), (0, 10), (0, 4), (-10, 4))
        pygame.draw.polygon(self.screen, (45, 45, 45),
                            [(x + a * dx - b * dy, y + a * dy + b * dx) for a, b in arrow])

    def _draw_profile(self):
        center, y = self.profile_button.center
        name = self.key_font.render(self.game.nickname, True, GOLD)
        switch = self.font_small.render("Switch Player", True, WHITE)
        cap = pygame.Rect(0, 0, 46, 24)
        cap.center = (center + (name.get_width() - switch.get_width()) // 2, y - 4)
        self.screen.blit(name, name.get_rect(midright=(cap.left - 14, y)))
        self._draw_key("TAB", self.font_small, cap, 0, WHITE, (176, 176, 176), (40, 40, 40))
        self.screen.blit(switch, switch.get_rect(midleft=(cap.right + 10, y)))
        if not self.game.profile_saved:
            self.draw_text("Nickname saved for this session only", self.font_small, GOLD,
                           (center, 76))

    def start_hit(self, pos):
        if self.start_button.collidepoint(pos):
            return True
        if not self.control_rect.collidepoint(pos):
            return False
        # Ignore the transparent gaps between the animated driving keys.
        depth = self._key_depth(self.game.state_time % 1.8 - 0.4)
        local = (pos[0] - self.control_rect.x, pos[1] - self.control_rect.y)
        return self.control_frames[depth].get_at(local).a > 0

    def _draw_start_prompt(self, hover, depth):
        x, y = self.start_button.center
        left, right = self.start_prefix, self.start_suffix
        cap = pygame.Rect(0, 0, self.enter_width, 39)
        cap.center = (x + (left.get_width() - right.get_width()) // 2, y - 4)
        self.screen.blit(left, left.get_rect(midright=(cap.left - 10, y)))
        self.screen.blit(right, right.get_rect(midleft=(cap.right + 10, y)))
        color = WHITE if hover else (120 + depth * 12, 255, 120 + depth * 12)
        self._draw_key("ENTER", self.key_font, cap, depth, color, (44, 137, 64), (18, 49, 24))

    def _draw_shortcuts(self):
        for (key, label), rect in zip(self.menu_controls, self.menu_buttons):
            cap = pygame.Rect(rect.x, rect.y, 36, rect.height - 8)
            self._draw_key(key, self.key_font, cap, 0, GOLD,
                           (183, 124, 9), (32, 24, 4))
            self.draw_text_left(label, self.shortcut_font, WHITE,
                                cap.right + 7, rect.centery - 1)

    def draw_menu(self):
        game = self.game
        self.screen.blit(game.overlay, (0, 0))
        self.draw_text(GAME_TITLE.upper(), self.font_title, WHITE,
                       (SCREEN_WIDTH // 2, 120))
        best = max(game._best_score(), game.score.score)
        self.draw_text(f"Best: {best}", self.font_medium, GOLD,
                       (SCREEN_WIDTH // 2, 180))
        self._draw_profile()
        self._draw_shortcuts()
        # Only the driving keys and Enter animate together.
        depth = self._key_depth(game.state_time % 1.8 - 0.4)
        self.screen.blit(self.control_frames[depth], self.control_rect)
        self._draw_start_prompt(self.start_hit(pygame.mouse.get_pos()), depth)

    def draw_race_stats(self):
        score = self.game.score
        minutes, seconds = divmod(int(self.game.play_time), 60)
        stats = (("Distance", f"{score.distance_m} m"),
                 ("Time", f"{minutes:02d}:{seconds:02d}"),
                 ("Overtakes", str(score.rivals_passed)),
                 ("Jumps", str(score.jump_count)))
        bar = pygame.Rect(0, 32, 592, 82)
        bar.centerx = SCREEN_WIDTH // 2
        pygame.draw.rect(self.screen, (14, 19, 30), bar, border_radius=10)
        width = bar.width // len(stats)
        for i, (label, value) in enumerate(stats):
            x = bar.left + i * width
            if i:
                pygame.draw.line(self.screen, (60, 68, 82),
                                 (x, bar.top + 16), (x, bar.bottom - 16))
            self.draw_text(label, self.shortcut_font, WHITE, (x + width // 2, bar.top + 23))
            self.draw_text(value, self.key_font, GOLD, (x + width // 2, bar.top + 56))

    def draw_pause(self):
        self.draw_text("PAUSED", self.font_title, WHITE, (SCREEN_WIDTH // 2, 211))
        self.draw_action_buttons((self.resume_button, "Resume", "ESC"),
                                 (self.pause_menu_button, "Menu", "Q"))

    def draw_game_over_buttons(self):
        self.draw_action_buttons((self.retry_button, "Retry", "ENTER"),
                                 (self.menu_button, "Menu", "ESC"))

    def draw_action_buttons(self, primary, secondary):
        mouse = pygame.mouse.get_pos()
        for (rect, action, shortcut), face, base, ink in (
            (primary, (120, 255, 120), (44, 137, 64), (18, 49, 24)),
            (secondary, WHITE, (168, 175, 186), (28, 35, 44)),
        ):
            cap = rect.copy()
            cap.height -= 8
            depth = 3 if rect.collidepoint(mouse) else 0
            front = self._draw_key_face(cap, depth, face, base)
            key = pygame.Rect(0, 0, 62, 26)
            key.midright = (front.right - 10, front.centery)
            pygame.draw.rect(self.screen, ink, key, border_radius=5)
            self.draw_text(shortcut, self.font_small, WHITE, key.center)
            self.draw_text(action, self.key_font, ink,
                           ((front.left + key.left) // 2, front.centery))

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
        center = SCREEN_WIDTH // 2
        entry = game.nickname_input
        if entry.confirming:
            self.draw_text(f"Delete {entry.selected}?", self.font_title, WHITE, (center, 201))
            self.draw_text("Their records will stay on the leaderboard.", self.font_medium,
                           WHITE, (center, 265))
            self._player_actions(entry)
            self.draw_text(entry.error or "LEFT / RIGHT to choose     ENTER to confirm     ESC to cancel",
                           self.font_small, GOLD if entry.error else WHITE, (center, 435))
            return
        if entry.players:
            title = "SWITCH PLAYER" if game.nickname else "SELECT PLAYER"
            self.draw_text(title, self.font_title, WHITE, (center, 67))
            self._saved_players(entry)
            for x in (center - 173, center + 70):
                pygame.draw.line(self.screen, (105, 110, 117), (x, 367), (x + 103, 367))
            self.draw_text("New Player", self.key_font, GOLD, (center, 367))
        else:
            self.draw_text(GAME_TITLE.upper(), self.font_title, WHITE, (center, 120))
            self.draw_text("Choose a nickname", self.font_large, GOLD, (center, 219))
            self.draw_text("Your records will be saved under this name.", self.font_medium,
                           WHITE, (center, 260))

        field = entry.FIELD if entry.players else entry.FIRST_FIELD
        create = entry.CREATE if entry.players else entry.FIRST_CREATE
        editing = entry.focus == "new"
        pygame.draw.rect(self.screen, (20, 20, 20), field, border_radius=8)
        pygame.draw.rect(self.screen, GOLD if editing else DIM, field, 3 if editing else 2, 8)
        if editing or entry.name:
            name = self.draw_text(entry.name, self.font_large, WHITE, field.center)
        else:
            self.draw_text("Type a nickname", self.font_medium, DIM, field.center)
        if editing and len(entry.name) < NAME_LENGTH and int(game.state_time * 2) % 2 == 0:
            x = name.get_rect(center=field.center).right + 3
            pygame.draw.rect(self.screen, GOLD, (x, field.y + 12, 2, 32))
        if editing:
            prompt = ("Press ENTER to continue" if entry.can_submit
                      else f"Type 1–{NAME_LENGTH} characters")
            self.draw_text(prompt, self.font_medium, (120, 255, 120) if entry.can_submit else WHITE,
                           create.center)

    def _saved_players(self, entry):
        count = len(entry.players)
        label = f"Saved Players   {entry.index + 1} / {count}" if count > 1 else "Saved Player"
        self.draw_text(label, self.key_font, GOLD, (SCREEN_WIDTH // 2, 135))
        pygame.draw.rect(self.screen, (14, 19, 30), entry.PLAYER, border_radius=9)
        if entry.focus == "player":
            pygame.draw.rect(self.screen, GOLD, entry.PLAYER, 3, 9)
        self.draw_text(entry.selected, self.font_large, WHITE, entry.PLAYER.center)
        if count > 1:
            self.draw_arrow(entry.PREV, pygame.K_LEFT)
            self.draw_arrow(entry.NEXT, pygame.K_RIGHT)
        self._player_actions(entry)

    def _player_actions(self, entry):
        buttons = (
            (entry.REMOVE if entry.confirming else entry.DELETE,
             "Delete", (255, 98, 98), (166, 42, 42), (57, 8, 8),
             entry.focus in ("delete", "remove")),
            (entry.CANCEL if entry.confirming else entry.SELECT,
             "Cancel" if entry.confirming else "Select",
             WHITE if entry.confirming else (120, 255, 120),
             DIM if entry.confirming else (44, 137, 64), (18, 40, 25),
             entry.focus in ("select", "cancel")),
        )
        for rect, label, face, base, ink, focused in buttons:
            if focused:
                pygame.draw.rect(self.screen, GOLD, rect.inflate(12, 12), 3, 11)
            cap = rect.copy()
            cap.height -= 8
            depth = 3 if rect.collidepoint(pygame.mouse.get_pos()) else 0
            self._draw_key(label, self.key_font, cap, depth, face, base, ink)

    # ------------------------------------------------------------------ #
    # Countdown overlay
    # ------------------------------------------------------------------ #
    def draw_countdown(self, text):
        if text != "GO!":
            self.screen.blit(self.game.overlay, (0, 0))
        center = (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
        self.draw_text(text, self.font_title, (12, 19, 27), (center[0], center[1] + 3))
        self.draw_text(text, self.font_title, (120, 255, 120) if text == "GO!" else WHITE, center)
