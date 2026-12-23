"""TOP CAR RACE 2 — Lane-based car game with Pygame.

Features:
- Driver entry and non-blocking 3-2-1 countdown
- Pause and resume (Esc), music toggle (2)
- Increasing difficulty over time, collect lightning and hold the up arrow to boost
- Smooth lane switching + tilt animation, jump shadow, cooldown-based jump
- Score: distance + rival pass points, Game Over statistics
- Choose a local nickname on each launch, switch player with Tab
- Records are saved automatically under the active nickname
- Procedural background, roadside decorations, km signs
- Shield power-up (6s or first hit)
- All timing dt-based (testable)
"""
import math
import random
import sys

import pygame

from settings import (
    GAME_TITLE, SCREEN_WIDTH, SCREEN_HEIGHT, FPS,
    COUNTDOWN_DURATION, GO_DURATION, START_PROTECTION_DURATION,
    SHIELD_DURATION, RIVAL_PASS_POINTS,
    ROAD_SCROLL_FACTOR, WING_GAP_ABOVE_FUEL_BAR,
    JUMP_TARGET_GAP_PX, JUMP_CLEAR_MARGIN_PX, SIGN_INTERVAL_M,
    LANES, WHITE, RED, GOLD, DARK_OVERLAY,
    START_SPEED, MAX_CRUISE_SPEED, CRUISE_ACCELERATION, SPEED_PER_SIGN,
    SPEED_ACCEL, SFX_DEFAULT_VOLUME, POWER_SPEED_BONUS, POWER_SPACING,
)
from game.maps import MapSelect, road_surface
from game.player import PlayerCar, RivalCar
from game.check_point import ScoreCounter
from game.decor import Decor, RoadSign
from game.entry import CUES, ENTRY_DURATION, DriverEntry
from game.entry_audio import EntryAudio
from game.fuel import Fuel, FuelBar
from game.power import BOOST_KEY, PowerBar, PowerPickup
from game.lane import create_lines
from game.highscore import HighScore
from game.shield import ShieldPickup
from game.sounds import BackgroundMusic, SoundEffects
from game.nickname import NicknameInput
from game.wing_indicator import make_wing_image
from game.assets import load_image, set_windows_app_id, window_icon
from game.input_manager import InputManager
from game.garage import Garage
from game.renderer import Renderer


# Game states
SPLASH = "splash"
MENU = "menu"
CAR_SELECT = "car_select"
MAP_SELECT = "map_select"
ENTRY = "entry"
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
    "rivals": "Most Overtakes",
}

BOOST_TAP_SECONDS = 0.15
START_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE,
              pygame.K_LEFT, pygame.K_UP, pygame.K_RIGHT)


def _hitbox_collide(player, rival):
    """Rival collision: shrunken hitboxes + body masks must overlap.

    Visual empty corners/mirrors don't count; only real body overlap.
    """
    return (player.hit_rect.colliderect(rival.hit_rect)
            and pygame.sprite.collide_mask(player, rival))


class Game:
    def __init__(self):
        set_windows_app_id()
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_icon(window_icon())
        pygame.display.set_caption(GAME_TITLE)
        pygame.key.stop_text_input()

        self.clock = pygame.time.Clock()
        self.running = True
        self.muted = False

        self.background_music = BackgroundMusic()
        self.sounds = SoundEffects(volume=SFX_DEFAULT_VOLUME)
        self.entry_audio = EntryAudio()
        self.entry = None

        self.map_index = 0
        self.map_selector = None
        self.keys_image = load_image("images/keys.png")
        self.paint_index = 0
        self.model_index = 0
        self.garage = None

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
        self.nickname = ""
        self.profile_saved = True
        self.nickname_input = NicknameInput(self.highscore.path.with_name("player.json"))
        self._highscores_return_state = MENU

        self.input = InputManager()

        # Only the first trip to the menu links player, map and car selection.
        self.initial_setup = True
        self.state = SPLASH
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
        self.background = road_surface(self.map_index)
        self._current_speed = START_SPEED
        self._boost_fraction = 0.0
        self.camera_y = 0.0
        self._boost_tap_left = 0.0
        self.all_lines = create_lines()

        # Classic uses separate props. Other maps have scenery on their road tiles.
        self.decor = pygame.sprite.Group()
        for i in range(12 if self.map_index == 0 else 0):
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
            rival_y = min(r.rect.centery for r in self.rivals) - random.randint(
                RivalCar.ROW_GAP_MIN, RivalCar.ROW_GAP_MAX
            )

        self.player = self._new_player()

        self.fuel_bar = FuelBar()
        self.power_bar = PowerBar(self.fuel_bar.rect)
        self.power_pickups = pygame.sprite.Group()
        self._next_bolt_px = 120.0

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
        self._jump_target = None

        self.score.reset()
        self.play_time = 0.0

    def _new_player(self):
        return PlayerCar(LANES[2], SCREEN_HEIGHT - 20, self.paint_index, self.model_index)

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
    def _start_entry(self):
        self.reset_world()
        self.input.reset()
        self.state = ENTRY
        self.state_time = 0.0
        self.entry = DriverEntry(self.player)
        self._entry_cue = 0

    def start_countdown(self):
        if self.state != ENTRY:
            self.reset_world()
        self.entry = None
        self.entry_audio.stop()
        self.state = COUNTDOWN
        self.state_time = 0.0
        self._countdown_step = 0
        self.input.reset()
        self.background_music.play()
        if self.muted:
            self.background_music.set_muted(True)
        self.sounds.play_countdown(self._countdown_step)

    @property
    def start_protected(self):
        return (self.state in (PLAYING, PAUSED)
                and self.play_time < START_PROTECTION_DURATION - 1e-9)

    def to_menu(self):
        self.entry = None
        self.entry_audio.stop()
        self.reset_world()
        self.state = MENU
        self.state_time = 0.0
        self.background_music.play()
        if self.muted:
            self.background_music.set_muted(True)

    def _resume(self):
        self.state = PLAYING
        self.state_time = 0.0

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

    def _open_name_entry(self):
        self.input.reset()
        self.nickname_input.reset(self.nickname)
        self.state = NAME_ENTRY
        self.state_time = 0.0
        pygame.key.start_text_input()

    def _handle_name_entry(self, event):
        entry = self.nickname_input
        action = entry.handle_event(event)
        if action is None:
            return
        if action == "remove":
            removed = entry.selected
            if entry.remove_selected(self.nickname) and self.nickname == removed:
                self.nickname = ""
            return
        if action != "back":
            if action == "new" and not entry.can_submit:
                return
            self.nickname = entry.name.strip() if action == "new" else entry.selected
            self.profile_saved = entry.save(self.nickname)
            self.sounds.play_gather_fuel()
        pygame.key.stop_text_input()
        self.input.reset()
        if not self.nickname:
            self.running = False
            return
        if self.initial_setup:
            self._open_maps()
            return
        self.state = MENU
        self.state_time = 0.0

    def trigger_game_over(self, reason):
        if self.state != PLAYING:
            return
        self.state_time = 0.0
        self.game_over_reason = reason
        self.entry_audio.stop()
        self.background_music.stop()
        self.sounds.play_game_over()

        values = self._run_values()
        new_records = self.highscore.evaluate(values)
        if new_records:
            self.highscore.save(self.nickname, values, new_records)
        self.state = GAME_OVER

    # ------------------------------------------------------------------ #
    # Input handling
    # ------------------------------------------------------------------ #
    def _menu_click(self, pos):
        if self.renderer.profile_button.collidepoint(pos):
            self._open_name_entry()
        elif self.renderer.car_button.collidepoint(pos):
            self._open_garage()
        elif self.renderer.start_hit(pos):
            self._start_entry()
        elif self.renderer.records_button.collidepoint(pos):
            self._show_records()
        elif self.renderer.music_button.collidepoint(pos):
            self._toggle_music()
        elif self.renderer.map_button.collidepoint(pos):
            self._open_maps()

    def _open_maps(self):
        self.map_selector = MapSelect(self.map_index, self.player.normal_image)
        self.state = MAP_SELECT
        self.state_time = 0.0

    def _close_maps(self, confirm):
        if confirm and self.map_selector.index != self.map_index:
            self.map_index = self.map_selector.index
            self.reset_world()
        self.map_selector = None
        if self.initial_setup:
            if confirm:
                self._open_garage()
            else:
                # The saved name stays highlighted until the player confirms it again.
                self.nickname = ""
                self._open_name_entry()
            return
        self.state = MENU
        self.state_time = 0.0

    def _open_garage(self):
        self.garage = Garage(self.model_index, self.paint_index)
        self.state = CAR_SELECT
        self.state_time = 0.0

    def _close_garage(self, confirm):
        garage = self.garage
        self.garage = None
        if confirm:
            self.model_index = garage.model
            self.paint_index = garage.paint
            self.player = self._new_player()
            self.initial_setup = False
        elif self.initial_setup:
            self._open_maps()
            return
        self.state = MENU
        self.state_time = 0.0

    def _show_records(self):
        self._highscores_return_state = MENU
        self.state = HIGHSCORES
        self.state_time = 0.0

    def _toggle_music(self):
        self.muted = not self.muted
        self.background_music.set_muted(self.muted)

    def handle_event(self, event):
        if event.type == pygame.QUIT:
            self.running = False
            return

        if self.state == SPLASH:
            if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN, pygame.JOYBUTTONDOWN):
                self._open_name_entry()
            return  # The first press only dismisses the cover.

        if event.type == pygame.WINDOWFOCUSLOST:
            self.input.reset()
            self._boost_tap_left = 0.0
            return

        # In the garage the up arrow still selects a paint color.
        if (self.state in (COUNTDOWN, PLAYING, PAUSED)
                and event.type in (pygame.KEYDOWN, pygame.KEYUP)
                and (event.key == BOOST_KEY
                     or getattr(event, "scancode", None) == pygame.KSCAN_UP)):
            # A quick tap can deliver both events before the next physics step.
            down = event.type == pygame.KEYDOWN
            if (down and self.state == PLAYING and self.power_bar.amount > 0
                    and not self.input.is_pressed(BOOST_KEY)):
                self._boost_tap_left = BOOST_TAP_SECONDS
            self.input.set_key_state(BOOST_KEY, down)
            return

        if event.type == pygame.KEYUP:
            self.input.key_up(event.key)
            return

        if self.state == NAME_ENTRY:
            self._handle_name_entry(event)
            return

        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1 and self.state == MENU:
                self._menu_click(event.pos)
            elif event.button == 1 and self.state == PAUSED:
                if self.renderer.resume_button.collidepoint(event.pos):
                    self._resume()
                elif self.renderer.pause_menu_button.collidepoint(event.pos):
                    self.to_menu()
            elif event.button == 1 and self.state == GAME_OVER:
                if self.renderer.retry_button.collidepoint(event.pos):
                    self.start_countdown()
                elif self.renderer.menu_button.collidepoint(event.pos):
                    self.to_menu()
            elif event.button == 1 and self.state in (CAR_SELECT, MAP_SELECT):
                panel = self.garage if self.state == CAR_SELECT else self.map_selector
                close = self._close_garage if self.state == CAR_SELECT else self._close_maps
                if panel.CONFIRM.collidepoint(event.pos):
                    close(confirm=True)
                elif panel.BACK.collidepoint(event.pos):
                    close(confirm=False)
                else:
                    panel.pick(event.pos)
            return

        if event.type != pygame.KEYDOWN:
            return

        self.input.key_down(event.key)

        if event.key in (pygame.K_2, pygame.K_KP2):
            self._toggle_music()
            return

        if self.state == MENU:
            if event.key == pygame.K_TAB:
                self._open_name_entry()
            elif event.key in (pygame.K_3, pygame.K_KP3):
                self._open_garage()
            elif event.key in (pygame.K_4, pygame.K_KP4):
                self._open_maps()
            elif event.key in START_KEYS:
                self._start_entry()
            elif event.key in (pygame.K_1, pygame.K_KP1):
                self._show_records()

        elif self.state == ENTRY:
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self.start_countdown()
            elif event.key == pygame.K_ESCAPE:
                self.to_menu()

        elif self.state in (CAR_SELECT, MAP_SELECT):
            panel = self.garage if self.state == CAR_SELECT else self.map_selector
            close = self._close_garage if self.state == CAR_SELECT else self._close_maps
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                close(confirm=True)
            elif event.key in (pygame.K_ESCAPE, pygame.K_q):
                close(confirm=False)
            else:
                panel.move(event.key)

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
            elif event.key == pygame.K_ESCAPE:
                self.entry_audio.stop()
                self._boost_tap_left = 0.0
                self.state = PAUSED
                self.state_time = 0.0

        elif self.state == PAUSED:
            if event.key == pygame.K_ESCAPE:
                self._resume()
            elif event.key == pygame.K_q:
                self.to_menu()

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
        """Advance power and speed only during active play."""
        if dt <= 0:
            return self._current_speed
        elapsed = max(0.0, self.play_time - START_PROTECTION_DURATION)
        passed_signs = self.score.distance_m // SIGN_INTERVAL_M
        cruise = min(
            MAX_CRUISE_SPEED,
            START_SPEED + elapsed * CRUISE_ACCELERATION + passed_signs * SPEED_PER_SIGN,
        )
        # Also sample the up arrow if it was held before the race.
        held = self.input.is_pressed(BOOST_KEY) or (
            pygame.key.get_focused() and pygame.key.get_pressed()[BOOST_KEY]
        )
        boost = self.power_bar.update(dt, held or self._boost_tap_left > 1e-9)
        self._boost_fraction = boost
        self._boost_tap_left = max(0.0, self._boost_tap_left - dt) if self.power_bar.amount else 0.0
        # Only cruising is capped. POWER still adds speed in long races.
        target_speed = cruise + POWER_SPEED_BONUS * boost
        accel = SPEED_ACCEL * (2 if boost else 1)
        self._current_speed += (target_speed - self._current_speed) * min(1.0, accel * dt)
        return self._current_speed

    def _update_bolts(self, dist_px, world_speed):
        self.power_pickups.update(dist_px)
        self._next_bolt_px -= dist_px
        if self._next_bolt_px <= 0:
            bolt = PowerPickup.spawn(self.player, self.rivals, self.fuels,
                                     self.shields, world_speed)
            if bolt is None:
                # All lanes are blocked. Wait for a gap rather than hiding a bolt.
                self._next_bolt_px = 90
            else:
                self.power_pickups.add(bolt)
                self._next_bolt_px = random.randint(*POWER_SPACING)

    def _rival_closing_speed_px_per_sec(self):
        """Read the current closing speed without spending any power."""
        effective_speed = self._current_speed * ROAD_SCROLL_FACTOR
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

        self._jump_target = target
        if target is None:
            return PlayerCar.JUMP_DURATION

        return max(PlayerCar.JUMP_DURATION,
                   min(PlayerCar.MAX_JUMP_DURATION, self._time_to_clear(target)))

    def _time_to_clear(self, rival):
        needed_px = self.player.rect.bottom - rival.rect.top + JUMP_CLEAR_MARGIN_PX
        return needed_px / self._rival_closing_speed_px_per_sec()

    def update(self, dt):
        self.state_time += dt

        if self.state == ENTRY:
            while self._entry_cue < len(CUES):
                at, sound = CUES[self._entry_cue]
                if self.state_time + 1e-9 < at:
                    break
                self.entry_audio.play(sound)
                self._entry_cue += 1
            if self.state_time + 1e-9 < ENTRY_DURATION:
                return
            extra = max(0., self.state_time - ENTRY_DURATION)
            self.start_countdown()
            self.state_time = extra

        if self.state == COUNTDOWN:
            step = min(COUNTDOWN_DURATION, int(self.state_time + 1e-9))
            if step != self._countdown_step:
                self._countdown_step = step
                self.sounds.play_countdown(step)
            if step < COUNTDOWN_DURATION:
                return
            # Start driving on the GO beat, keeping any fraction of the frame left.
            self.state = PLAYING
            self.entry_audio.play("rev")
            dt = max(0.0, self.state_time - COUNTDOWN_DURATION)
            self.state_time = dt
            if dt < 1e-9:
                return

        if self.state != PLAYING:
            return

        self.play_time += dt
        # Road scroll factor applied so ground scrolls slower than logical speed.
        previous_speed = self._current_speed
        world_speed = self._world_speed(dt) * ROAD_SCROLL_FACTOR
        dist_px = world_speed * dt * 60  # pixels travelled this frame
        # Show the jets below the bumper without moving any collision rectangles.
        camera_target = 38 if self.power_bar.boosting else 0
        self.camera_y += (camera_target - self.camera_y) * min(1.0, dt * 9)

        # If boost ends in midair, finish clearing the original jump target.
        if (self._current_speed < previous_speed and self.player.is_airborne
                and self._jump_target is not None and self._jump_target in self.rivals):
            self.player.ensure_airtime(self._time_to_clear(self._jump_target))

        self.all_lines.update(speed=dist_px)
        self.decor.update(speed=dist_px, group=self.decor)
        self.signs.update(speed=dist_px)
        for sign in list(self.signs):
            if sign.rect.bottom >= self.power_bar.rect.top - 36:
                self.signs.remove(sign)
        # Rivals flow a bit slower than the road (they approach the player).
        self.rivals.update(speed=max(1.0, dist_px - 2 * dt * 60))
        for rival in list(self.rivals):
            if rival.rect.top >= 800:
                self.rivals.remove(rival)
        self._ensure_rival_rows()
        self.fuels.update(speed=dist_px,
                          blockers=(self.shields, self.power_pickups))
        self.shields.update(speed=dist_px,
                            blockers=(self.fuels, self.power_pickups))
        self._update_bolts(dist_px, world_speed)
        self.player.update(dt=dt)
        self.fuel_bar.update(dt, world_speed, self._boost_fraction)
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
            if hits and self.start_protected:
                # Clear every contact without using up the collectible shield.
                self.rivals.remove(*hits)
            elif hits:
                self.sounds.play_hit()
                # Hasar değerlerini topla (motorsiklet 1, otomobil 2, tır 4)
                total_damage = sum(getattr(r, "damage_value", 2) for r in hits)
                shield_active = self.shield_time_left > 0
                remaining = self.player.apply_damage(total_damage, shield_active=shield_active)
                if shield_active:
                    self.shield_time_left = 0.0
                    for rival in hits:
                        self.rivals.remove(rival)
                else:
                    for rival in hits:
                        self.rivals.remove(rival)
                if remaining <= 0:
                    self.trigger_game_over("You crashed!")
                    return

        # Pickups are collected only on the ground.
        if not self.player.is_airborne:
            bolts = pygame.sprite.spritecollide(
                self.player, self.power_pickups, True, pygame.sprite.collide_mask
            )
            for _ in bolts:
                self.power_bar.collect()
                self.sounds.play_gather_fuel()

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
        if self.state == COUNTDOWN:
            return str(COUNTDOWN_DURATION - self._countdown_step)
        if self.state == PLAYING and self.play_time < GO_DURATION:
            return "GO!"
        return ""

    # ------------------------------------------------------------------ #
    # Draw
    # ------------------------------------------------------------------ #
    def draw(self):
        if self.state == SPLASH:
            self.renderer.draw_splash()
            pygame.display.flip()
            return
        self.renderer.draw_world(
            track_only=self.state in (CAR_SELECT, MAP_SELECT, NAME_ENTRY, ENTRY),
            show_boost=self.state in (PLAYING, PAUSED) and self.power_bar.boosting,
        )

        if self.state == MENU:
            self.renderer.draw_menu()
        elif self.state == CAR_SELECT:
            self.garage.draw(self.renderer)
        elif self.state == MAP_SELECT:
            self.map_selector.draw(self.renderer)
        elif self.state == ENTRY:
            self.renderer.draw_player_shadow(self.player.rect)
            self.entry.draw(self.screen, self.player, self.state_time)
        elif self.state in (COUNTDOWN, PLAYING):
            self.renderer.draw_hud()
            self.renderer.draw_damage_hud(self.player.damage)
            text = self._countdown_text()
            if text:
                self.renderer.draw_countdown(text)
        elif self.state == PAUSED:
            self.screen.blit(self.overlay, (0, 0))
            self.renderer.draw_pause()
        elif self.state == GAME_OVER:
            self.screen.blit(self.overlay, (0, 0))
            self.renderer.draw_race_stats()
            self.renderer.draw_text("GAME OVER", self.renderer.font_title, RED,
                                    (SCREEN_WIDTH // 2, 200))
            self.renderer.draw_text(self.game_over_reason, self.renderer.font_large, WHITE,
                                    (SCREEN_WIDTH // 2, 270))
            self.renderer.draw_text(f"Score: {self.score.score}",
                                    self.renderer.font_large, WHITE, (SCREEN_WIDTH // 2, 330))
            self.renderer.draw_text(f"Best: {self._best_score()}",
                                    self.renderer.font_medium, GOLD,
                                    (SCREEN_WIDTH // 2, 380))
            if not self.highscore.last_save_ok:
                self.renderer.draw_text("Could not save records to disk", self.renderer.font_small,
                                        GOLD, (SCREEN_WIDTH // 2, 583))
            self.renderer.draw_game_over_buttons()
        elif self.state == NAME_ENTRY:
            self.renderer.draw_name_entry()
        elif self.state == HIGHSCORES:
            self.renderer.draw_highscores()

        if self.muted:
            self.renderer.draw_mute()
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
