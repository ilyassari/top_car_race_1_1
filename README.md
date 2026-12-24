# TOP CAR RACE 2

![Top Car Race cover with a red sports car on the starting straight](assets/images/cover.png)

Dodge trucks, taxis and motorcycles across five lanes in this top-down arcade racer built with Pygame Community Edition. Every overtake earns points, and every crash costs health — three stars keep count. A jump can save your run, but each jump costs more than the last. Keep an eye on the fuel gauge and see how far you can go.

## What's new in 2.0

- Pick a **Classic** or **Sport** car in one of eight colors. Race on the original **Classic** track or try **Desert Run**, **Snow Pass** and **Night City**.
- Watch the driver walk to your car, open the door, buckle up and start the engine. The game generates the footsteps, door sounds and engine revs locally.
- Collect yellow lightning bolts to charge **POWER**, then press `↑` to boost through a gap.
- Save several players on one computer and compare their best runs on a shared leaderboard.
- Crashes cost health instead of ending the run. You start with six points — motorcycles take 1, cars 2 and trucks 4 — and three stars in the top-right corner show what's left. A shield soaks up 3 points of a crash.

| Driver entry | Boosting through Night City |
|:---:|:---:|
| ![A helmeted driver opening the red Classic car's door](docs/screenshots/driver-entry.png) | ![A blue Sport car boosting past a motorcycle in Night City](docs/screenshots/night-city.png) |

## Run from source

Open a terminal in the folder containing [main.py](main.py) and [requirements.txt](requirements.txt). The game was tested on Windows with Python 3.13 and on Linux/macOS with Python 3.11, using `pygame-ce==2.5.8`. These commands run Python directly from the virtual environment, so you can skip activation.

### Windows · PowerShell or Git Bash

```powershell
python -m venv .venv
./.venv/Scripts/python.exe -m pip install -r requirements.txt
./.venv/Scripts/python.exe main.py
```

### macOS or Linux

```bash
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
./.venv/bin/python main.py
```

After setup, use just the last command for your platform to play again.

## Your first race

1. Press any key or click the cover. Type a nickname of 1–6 characters, or use `←` and `→` to browse saved players. Press `Enter` to confirm.
2. Choose a map with the arrow keys and press `Enter`.
3. Use `←` and `→` to choose a car, then `↑` and `↓` to pick a color. Press `Enter` to reach the main menu. On either selection screen, `Esc` takes you back one step.
4. Start from the main menu with `Enter`, `←`, `↑`, `→` or `Space`. You can also click one of the driving keys on screen. During the driver animation, `Enter` or `Space` skips to the countdown and `Esc` returns to the menu.
5. Driving starts automatically at **GO!** Your car blinks for the first three seconds. During that time, you can steer and collect items, and crashes cost no health and don't use up a shield. After that, your car gradually accelerates. Each 1,000 m sign adds a little extra speed until you reach the cruising speed limit. You can still boost with POWER.

The game asks for all three choices once per launch. From the main menu, you can change the player with `Tab`, the car with `3` or the map with `4`. Retry keeps all three choices.

## Controls

| Where | Key | Action |
|---|---|---|
| Main menu | `1` | View records |
| Main menu and races | `2` | Toggle music. Sound effects stay on. |
| Main menu | `3` / `4` | Select car / select map |
| Main menu | `Tab` | Switch players |
| Garage | `←` `→` / `↑` `↓` | Change model / change color |
| Garage and maps | Arrow keys | Browse choices. You can also click a preview. |
| Garage and maps | `Enter` / `Esc` | Confirm / cancel |
| Race | `←` `→` | Switch lanes |
| Race | `↑` | Tap for a short boost or hold while POWER lasts |
| Race | `Space` | Jump when the wing above FUEL is ready |
| Race | `Esc` | Pause or resume |
| Pause and records | `Q` | Return to the main menu |
| Game over | `Enter` / `Esc` | Retry from the countdown / return to the menu |

## Scoring and pickups

You earn **10 points every 100 m** and **25 points per overtake**. The first jump costs 10 points, the second costs 20, and each jump after that costs 10 more. Your score never drops below zero.

- **Fuel cans** refill the left gauge. Running out of fuel ends the race.
- **Lightning bolts** add 35 POWER, up to 100. POWER drains by 3.5 units per second while cruising and 20 while boosting. Boosting also uses 15% more fuel at the same speed.
- **Shields** soak up 3 points of a crash, then break. They also expire after six seconds. You can't jump while a shield is active.

**Time your jumps.** A jump costs no extra fuel and normally lasts 0.9 seconds. It can extend to six seconds to clear traffic, and the cooldown gets longer with use. While airborne, you miss fuel cans, bolts and shields.

**Mind your health.** You start with six points, shown as three stars in the top-right corner of the race screen. A full star is two points and a half star is one. A motorcycle crash costs 1 point, a car 2 and a truck 4. A shield cuts 3 points off a crash before it breaks, and the race ends with **You crashed!** when the last point is gone. Your car's paint never shows the damage — only the stars do.

## Players and records

The game highlights the last player each time it opens. Start typing to add a new name. To remove a saved player, click **Delete** or press `Delete`, then confirm. Removing a player keeps their records intact.

The game stores names in `data/player.json` and saves the best score, distance, duration and overtake count in `data/highscore.json`. Both files stay local and are ignored by Git.

## Code guide

| Area | Files |
|---|---|
| Game loop and tuning | [main.py](main.py), [settings.py](settings.py) |
| Drawing and assets | [Renderer](game/renderer.py), [asset loader](game/assets.py), [images](assets/images), [sounds](assets/sounds) |
| Cars and tracks | [Garage](game/garage.py), [paint](game/paint.py), [maps](game/maps.py), [traffic and collisions](game/player.py) |
| Driver entry | [Animation](game/entry.py), [sound synthesis](game/entry_audio.py) |
| Pickups | [Fuel](game/fuel.py), [power](game/power.py), [shields](game/shield.py) |
| Players and scoring | [Player selection](game/nickname.py), [scoring](game/check_point.py), [records](game/highscore.py) |
