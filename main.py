"""Top Car Race 1.1 — Lane-based car game with Pygame.

Features:
- Start menu, non-blocking 3-2-1 countdown (no time.sleep)
- Pause (2), music toggle (3)
- Increasing difficulty over time, UP to accelerate
- Smooth lane switching + tilt animation, jump shadow, cooldown-based jump
- Score: distance + rival pass points, Game Over statistics
- High scores: best score / longest distance / longest time / most rivals
  stored in highscore.json; name entry via on-screen keyboard on new record
- Procedural background, roadside decorations, km signs
- Shield power-up (6s or first hit)
- All timing dt-based (testable)
"""
import math
import random
import sys

import pygame

from settings import (
    SCREEN_WIDTH, SCREEN_HEIGHT, FPS,
    COUNTDOWN_DURATION, SHIELD_DURATION, RIVAL_PASS_POINTS,
    ROAD_SCROLL_FACTOR, WING_GAP_ABOVE_FUEL_BAR,
    JUMP_TARGET_GAP_PX, JUMP_CLEAR_MARGIN_PX, SIGN_INTERVAL_M,
    LANES, WHITE, RED, GOLD, DARK_OVERLAY,
    SPEED_ACCEL, SFX_DEFAULT_VOLUME,
)
from game.background import make_background
from game.player import PlayerCar, RivalCar
from game.check_point import ScoreCounter
from game.decor import Decor, RoadSign
from game.fuel import Fuel, FuelBar
from game.lane import create_lines
from game.highscore import DEFAULT_NAME, HighScore
from game.shield import ShieldPickup
from game.sounds import BackgroundMusic, SoundEffects
from game.virtual_keyboard import KEY_DELETE, KEY_OK, KEY_SPACE, VirtualKeyboard
from game.wing_indicator import make_wing_image
from game.assets import load_image
from game.input_manager import InputManager
from game.renderer import Renderer


# Game states
MENU = "menu"
COUNTDOWN = "countdown"
PLAYING = "playing"
PAUSED = "paused"
GAME_OVER = "game_over"
NAME_ENTRY = "name_entry"
HIGHSCORES = "highscores"


HIGHSCORE_LABELS = {
    "score": "Highest Score",
    "distance_m": "Longest Distance",
    "duration": "Longest Duration",
    "rivals": "Most Opponents",
}

VK_TOP = 338


def _hitbox_collide(player, rival):
    """Rival collision: shrunken hitboxes + body masks must overlap.

    Visual empty corners/mirrors don't count; only real body overlap.
    """
    return (player.hit_rect.colliderect(rival.hit_rect)
            and pygame.sprite.collide_mask(player, rival))


class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Top Car Race 1.1")

        self.clock = pygame.time.Clock()
        self.running = True
        self.muted = False

        self.background_music = BackgroundMusic()
        self.sounds = SoundEffects(volume=SFX_DEFAULT_VOLUME)

        # Procedural background (grass, asphalt, edge lines).
        self.background = make_background(SCREEN_WIDTH, SCREEN_HEIGHT)
        self.keys_image = load_image("images/keys.png")

        # Semi-transparent dark overlay for menu/pause/game over.
        self.overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        self.overlay.fill(DARK_OVERLAY)

        # Player car jump shadow (layered ellipse, soft edges).
        self.player_shadow_base = pygame.Surface((84, 28), pygame.SRCALPHA)
        for scale, alpha in ((1.0, 90), (0.78, 110), (0.55, 130)):
            w = int(84 * scale)
            h = int(28 * scale)
            rect = pygame.Rect((84 - w) // 2, (28 - h) // 2, w, h)
            pygame.draw.ellipse(
                self.player_shadow_base, (0, 0, 0, alpha), rect
            )

        # Shield bubble: shield.png scaled to car size.
        self.shield_bubble_base = pygame.transform.smoothscale(
            load_image("images/shield.png"), (150, 195)
        )

        self.score = ScoreCounter()
        self.highscore = HighScore()
        self.virtual_keyboard = VirtualKeyboard()
        self._pending_highscores = []
        self._pending_values = {}
        self._just_broken = []
        self._highscores_return_state = MENU

        self.input = InputManager()
        self._current_speed = 9.0  # start at base speed (9 + difficulty 0)
        self.SPEED_ACCEL = SPEED_ACCEL

        self.state = MENU
        self.state_time = 0.0
        self.play_time = 0.0
        self.game_over_reason = ""

        self.renderer = Renderer(self)

        self.reset_world()
        self.background_music.play()

    # ------------------------------------------------------------------ #
    # World setup
    # ------------------------------------------------------------------ #
    def reset_world(self):
        self.all_lines = create_lines()

        # Roadside decorations (tree / pine / bush / rock)
        self.decor = pygame.sprite.Group()
        for i in range(12):
            if random.random() < 0.5:
                x = random.randint(30, 78)
            else:
                x = random.randint(722, 770)
            y = -i * 170 + random.randint(-30, 30)
            self.decor.add(Decor(x, y))

        self.rivals = pygame.sprite.Group()
        # Rivals spawn in rows (see RivalCar.spawn_row):
        # fill from just above screen up to ~2200 px up.
        rival_y = -120
        while rival_y > -2200:
            RivalCar.spawn_row(rival_y, self.rivals)
            rival_y -= random.randint(
                RivalCar.ROW_GAP_MIN, RivalCar.ROW_GAP_MAX
            )

        self.player = PlayerCar(LANES[2], SCREEN_HEIGHT - 20)

        self.fuel_bar = FuelBar()

        self.fuels = pygame.sprite.Group()
        fuel = Fuel(random.choice(LANES), random.randint(-1000, -500))
        self.fuels.add(fuel)

        self.shields = pygame.sprite.Group()
        shield = ShieldPickup(
            random.choice(LANES), random.randint(-2400, -1200)
        )
        self.shields.add(shield)
        self.shield_time_left = 0.0

        # Km signs (right side only: 1000 m, 2000 m, ...)
        self.signs = pygame.sprite.Group()
        self.next_sign_m = SIGN_INTERVAL_M

        # Jump ready pulse state
        self.jump_ready_pulse = 0.0
        self._jump_was_ready = True

        self.score.reset()
        self.play_time = 0.0

    def _ensure_rival_rows(self):
        """Spawn a new row if the topmost row has entered the buffer zone."""
        if not self.rivals:
            RivalCar.spawn_row(-120, self.rivals)
            return
        highest_y = min(r.rect.centery for r in self.rivals)
        if highest_y >= -RivalCar.ROW_GAP_MIN:
            gap = random.randint(
                RivalCar.ROW_GAP_MIN, RivalCar.ROW_GAP_MAX
            )
            RivalCar.spawn_row(highest_y - gap, self.rivals)

    # ------------------------------------------------------------------ #
    # State transitions
    # ------------------------------------------------------------------ #
    def start_countdown(self):
        self.reset_world()
        self.state = COUNTDOWN
        self.state_time = 0.0
        self.input.reset()
        self.background_music.play()
        if self.muted:
            self.background_music.set_muted(True)
        self.sounds.play_countdown()

    def to_menu(self):
        self.reset_world()
        self.state = MENU
        self.state_time = 0.0
        self.background_music.play()
        if self.muted:
            self.background_music.set_muted(True)

    @staticmethod
    def _format_duration(total_seconds):
        total_seconds = max(0, int(total_seconds))
        return f"{total_seconds // 60:02d}:{total_seconds % 60:02d}"

    def _format_highscore_value(self, category, value):
        if category == "distance_m":
            return f"{int(value)} m"
        if category == "duration":
            return self._format_duration(value)
        return str(int(value))

    def _best_score(self):
        """Best score: single source of truth is highscore.json (HighScore)."""
        return self.highscore.entry("score")["value"]

    def _run_values(self):
        """Current run values that can break records."""
        return {
            "score": self.score.score,
            "distance_m": self.score.distance_m,
            "duration": int(self.play_time),
            "rivals": self.score.rivals_passed,
        }

    def _confirm_highscores(self, name):
        """Save broken records with given name and go to Game Over."""
        self.highscore.save(name, self._pending_values, self._pending_highscores)
        self._pending_highscores = []
        self._pending_values = {}
        self.state = GAME_OVER
        self.state_time = 0.0

    def _vk_origin(self):
        return VirtualKeyboard.grid_layout(SCREEN_WIDTH, VK_TOP)

    def trigger_game_over(self, reason):
        if self.state != PLAYING:
            return
        self.state_time = 0.0
        self.game_over_reason = reason
        self.background_music.stop()
        self.sounds.play_game_over()

        self._pending_values = self._run_values()
        self._pending_highscores = self.highscore.evaluate(self._pending_values)
        self._just_broken = list(self._pending_highscores)
        if self._pending_highscores:
            # Record broken: require name entry before saving.
            self.virtual_keyboard.reset()
            self.state = NAME_ENTRY
        else:
            self.state = GAME_OVER

    # ------------------------------------------------------------------ #
    # Input handling
    # ------------------------------------------------------------------ #
    def handle_event(self, event):
        if event.type == pygame.QUIT:
            self.running = False
            return

        if event.type == pygame.KEYUP:
            self.input.key_up(event.key)
            return

        if event.type == pygame.MOUSEBUTTONDOWN:
            if (event.button == 1 and self.state == NAME_ENTRY
                    and self.virtual_keyboard.click(
                        event.pos, self._vk_origin())):
                self.sounds.play_gather_fuel()
                self._confirm_highscores(self.virtual_keyboard.name)
            return

        if event.type != pygame.KEYDOWN:
            return

        self.input.key_down(event.key)

        if event.key == pygame.K_3:
            self.muted = not self.muted
            self.background_music.set_muted(self.muted)
            return

        if self.state == MENU:
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self.start_countdown()
            elif event.key == pygame.K_1:
                self._highscores_return_state = MENU
                self.state = HIGHSCORES
                self.state_time = 0.0

        elif self.state == PLAYING:
            if event.key == pygame.K_RIGHT:
                self.player.switch_right()
                self.sounds.play_passing()
            elif event.key == pygame.K_LEFT:
                self.player.switch_left()
                self.sounds.play_passing()
            elif event.key == pygame.K_SPACE:
                # Cannot jump while shield is active (no penalty either).
                # Jump costs no fuel; applies increasing point penalty
                # (1st -10, 2nd -20, 3rd -30... score never goes below 0).
                if (self.shield_time_left <= 0
                        and self.player.can_jump
                        and self.player.start_jump(
                            duration=self._jump_duration_for_player()
                        )):
                    self.score.apply_jump_penalty()
                    self.sounds.play_jump()
            elif event.key in (pygame.K_2, pygame.K_ESCAPE):
                self.state = PAUSED
                self.state_time = 0.0

        elif self.state == PAUSED:
            if event.key in (pygame.K_2, pygame.K_ESCAPE, pygame.K_RETURN):
                self.state = PLAYING
                self.state_time = 0.0
            elif event.key == pygame.K_q:
                self.to_menu()

        elif self.state == NAME_ENTRY:
            vk = self.virtual_keyboard
            if event.key == pygame.K_LEFT:
                vk.move(-1, 0)
            elif event.key == pygame.K_RIGHT:
                vk.move(1, 0)
            elif event.key == pygame.K_UP:
                vk.move(0, -1)
            elif event.key == pygame.K_DOWN:
                vk.move(0, 1)
            elif event.key == pygame.K_BACKSPACE:
                vk.backspace()
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                if vk.select():
                    self.sounds.play_gather_fuel()
                    self._confirm_highscores(vk.name)
                else:
                    self.sounds.play_passing()
            elif event.key == pygame.K_ESCAPE:
                # Skip name entry: record saved with default name.
                self._confirm_highscores(DEFAULT_NAME)

        elif self.state == HIGHSCORES:
            if event.key in (pygame.K_ESCAPE, pygame.K_q):
                self.state = self._highscores_return_state
                self.state_time = 0.0

        elif self.state == GAME_OVER:
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.start_countdown()
            elif event.key == pygame.K_ESCAPE:
                self.to_menu()

    # ------------------------------------------------------------------ #
    # Update
    # ------------------------------------------------------------------ #
    def _world_speed(self, dt=1/60):
        """Pixels per frame based on difficulty and held keys, with smooth acceleration."""
        if self.play_time < 120:
            difficulty = min(4, int(self.play_time // 30))
        else:
            difficulty = min(11, 4 + int((self.play_time - 120) // 45))
        target_speed = 9 + difficulty  # base speed 9..20
        if self.input.is_pressed(pygame.K_UP):
            target_speed += 8
        target_speed = min(20, target_speed)  # cap at 20
        
        # Smooth acceleration/deceleration
        speed_diff = target_speed - self._current_speed
        self._current_speed += speed_diff * self.SPEED_ACCEL * dt
        return min(20, max(0, self._current_speed))

    def _rival_closing_speed_px_per_sec(self):
        """Rival approach speed towards player (px/s, sprite speed).

        Uses dt=0 so the smoothed speed is read without advancing it
        (the main update() call is responsible for advancing).
        """
        effective_speed = self._world_speed(0) * ROAD_SCROLL_FACTOR
        return max(1.0, effective_speed - 2.0) * 60.0

    def _jump_duration_for_player(self):
        """Air time needed to fully clear the nearest rival ahead.

        If a rival is in the same horizontal range and within JUMP_TARGET_GAP_PX
        ahead, compute the distance the rival's front must travel to pass the
        player's rear (plus margin), divided by closing speed. Otherwise use
        default 0.9 s. Clamped to 0.9..6.0 s.
        """
        player = self.player
        target = None
        for rival in self.rivals:
            if rival.rect.right <= player.rect.left or rival.rect.left >= player.rect.right:
                continue
            if rival.rect.bottom > player.rect.bottom:
                continue  # already fully passed
            gap = player.rect.top - rival.rect.bottom
            if gap > JUMP_TARGET_GAP_PX:
                continue
            if target is None or rival.rect.bottom > target.rect.bottom:
                target = rival

        if target is None:
            return PlayerCar.JUMP_DURATION

        closing_speed = self._rival_closing_speed_px_per_sec()
        if closing_speed <= 0:
            return PlayerCar.JUMP_DURATION
        needed_px = (
            player.rect.bottom - target.rect.top + JUMP_CLEAR_MARGIN_PX
        )
        duration = needed_px / closing_speed
        return max(
            PlayerCar.JUMP_DURATION,
            min(PlayerCar.MAX_JUMP_DURATION, duration),
        )

    def update(self, dt):
        self.state_time += dt

        if self.state == COUNTDOWN:
            if self.state_time >= COUNTDOWN_DURATION:
                self.state = PLAYING
                self.state_time = 0.0
                self.play_time = 0.0
            return

        if self.state != PLAYING:
            return

        self.play_time += dt
        # Road scroll factor applied so ground scrolls slower than logical speed.
        world_speed = self._world_speed(dt) * ROAD_SCROLL_FACTOR
        dist_px = world_speed * dt * 60  # pixels travelled this frame

        self.all_lines.update(speed=dist_px)
        self.decor.update(speed=dist_px, group=self.decor)
        self.signs.update(speed=dist_px)
        for sign in list(self.signs):
            if sign.rect.top > SCREEN_HEIGHT + 20:
                self.signs.remove(sign)
        # Rivals flow a bit slower than the road (they approach the player).
        self.rivals.update(speed=max(1.0, dist_px - 2 * dt * 60))
        for rival in list(self.rivals):
            if rival.rect.top >= 800:
                self.rivals.remove(rival)
        self._ensure_rival_rows()
        self.fuels.update(speed=dist_px)
        self.shields.update(speed=dist_px)
        self.player.update(dt=dt)
        self.fuel_bar.update(dt=dt, world_speed=world_speed)
        self.score.update(dist_px)

        # Shield timer countdown; capture jump-ready transition.
        if self.shield_time_left > 0:
            self.shield_time_left = max(0.0, self.shield_time_left - dt)
        jump_ready = self.player.can_jump
        if jump_ready and not self._jump_was_ready:
            self.jump_ready_pulse = 0.35
        self._jump_was_ready = jump_ready
        if self.jump_ready_pulse > 0:
            self.jump_ready_pulse = max(0.0, self.jump_ready_pulse - dt)

        # Spawn km signs as distance thresholds are crossed.
        while self.score.distance_m >= self.next_sign_m:
            self.signs.add(
                RoadSign(f"{self.next_sign_m} m", SCREEN_WIDTH - 58, -40)
            )
            self.next_sign_m += SIGN_INTERVAL_M

        # Rival pass points (+25)
        for rival in self.rivals:
            if (not rival.passed
                    and rival.rect.centery > self.player.rect.centery):
                rival.passed = True
                self.score.add_rival_pass(RIVAL_PASS_POINTS)
                self.sounds.play_passing()

        # Collision (jumping passes over rivals).
        # If shield is active, it breaks instead of game over; hitting rivals removed.
        if not self.player.is_airborne:
            hits = pygame.sprite.spritecollide(
                self.player, self.rivals, False, _hitbox_collide
            )
            if hits:
                self.sounds.play_hit()
                if self.shield_time_left > 0:
                    self.shield_time_left = 0.0
                    for rival in hits:
                        self.rivals.remove(rival)
                else:
                    self.trigger_game_over("Hit a rival!")
                    return

        # Fuel and shield pickup (not collected while airborne)
        if not self.player.is_airborne:
            hits = pygame.sprite.spritecollide(self.player, self.fuels, False)
            if hits:
                for fuel in hits:
                    self.fuel_bar.add(fuel.amount)
                    fuel.gathered()
                self.sounds.play_gather_fuel()

            shield_hits = pygame.sprite.spritecollide(
                self.player, self.shields, False
            )
            if shield_hits:
                self.shield_time_left = SHIELD_DURATION
                for shield in shield_hits:
                    shield.gathered()
                self.sounds.play_gather_fuel()

        if self.fuel_bar.is_empty:
            self.trigger_game_over("Fuel empty!")

    def _countdown_text(self):
        remaining = COUNTDOWN_DURATION - self.state_time
        if remaining > 2.4:
            return "3"
        if remaining > 1.6:
            return "2"
        if remaining > 0.8:
            return "1"
        if remaining > 0:
            return "GO!"
        return ""

    # ------------------------------------------------------------------ #
    # Draw
    # ------------------------------------------------------------------ #
    def draw(self):
        self.renderer.draw_world()

        if self.state == PLAYING:
            self.renderer.draw_hud()
        elif self.state == COUNTDOWN:
            self.renderer.draw_hud()
            text = self._countdown_text()
            if text:
                self.renderer.draw_countdown(text)
        elif self.state == MENU:
            self.renderer.draw_menu()
        elif self.state == PAUSED:
            self.screen.blit(self.overlay, (0, 0))
            self.renderer.draw_text("PAUSED", self.renderer.font_title, WHITE,
                                    (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 40))
            self.renderer.draw_text("Resume: 2 / ESC  or  Menu: Q",
                                    self.renderer.font_medium, WHITE,
                                    (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 20))
        elif self.state == GAME_OVER:
            self.screen.blit(self.overlay, (0, 0))
            self.renderer.draw_text("GAME OVER", self.renderer.font_title, RED,
                                    (SCREEN_WIDTH // 2, 200))
            self.renderer.draw_text(self.game_over_reason, self.renderer.font_large, WHITE,
                                    (SCREEN_WIDTH // 2, 270))
            self.renderer.draw_text(f"Score: {self.score.score}",
                                    self.renderer.font_large, WHITE, (SCREEN_WIDTH // 2, 330))
            self.renderer.draw_text(f"Best: {self._best_score()}",
                                    self.renderer.font_medium, GOLD,
                                    (SCREEN_WIDTH // 2, 380))
            minutes = int(self.play_time // 60)
            seconds = int(self.play_time % 60)
            distance_m = self.score.distance_m
            self.renderer.draw_text(
                f"Distance: {distance_m} m    Time: {minutes:02d}:{seconds:02d}",
                self.renderer.font_medium, WHITE, (SCREEN_WIDTH // 2, 422))
            self.renderer.draw_text(
                f"Opponents Passed: {self.score.rivals_passed}    Jumps: {self.score.jump_count}",
                self.renderer.font_medium, WHITE, (SCREEN_WIDTH // 2, 458))
            if self._just_broken:
                labels = ", ".join(HIGHSCORE_LABELS[c] for c in self._just_broken)
                self.renderer.draw_text(f"NEW RECORDS: {labels}!",
                                        self.renderer.font_medium, GOLD,
                                        (SCREEN_WIDTH // 2, 495))
            self.renderer.draw_text("Retry: ENTER   Menu: ESC",
                                    self.renderer.font_medium, WHITE,
                                    (SCREEN_WIDTH // 2, 535))
        elif self.state == NAME_ENTRY:
            self.renderer.draw_name_entry()
        elif self.state == HIGHSCORES:
            self.renderer.draw_highscores()

        pygame.display.flip()


def main():
    game = Game()
    while game.running:
        dt = min(game.clock.tick(FPS) / 1000.0, 0.05)

        for event in pygame.event.get():
            game.handle_event(event)

        game.update(dt)
        game.draw()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
