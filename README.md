# ✈️ BOTYARA PLANE

🌍 English | [Русский](README.ru.md)

A big, loud, pixel-perfect Flappy-Bird-style game written in **Python + pygame-ce** — only
instead of a bird you fly a tiny biplane through five rotating biomes, grab stars, buy
new planes in the hangar and chase medals.

![Main menu](docs/screenshots/01_menu.png)

---

## 🚀 Quick start

```bash
python -m pip install .       # installs pygame-ce and bundles all assets
botyaraplane                  # console entry point
# or, directly from a source checkout:
python -m pip install pygame-ce
python main.py
```

Python 3.10+ is required. NumPy is optional and only speeds up the music generator;
the game itself uses `pygame-ce` and the assets shipped in this repository.

### Version 0.1.4
* **Stable simulation and better input** — a real fixed-timestep loop, touch-to-mouse
  mapping, remappable flap/pause/mute keys, and repeat-safe gameplay controls.
* **Window settings that stick** — manual resize, fit-to-desktop, fullscreen and scale
  choices are persisted without drifting away from the actual window size.
* **More ways to fly** — classic, deterministic daily-seed and purist modes; purist
  disables power-ups and combo bonuses. A saved best-run ghost can replay your trajectory.
* **More juice, less waste** — hit-stop, slow-motion death, speed lines, propeller vortex,
  biome-specific music tempos, and cached glows/shadows/particles/veils.
* **Packaging and CI** — `pyproject.toml`, a wheel with all assets, GitHub Actions tests,
  and a PyInstaller spec for a standalone executable.

### Version 0.1.3
* **Combo chains** — keep nailing PERFECT / EXCELLENT / BRILLIANT passes within
  three seconds and a pink `x2` counter pops up right of the accolade; the levels
  x3 / x5 / x8 / x12 drop +1 / +2 / +3 / +5 bonus stars.
* **Crisper score digits** — the HUD now downsamples Kenney's 128px *Double*
  fish-pack digits instead of upscaling the small 64px set.
* **Friendlier emotes** — a touch smaller (40 px), anchored to the plane so they
  follow it up and down, fading smoothly in and out over their three-second life
  (and no dark box while fading).
* Picking up the ⏳ slowmo now bursts violet particles around the plane.

### Version 0.1.2
* **Scores speak Fish Pack now** — the in-flight counter and the game-over card render
  with Kenney's `hud_number_X.png` digits, drop shadow included.
* **Decor is nailed to the ground** — foliage scrolls with the terrain and its base
  follows every hill of the ground silhouette, so nothing floats in the air any more.
* **Clouds can no longer show a dark box** — puffs are built from a white-transparent
  source with the opacity baked into the per-pixel alpha (no `set_alpha` anywhere), plus
  a fallback downscaler for pygame builds whose `smoothscale` eats alpha.
* `tools/screenshots.py` now regenerates **every screenshot below** head-less, with
  staged situations (biome switch, power-ups, toast, NEW RECORD card).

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
| Mute everything | `M` (or your custom mute key) |
| Touch / tablet | tap to flap and use the on-screen buttons |

Flap, pause and mute keys can be changed in **Settings → Keys**. Built-in aliases
remain available, and key repeat never causes an extra flap or restart.

---

## What's in the box

### Flight
* **Five biomes** — Green Hills → Dusty Canyon → Snow Fields → Ice Peaks → Grey Rocks.
  They rotate every 8 rocks, each with its own ground tiles, rock sprites, sky tint,
  HUD accent, star colour and matching foliage.
* **Three difficulties** — easy / normal / hard change the gap size, scroll speed and how
  fast the world accelerates. Each keeps its own best score.
* **Game modes** — classic, a deterministic daily seed shared by UTC date, and purist
  (no power-ups or combo bonuses). Daily/purist records are tracked separately.
* **Record ghost** — optionally race a translucent replay of your best saved trajectory.
* **Fish-Pack HUD** — the score is drawn with the gold Kenney fish-pack digits, while the
  star counter, biome badge and power-up timers stay in their chips.
* **PERFECT passes** — thread the exact middle of a gap for a bonus point and a popup.
* **Combo chains** — string those passes together inside a 3-second window: the
  accolade grows an `xN` counter, and reaching x3 / x5 / x8 / x12 pays out
  +1 / +2 / +3 / +5 bonus stars.
* **Three power-ups** — 🛡 shield (eats one crash), ⏳ hourglass (slows the world down),
  🧲 magnet (pulls every star towards you).
* **Stars** in bronze / silver / gold, spawned in clusters; they are the currency.
* **Medals** — bronze at 10 points, silver at 25, gold at 50, handed out on the
  game-over screen.

![Get ready](docs/screenshots/10_get_ready.png)

![Gameplay](docs/screenshots/11_playing.png)

![Snow fields with every power-up active](docs/screenshots/14_snow_powerups.png)

### Around the flight
* **Main menu** with an animated backdrop, a live plane and a star/record badge.
* **Pause overlay** that freezes the world mid-air.
* **Settings** across five tabs: *Game* (language, difficulty, mode, pixel font,
  particles, shake and flash), *Audio* (master / music / SFX sliders, mute), *Video*
  (scale, fit-to-desktop, fullscreen, custom resize, pixel cursor, FPS and ghost),
  *Data* (lifetime stats, reset progress) and *Keys* (remappable controls).
  Difficulty and mode changes during a paused flight apply to the next run.
* **Hangar** — four planes, bought with stars, each with a name and a description.
* **Records** — a top-scores table (10 saved runs; scroll or use ↑/↓) plus a lifetime flight log.
* **Awards** — 12 achievements with toast notifications when they pop.
* **How to fly** — the rules on one screen.
* **Full English + Russian localisation** (switch it in Settings → Game).
* **Progress is saved** to `~/.local/share/botyaraplane/` (override with
  `BOTYARAPLANE_DATA_DIR`).

Settings, one tab at a time:

| | |
| --- | --- |
| ![Game tab](docs/screenshots/02_settings_game.png) | ![Audio tab](docs/screenshots/03_settings_audio.png) |
| ![Video tab](docs/screenshots/04_settings_video.png) | ![Data tab](docs/screenshots/05_settings_data.png) |

Everything else:

| | |
| --- | --- |
| ![Hangar](docs/screenshots/06_hangar.png) | ![Records](docs/screenshots/07_records.png) |
| ![Awards](docs/screenshots/08_awards.png) | ![How to fly](docs/screenshots/09_howto.png) |
| ![Pause](docs/screenshots/12_pause.png) | ![Game over](docs/screenshots/13_game_over.png) |

An award toast sliding in over the menu:

![Award toast](docs/screenshots/15_menu_toast.png)

---

## Under the hood

```
main.py                  entry point
pyproject.toml           pygame-ce dependency, console script and wheel metadata
packaging/               PyInstaller standalone-build spec
.github/workflows/       unit, autopilot, distribution and Linux/Windows executable CI
botyaraplane/
  app.py                 window, fixed-step loop, scene stack, 800×480 virtual canvas
  constants.py           palette, physics, difficulty tables, cursor-tile ids
  settings.py            persisted options
  profile.py             records, stars, unlocks, lifetime stats
  achievements.py        the 12 award rules
  i18n.py                EN/RU strings
  assets.py              lazy image / tile / font / sound cache (incl. HUD digits)
  text.py                pixel-font renderer (4 families × 4 roles, no antialiasing)
  audio.py, music.py     SFX dispatcher + a generated chiptune soundtrack
  ui/                    widgets, panels, the pixel cursor, toasts
  world/                 parallax background, ground (+ terrain heightmap), rocks,
                         stars, power-ups, particles, foliage anchored to the ground,
                         the plane itself, biome themes
  scenes/                menu, play, pause, settings, hangar, records, awards, how-to
tools/
  playtest.py            head-less autopilot that proves every difficulty is survivable
  screenshots.py         head-less renderer for every screenshot in this README
```

A few details worth calling out:

* **Everything renders to an 800×480 surface** and is scaled up with nearest-neighbour,
  so the pixels stay square at any window size.
* **Pixel-perfect collisions** use shrunken sprite masks, so clipping a rock edge with a
  wing tip is genuinely your fault.
* **Fair rock placement** — the first gap is always centred on the plane and consecutive
  gaps never jump further than one flap can cover.
* **Terrain-aware scenery** — `Ground.top_at(x)` exposes the hilly silhouette of the
  ground bitmap, and the foliage lines its base up with it (sampled across the sprite's
  width) so decor is planted even on steep dips.
* **No music files were shipped with the art packs**, so `music.py` synthesises the
  soundtracks at start-up (menu plus biome-specific flight tempos): square lead, pulse
  arpeggio, triangle bass and noise drums, rendered into a seamless loop. Biome variants
  are generated lazily in a background thread when first needed.
* **The custom cursor** is drawn from the Kenney cursor pack and swaps between pointer,
  hand, grab and blocked states; the glyphs double as UI icons all over the interface.

### Dev tools

```bash
python -m pip install ".[dev]"
python tools/playtest.py 70     # autopilot: 3 difficulties × 3 seeds, must all survive
python tools/screenshots.py     # re-render every screen head-less into docs/screenshots/
python tools/screenshots.py out # ...or into any other folder
python -m pip install build && python -m build  # source distribution + wheel in dist/

# standalone executable (from the repository root; Windows writes dist/botyaraplane.exe)
python -m pip install ".[package]"
pyinstaller --clean packaging/botyaraplane.spec
```

For future releases, the manual **Release assets** workflow builds both Linux and
Windows executables for the selected tag. The Windows release asset is named
`botyaraplane-<version>-windows-x86_64.exe`.

Both run with the dummy SDL drivers, so they work over SSH and in CI. The screenshot
script seeds the RNG and stages its situations (snow biome, full power-up HUD, NEW RECORD
card, award toast), which keeps the README images stable — re-run it after any UI change
and commit the refreshed PNGs.

---

## 💛 Credits

**Art & sound effects — [Kenney](https://kenney.nl), all CC0:**
[Tappy Plane](https://kenney.nl/assets/tappy-plane) ·
[Fish Pack](https://kenney.nl/assets/fish-pack) ·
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
