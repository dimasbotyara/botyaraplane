#!/usr/bin/env python3
"""Dev helper: render every menu and gameplay moment head-less and dump PNGs.

    python tools/screenshots.py              # regenerate docs/screenshots/
    python tools/screenshots.py out/dir      # or any other folder

The images are embedded in README.md / README.ru.md, so re-run this script
after any UI change and commit the refreshed shots. It is deliberately kept in
the repository: everything it captures (menus, settings tabs, the hangar, a
staged flight with power-ups, pause, game over, a toast) is rendered from the
real scenes, so the README can never drift away from the actual interface.

Everything is deterministic — dummy SDL drivers, fixed seeds and staged
situations — so re-runs only change pixels you meant to change.
"""

from __future__ import annotations

import os
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("BOTYARAPLANE_DATA_DIR", "/tmp/botyaraplane-shots")
os.environ.setdefault("BOTYARAPLANE_DISABLE_AUDIO", "1")

import pygame  # noqa: E402

from botyaraplane.app import App  # noqa: E402
from botyaraplane.constants import VIRTUAL_H, VIRTUAL_W  # noqa: E402


def step(app: App, frames: int = 1, dt: float = 1 / 60) -> None:
    for _ in range(frames):
        app._update(dt)


def shoot(app: App, name: str, outdir: Path) -> None:
    canvas = pygame.Surface((VIRTUAL_W, VIRTUAL_H))
    canvas.fill((0, 0, 0))
    for index in range(app._lowest_visible(), len(app.scenes)):
        app.scenes[index].draw(canvas)
    app.toasts.draw(canvas, app, app.scenes[-1].toast_layout() if app.scenes else None)
    app.cursor.draw(canvas, app.mouse_pos)
    pygame.image.save(canvas, str(outdir / f"{name}.png"))
    top = app.scenes[-1] if app.scenes else None
    detail = type(top).__name__ if top else "-"
    for attr in ("state", "score", "is_record"):
        if top is not None and hasattr(top, attr):
            detail += f" {attr}={getattr(top, attr)}"
    print("saved", name, "→", detail)


def seed_profile(app: App) -> None:
    """Fill the save file with believable progress so the menus are not empty."""
    profile = app.profile
    profile.reset()
    profile.records = [
        {"score": s, "stars": st, "plane": pl, "difficulty": d, "date": dt}
        for s, st, pl, d, dt in (
            (128, 96, "Red", "hard", "18.12"),
            (117, 84, "Yellow", "hard", "17.12"),
            (104, 91, "Green", "normal", "16.12"),
            (92, 77, "Blue", "normal", "16.12"),
            (79, 61, "Red", "easy", "14.12"),
            (54, 40, "Blue", "normal", "12.12"),
            (38, 25, "Blue", "easy", "11.12"),
            (21, 14, "Blue", "normal", "10.12"),
        )
    ]
    profile.best = {"easy": 79, "normal": 104, "hard": 128}
    profile.stars = 488
    profile.total_stars = 1240
    profile.unlocked = ["Blue", "Green", "Red", "Yellow"]
    profile.awards = [
        "first_flight", "score_10", "score_25", "score_50", "stars_100",
        "ten_in_run", "perfect_5", "survivor",
    ]
    profile.games = 37
    profile.total_score = 1562
    profile.total_distance = 24830.0
    profile.playtime = 2714.0
    profile.crashes = 36
    profile.perfects = 212
    profile.save()


def stage_showcase(play) -> None:
    """Turn the current flight into a README-worthy moment.

    Jumps the score into the snow biome, wakes every power-up and fires the
    real accolade/combo pipeline once — the shot then shows the biome chip,
    the power timers, the fish-pack score digits and an "x2" combo counter.
    """
    play.score = 17
    play.obstacles_passed = 16
    play._maybe_change_theme()          # -> snow fields, with its banner floater
    play.powers["slowmo"] = 4.5
    play.powers["magnet"] = 7.0
    play.plane.shield = True
    # deterministic combo: two silent links, then the visible "x3 +1" popup
    play.combo = 0
    play.combo_timer = 0.0
    play.reaction_rng.seed(7)
    play._register_combo()
    play._register_combo()
    play._show_accolade()


def main() -> int:
    outdir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs" / "screenshots"
    outdir.mkdir(parents=True, exist_ok=True)

    random.seed(11)  # deterministic backdrop, clouds and obstacle rolls
    app = App()
    seed_profile(app)

    from botyaraplane.achievements import AWARDS_BY_KEY
    from botyaraplane.i18n import achievement_text
    from botyaraplane.scenes.awards import AwardsScene
    from botyaraplane.scenes.hangar import HangarScene
    from botyaraplane.scenes.howto import HowToScene
    from botyaraplane.scenes.menu import MenuScene
    from botyaraplane.scenes.pause import PauseScene
    from botyaraplane.scenes.play import PlayScene
    from botyaraplane.scenes.records import RecordsScene
    from botyaraplane.scenes.settings_scene import SettingsScene

    # ---------------------------------------------------------------- menus
    app.push(MenuScene(app))
    app.mouse_pos = (400, 228)
    step(app, 90)
    shoot(app, "01_menu", outdir)

    app.push(SettingsScene(app))
    step(app, 20)
    shoot(app, "02_settings_game", outdir)
    app.scene.switch_tab("audio")
    step(app, 10)
    shoot(app, "03_settings_audio", outdir)
    app.scene.switch_tab("video")
    step(app, 10)
    shoot(app, "04_settings_video", outdir)
    app.scene.switch_tab("data")
    step(app, 10)
    shoot(app, "05_settings_data", outdir)
    app.pop()

    app.push(HangarScene(app))
    step(app, 60)
    shoot(app, "06_hangar", outdir)
    app.pop()

    app.push(RecordsScene(app))
    step(app, 20)
    shoot(app, "07_records", outdir)
    app.pop()

    app.push(AwardsScene(app))
    step(app, 20)
    shoot(app, "08_awards", outdir)
    app.pop()

    app.push(HowToScene(app))
    step(app, 40)
    shoot(app, "09_howto", outdir)
    app.pop()

    # ------------------------------------------------------------- gameplay
    from playtest import autopilot  # same folder

    play = PlayScene(app)
    play.reaction_rng.seed(11)  # deterministic accolades / emotes during the run
    app.push(play)
    step(app, 40)
    shoot(app, "10_get_ready", outdir)

    play._flap()
    for _ in range(60 * 26):
        autopilot(play)
        step(app, 1)
        if play.state not in ("ready", "playing"):
            break
    shoot(app, "11_playing", outdir)

    # let the run breathe first, then stage the showcase and shoot while its
    # floaters are still fresh (they fade over 1.1 s)
    for _ in range(45):
        autopilot(play)
        step(app, 1)
        if play.state not in ("ready", "playing"):
            break
    stage_showcase(play)
    for _ in range(10):
        autopilot(play)
        step(app, 1)
        if play.state not in ("ready", "playing"):
            break
    shoot(app, "14_snow_powerups", outdir)

    app.push(PauseScene(app, play))
    step(app, 20)
    shoot(app, "12_pause", outdir)
    app.pop()

    play._die()
    for _ in range(200):
        step(app, 1)
        if play.state == "over":
            break
    play.is_record = True  # stage the NEW BEST ribbon for the README shot
    step(app, 40)
    shoot(app, "13_game_over", outdir)

    # ---------------------------------------------------------------- toast
    app.replace(MenuScene(app))
    award = AWARDS_BY_KEY["globetrotter"]
    app.toast(
        achievement_text("globetrotter", "name"),
        achievement_text("globetrotter", "desc"),
        icon=award.icon,
    )
    step(app, 8)
    shoot(app, "15_menu_toast", outdir)

    print("score:", play.score, "stars:", play.stars, "state:", play.state)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
