"""Central configuration constants for Top Car Race."""
from pathlib import Path

# Screen
GAME_TITLE = "Top Car Race 1.2"
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60

# Colors
WHITE = (255, 255, 255)
RED = (250, 60, 60)
GOLD = (255, 215, 0)
DARK_OVERLAY = (0, 0, 0, 165)
DIM = (160, 160, 160)
LABEL_COLOR = (35, 35, 35)

# Gameplay
COUNTDOWN_DURATION = 3         # one second per number
GO_DURATION = 0.65             # "GO!" stays visible as driving starts
START_PROTECTION_DURATION = 3.0
SHIELD_DURATION = 6.0          # seconds (or first hit)
RIVAL_PASS_POINTS = 25
ROAD_SCROLL_FACTOR = 0.65
WING_GAP_ABOVE_FUEL_BAR = 6
JUMP_TARGET_GAP_PX = 90
JUMP_CLEAR_MARGIN_PX = 30
SIGN_INTERVAL_M = 1000         # km sign interval (meters)
ROAD_LEFT = 100
ROAD_RIGHT = 700

# Car
JUMP_DURATION = 0.9
MAX_JUMP_DURATION = 6.0
JUMP_COOLDOWN = 1.0
COOLDOWN_STEP = 0.1
MAX_BASE_COOLDOWN = 5.0
MOVE_SPEED = 14
MAX_TILT = 12
BODY_X_NORMAL = (7, 72)
BODY_X_JUMP = (9, 91)
BODY_X_WHITE = (6, 73)

# Fuel
MAX_FUEL = 500.0
FUEL_BAR_HEIGHT = 280
BASE_DRAIN_PER_SEC = 6.0
BOOST_FUEL_EXTRA = 0.15        # +15% on top of speed-based consumption
FUEL_BAR_WIDTH = 24

# Lightning pickups and boost. Drain rates are units per second of play.
MAX_POWER = 100.0
POWER_PER_BOLT = 35.0
POWER_IDLE_DRAIN = 3.5
POWER_BOOST_DRAIN = 20.0
POWER_SPEED_BONUS = 8.0
POWER_SPACING = (1550, 1950)  # pixels of road between pickups

# Lane
LANES = (160, 280, 400, 520, 640)
ROW_SIZE_WEIGHTS = ((1, 70), (2, 20), (3, 5), (4, 4), (5, 1))
ROW_GAP_MIN = 360
ROW_GAP_MAX = 460

# Cruising speed rises continuously after launch protection ends.
START_SPEED = 9.0
MAX_CRUISE_SPEED = 20.0
CRUISE_ACCELERATION = 0.04  # one speed unit per 25 seconds of driving
SPEED_PER_SIGN = 0.6       # extra cruising speed at each distance marker
SPEED_ACCEL = 5.0   # response rate per second when approaching the target speed

# Sound effect volumes (0.0 .. 1.0); countdown is intentionally quieter
SFX_DEFAULT_VOLUME = 0.7
SFX_VOLUMES = {
    "countdown": 0.35,   # too loud by default; lower it
    "jumping": 0.7,
    "passing": 0.7,
    "hit_rival": 0.8,
    "gather_fuel": 0.7,
    "game_over": 0.8,
}

# UI Font sizes
FONT_TITLE_SIZE = 54
FONT_LARGE_SIZE = 36
FONT_MEDIUM_SIZE = 24
FONT_SMALL_SIZE = 18
FONT_TINY_SIZE = 14

# Asset paths
BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
