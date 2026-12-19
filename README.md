# ✈️ BOTYARA PLANE

🌍 English | [Русский](README.ru.md)

A big, loud, pixel-perfect Flappy-Bird-style game written in **Python + pygame** — only
instead of a bird you fly a tiny biplane through five rotating biomes, grab stars, buy
new planes in the hangar and chase medals.

![Main menu](docs/screenshots/01_menu.png)

---

## 🚀 Quick start

```bash
pip install pygame-ce     # or: pip install pygame
python main.py
```

Python 3.10+ is required. No other dependencies — NumPy is used **if** it happens to be
installed (it only speeds up the music generator), and everything else ships in the repo.

### Version 0.1.1
* Kenney foliage decor now shifts with each biome and is purely visual (no collisions).
* The How to Fly menu shows Kenney keyboard prompts; clouds are now clean, antialiased puffs.
* Crashes, near-perfect moments and slow-motion recovery can trigger three-second emotes
  (styles 1, 2 or 5). Perfect passes also roll between PERFECT, EXCELLENT and BRILLIANT.

---

## 🎮 Controls

| Action | Keys |
| --- | --- |
| Flap | `SPACE` · `W` · `↑` · left mouse button |
| Pause / resume | `ESC` · `P` |
| Navigate menus | `↑` `↓` `←` `→` · `W` `A` `S` `D` · `TAB` · mouse · mouse wheel |
| Confirm / back | `ENTER` · `SPACE` / `ESC` |
| Switch settings tabs | `TAB` / `SHIFT`+`TAB` |
| Fullscreen | `F11` · `ALT`+`ENTER` |
| Mute everything | `M` |

---

## What's in the box

### Flight
* **Five biomes** — Green Hills → Dusty Canyon → Snow Fields → Ice Peaks → Grey Rocks.
  They rotate every 8 rocks, each with its own ground tiles, rock sprites, sky tint,
  HUD accent and star colour.
* **Three difficulties** — easy / normal / hard change the gap size, scroll speed and how
  fast the world accelerates. Each keeps its own best score.
* **PERFECT passes** — thread the exact middle of a gap for a bonus point and a popup.
* **Three power-ups** — 🛡 shield (eats one crash), ⏳ hourglass (slows the world down),
  🧲 magnet (pulls every star towards you).
* **Stars** in bronze / silver / gold, spawned in clusters; they are the currency.
* **Medals** — bronze at 10 points, silver at 25, gold at 50, handed out on the
  game-over screen.

![Gameplay](docs/screenshots/11_playing.png)

### Around the flight
* **Main menu** with an animated backdrop, a live plane and a star/record badge.
* **Pause overlay** that freezes the world mid-air.
* **Settings** across four tabs: *Game* (language, difficulty, pixel font, particles,
  screen shake), *Audio* (master / music / SFX sliders, mute), *Video* (window size,
  fullscreen, pixel cursor, FPS) and *Data* (lifetime stats, reset progress).
* **Hangar** — four planes, bought with stars, each with a name and a description.
* **Records** — a top-scores table plus a lifetime flight log.
* **Awards** — 12 achievements with toast notifications when they pop.
* **How to fly** — the rules on one screen.
* **Full English + Russian localisation** (switch it in Settings → Game).
* **Progress is saved** to `~/.local/share/botyaraplane/` (override with
  `BOTYARAPLANE_DATA_DIR`).

| | |
| --- | --- |
| ![Hangar](docs/screenshots/06_hangar.png) | ![Records](docs/screenshots/07_records.png) |
| ![Awards](docs/screenshots/08_awards.png) | ![Settings](docs/screenshots/02_settings_game.png) |
| ![Pause](docs/screenshots/12_pause.png) | ![Game over](docs/screenshots/13_game_over.png) |

---

## Under the hood

```
main.py                  entry point
botyaraplane/
  app.py                 window, fixed-step loop, scene stack, 800×480 virtual canvas
  constants.py           palette, physics, difficulty tables, cursor-tile ids
  settings.py            persisted options
  profile.py             records, stars, unlocks, lifetime stats
  achievements.py        the 12 award rules
  i18n.py                EN/RU strings
  assets.py              lazy image / tile / font / sound cache
  text.py                pixel-font renderer (4 families × 4 roles, no antialiasing)
  audio.py, music.py     SFX dispatcher + a generated chiptune soundtrack
  ui/                    widgets, panels, the pixel cursor, toasts
  world/                 parallax background, ground, rocks, stars, power-ups,
                         particles, the plane itself, biome themes
  scenes/                menu, play, pause, settings, hangar, records, awards, how-to
tools/
  playtest.py            head-less autopilot that proves every difficulty is survivable
  screenshots.py         head-less renderer for the screenshots above
```

A few details worth calling out:

* **Everything renders to an 800×480 surface** and is scaled up with nearest-neighbour,
  so the pixels stay square at any window size.
* **Pixel-perfect collisions** use shrunken sprite masks, so clipping a rock edge with a
  wing tip is genuinely your fault.
* **Fair rock placement** — the first gap is always centred on the plane and consecutive
  gaps never jump further than one flap can cover.
* **No music files were shipped with the art packs**, so `music.py` synthesises the
  soundtracks at start-up (menu and randomly selected flight themes): square lead, pulse arpeggio, triangle bass and noise drums,
  rendered into a seamless loop (in a background thread when NumPy is missing).
* **The custom cursor** is drawn from the Kenney cursor pack and swaps between pointer,
  hand, grab and blocked states; the glyphs double as UI icons all over the interface.

### Dev tools

```bash
python tools/playtest.py 70     # autopilot: 3 difficulties × 3 seeds, must all survive
python tools/screenshots.py out # re-render every screen head-less
```

Both run with the dummy SDL drivers, so they work over SSH and in CI.

---

## 💛 Credits

**Art & sound effects — [Kenney](https://kenney.nl), all CC0:**
[Tappy Plane](https://kenney.nl/assets/tappy-plane) ·
[Cursor Pixel Pack](https://kenney.nl/assets/cursor-pixel-pack) ·
[Digital Audio](https://kenney.nl/assets/digital-audio) ·
[Foliage Pack](https://kenney.nl/assets/foliage-pack) ·
[Emotes](https://kenney.nl/assets/emotes) ·
[Input Prompts Pixel](https://kenney.nl/assets/input-prompts)

**Fonts** (all four are bundled in `assets/fonts/` with their licenses, all cover
Latin **and** Cyrillic):

| Font | Author | License | Used for |
| --- | --- | --- | --- |
| [Pixeloid Sans](https://ggbot.net/fonts/) | GGBotNet | OFL 1.1 | default UI & body text |
| [Departure Mono](https://departuremono.com) | Helena Zhang | OFL 1.1 | numeric / HUD accents |
| [monogram](https://datagoblin.itch.io/monogram) | Vinícius Menézio | CC0 | selectable alternate |
| [Born2bSporty V2](https://www.pentacom.jp/pentacom/bitfontmaker2/gallery/?id=383) | JapanYoshi | public domain | selectable alternate |

Code: MIT (see `LICENSE`).
