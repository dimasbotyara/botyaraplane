"""Filesystem locations used by the game (assets in the repo, saves in the user dir)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

#: Repository / installation root (the folder that contains ``assets/``).
ROOT = Path(__file__).resolve().parent.parent

ASSETS = ROOT / "assets"
TAPPY = ASSETS / "kenney_tappy-plane" / "PNG"
PLANES = TAPPY / "Planes"
UI = TAPPY / "UI"
LETTERS = TAPPY / "Letters"
NUMBERS = TAPPY / "Numbers"
CURSORS = ASSETS / "kenney_cursor-pixel-pack" / "Tiles"
AUDIO = ASSETS / "kenney_digital-audio" / "Audio"
# The 128px "Double" variant: downscaling it keeps the score digits crisp,
# while the 64px Default set goes soft as soon as the HUD scales it up.
FISH_HUD = ASSETS / "kenney_fish-pack_2" / "PNG" / "Double"
FONTS = ASSETS / "fonts"
FOLIAGE = ASSETS / "kenney_foliage-pack"
EMOTES = ASSETS / "kenney_emotes-pack" / "PNG" / "Pixel"
INPUT_PROMPTS = ASSETS / "kenney_input-prompts-pixel" / "Tiles"


def data_dir() -> Path:
    """Writable directory for settings/progress.

    Honours ``BOTYARAPLANE_DATA_DIR`` (used by the tests and for portable installs),
    otherwise falls back to the usual per-platform location.
    """
    override = os.environ.get("BOTYARAPLANE_DATA_DIR")
    if override:
        path = Path(override).expanduser()
    elif sys.platform == "win32":
        base = os.environ.get("APPDATA") or (Path.home() / "AppData" / "Roaming")
        path = Path(base) / "BotyaraPlane"
    elif sys.platform == "darwin":
        path = Path.home() / "Library" / "Application Support" / "BotyaraPlane"
    else:
        base = os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share")
        path = Path(base) / "botyaraplane"
    path.mkdir(parents=True, exist_ok=True)
    return path


def settings_file() -> Path:
    return data_dir() / "settings.json"


def profile_file() -> Path:
    return data_dir() / "profile.json"


def tile(index: int) -> Path:
    """Path of a cursor-pack tile (``tile_0042.png``)."""
    return CURSORS / f"tile_{index:04d}.png"
