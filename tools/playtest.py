#!/usr/bin/env python3
"""Head-less autopilot playtest — checks that every difficulty is survivable.

    python tools/playtest.py            # 70 simulated seconds per difficulty
    python tools/playtest.py 120        # longer run

The bot aims a little below the centre of the next gap (a single flap lifts the
plane ~60 px, so the oscillation band is centred on the gap).
"""

from __future__ import annotations

import os
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("BOTYARAPLANE_DATA_DIR", "/tmp/botyaraplane-playtest")
# Autopilot measures simulation, not chiptune synthesis or audio hardware.
os.environ.setdefault("BOTYARAPLANE_DISABLE_AUDIO", "1")

from botyaraplane.app import App  # noqa: E402
from botyaraplane.constants import DIFFICULTY_ORDER, VIRTUAL_H  # noqa: E402
from botyaraplane.scenes.play import PlayScene  # noqa: E402

FLAP_RISE = 28  # half of the height a single flap gains


def autopilot(play: PlayScene) -> None:
    plane = play.plane
    ahead = [p for p in play.field.pairs if p.x + 108 > plane.x - 10]
    target = VIRTUAL_H * 0.45
    if ahead:
        pair = min(ahead, key=lambda p: p.x)
        target = pair.gap_center + FLAP_RISE
        if pair.x - plane.x > 300:
            target = (target + VIRTUAL_H * 0.45) / 2
    if plane.y > target - 4 and plane.vy > -60:
        play._flap()


def run(difficulty: str, seconds: float = 70.0, seed: int = 1) -> dict:
    random.seed(seed)
    app = App()
    try:
        app.settings.difficulty = difficulty
        play = PlayScene(app)
        app.push(play)
        play._flap()
        for _ in range(int(seconds * 60)):
            autopilot(play)
            app._update(1 / 60)
            if play.state not in ("ready", "playing"):
                break
        return {
            "difficulty": difficulty,
            "seed": seed,
            "score": play.score,
            "stars": play.stars,
            "perfects": play.perfects,
            "time": round(play.run_time, 1),
            "distance": int(play.distance),
            "state": play.state,
        }
    finally:
        # Keep pygame/font caches alive for the next simulated run.
        app.shutdown(quit_pygame=False)


def main() -> int:
    seconds = float(sys.argv[1]) if len(sys.argv) > 1 else 70.0
    failures = 0
    for difficulty in DIFFICULTY_ORDER:
        for seed in (1, 2, 3):
            result = run(difficulty, seconds, seed)
            alive = result["state"] in ("ready", "playing")
            flag = "ok " if alive else "DIED"
            print(
                f"{flag} {result['difficulty']:6} seed={seed} "
                f"score={result['score']:4} stars={result['stars']:4} "
                f"time={result['time']:6}s dist={result['distance']}m"
            )
            failures += 0 if alive else 1
    print("\nall difficulties survivable" if not failures else f"\n{failures} runs ended early")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
