#!/usr/bin/env python3
"""Dev helper: render every screen head-less and dump PNGs.

    python tools/screenshots.py [outdir]

Used while building the UI (and handy for the README).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("BOTYARAPLANE_DATA_DIR", "/tmp/botyaraplane-shots")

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
    print("saved", name)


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


def main() -> int:
    outdir = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/shots")
    outdir.mkdir(parents=True, exist_ok=True)

    app = App()
    app.settings.show_fps = True
    seed_profile(app)
    from botyaraplane.scenes.awards import AwardsScene
    from botyaraplane.scenes.hangar import HangarScene
    from botyaraplane.scenes.howto import HowToScene
    from botyaraplane.scenes.menu import MenuScene
    from botyaraplane.scenes.pause import PauseScene
    from botyaraplane.scenes.play import PlayScene
    from botyaraplane.scenes.records import RecordsScene
    from botyaraplane.scenes.settings_scene import SettingsScene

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

    # gameplay -------------------------------------------------------------
    import random

    from playtest import autopilot  # same folder

    random.seed(11)
    play = PlayScene(app)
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

    app.push(PauseScene(app, play))
    step(app, 20)
    shoot(app, "12_pause", outdir)
    app.pop()

    play._die()
    for _ in range(200):
        step(app, 1)
        if play.state == "over":
            break
    step(app, 40)
    shoot(app, "13_game_over", outdir)

    print("score:", play.score, "stars:", play.stars, "state:", play.state)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
