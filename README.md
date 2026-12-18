# Top Car Race 1.1

A lane-based 2D arcade car racing game built with Pygame: dodge rival cars, jump over traffic, collect fuel and shields, and drive as far as you can before your fuel runs out!

## Installation

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Running the Game

```bash
python3 main.py
```

## Game Cover Art

The game artwork is displayed below (16:9 aspect ratio):

![Top Car Race 1.1](assets/images/cover.png)

## Controls

| Key | Action |
|---|---|
| `←` / `→` | Switch lanes |
| `↑` (hold) | Accelerate (consumes fuel faster) |
| `SPACE` | Jump over rival cars (costs no fuel; applies an increasing score penalty: -10, -20, -30..., score never drops below 0). Disabled while Shield is active |
| `2` / `ESC` | Pause / Resume |
| `3` | Toggle music mute |
| `ENTER` | Start / Restart game |
| `1` (on Main Menu) | View High Scores / Records (Score, Distance, Duration, Opponents Passed) |
| Virtual Keyboard (on New Record) | 6-character name entry using uppercase letters (A-Z + Ç, Ğ, İ, Ö, Ş, Ü), digits (0-9), and basic symbols; navigate with arrow keys + `ENTER`/`SPACE` or mouse click; `ESC` skips with default name (`PLAYER`) |
| `Q` | Return to Main Menu from Pause or Records screen |

## Features

- **Smooth Gameplay & Physics:** `dt`-based timing, smooth lane switching with car tilt animation, and dynamic jump shadow
- **Smart Jump System:** Default 0.9s air time; extends dynamically (up to 6.0s) to safely clear a rival car directly ahead; progressive cooldown indicator via the wing icon above the fuel bar
- **Shield Power-up:** Protects against one collision or lasts for 6 seconds (blinks during the final second)
- **Procedural Road & Decor:** Scrolling asphalt texture, lane lines, roadside decorations (trees, pines, bushes, rocks), and distance signs every 1,000 meters
- **Persistent Records:** Tracks Highest Score, Longest Distance, Longest Duration, and Most Opponents in `highscore.json`
- **Audio Management:** Background music and non-overlapping sound effects with mute toggle

## Project Structure

```
main.py              # Game loop, state machine (Menu / Countdown / Playing / Paused / Game Over / Name Entry / Records)
renderer.py          # Rendering logic (world, HUD, menus, overlays)
config.py            # Centralized constants and settings
assets_manager.py    # Cached image, sound, and font loading
input_manager.py     # Keyboard input state management
car.py               # PlayerCar and RivalCar sprites with pixel-mask collision
fuel.py              # FuelBar HUD and Fuel pickup sprites
shield.py            # ShieldPickup power-up
wing_indicator.py    # Jump readiness wing indicator
lane.py              # Scrolling lane divider lines
background.py        # Procedural grass & asphalt tile generator
decor.py             # Roadside decorations and km distance signs
check_point.py       # ScoreCounter (distance & rival pass points)
highscore.py         # Persistent records manager (highscore.json)
virtual_keyboard.py  # On-screen keyboard grid for record name entry
sounds.py            # BackgroundMusic and SoundEffects
utils.py             # Legacy helper wrappers
images/              # Game cover art (16:9 PNG)
assets/              # Sprites and audio files
```
