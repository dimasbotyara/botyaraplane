"""Filesystem locations used by the game (assets in the repo, saves in the user dir)."""

from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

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
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError:
        # The game can still run with defaults if the chosen directory is not writable.
        pass
    return path


def write_json(path: Path, data: Any) -> None:
    """Replace a save atomically so an interrupted write cannot truncate it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         prefix=f".{path.name}.", suffix=".tmp", delete=False) as file:
            temporary = Path(file.name)
            json.dump(data, file, indent=2, ensure_ascii=False)
        temporary.replace(path)
    finally:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass


def settings_file() -> Path:
    return data_dir() / "settings.json"


def profile_file() -> Path:
    return data_dir() / "profile.json"


def tile(index: int) -> Path:
    """Path of a cursor-pack tile (``tile_0042.png``)."""
    return CURSORS / f"tile_{index:04d}.png"
