"""User settings — loaded from / saved to a small JSON file."""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, field, fields
from typing import Any

import pygame

from . import paths
from .constants import DIFFICULTY_ORDER, GAME_MODES, PLANE_COLORS
from .i18n import LANGUAGES, set_language

FONT_CHOICES = ("pixeloid", "departure", "monogram", "sporty")
FONT_LABELS = {
    "pixeloid": "PIXELOID SANS",
    "departure": "DEPARTURE MONO",
    "monogram": "MONOGRAM",
    "sporty": "BORN2BSPORTY",
}
PARTICLE_CHOICES = ("low", "normal", "high")
SCALE_CHOICES = (1, 2, 3)
MODE_CHOICES = GAME_MODES

# Built-in aliases always work; keybinds add (or replace) a custom primary key.
DEFAULT_KEYBINDS: dict[str, int] = {
    "flap": pygame.K_SPACE,
    "pause": pygame.K_ESCAPE,
    "mute": pygame.K_m,
}
KEYBIND_ACTIONS = ("flap", "pause", "mute")
FLAP_ALIASES = (pygame.K_SPACE, pygame.K_w, pygame.K_UP)
PAUSE_ALIASES = (pygame.K_ESCAPE, pygame.K_p)
MUTE_ALIASES = (pygame.K_m,)


def _valid_key(value: Any) -> bool:
    # SDL keycodes use the high bit for scancodes (F1, arrows, etc.). They are
    # positive signed 32-bit values, not small ASCII-like key constants.
    return type(value) is int and 0 < value < 2**31


@dataclass
class Settings:
    language: str = "en"
    difficulty: str = "normal"
    mode: str = "classic"
    master_volume: float = 0.8
    music_volume: float = 0.5
    sfx_volume: float = 0.9
    window_scale: int = 2
    window_size: tuple[int, int] | None = None     # remembered after manual resize
    fit_window: bool = False
    fullscreen: bool = False
    ui_font: str = "pixeloid"
    custom_cursor: bool = True
    screen_shake: bool = True
    screen_flash: bool = True
    particles: str = "normal"
    show_fps: bool = False
    ghost: bool = True
    plane: str = "Blue"
    muted: bool = False
    keybinds: dict[str, int] = field(default_factory=lambda: dict(DEFAULT_KEYBINDS))
    _dirty: bool = field(default=False, repr=False, compare=False)

    # ---------------------------------------------------------------- load/save
    @classmethod
    def load(cls) -> "Settings":
        data: dict[str, Any] = {}
        try:
            stored = json.loads(paths.settings_file().read_text("utf-8"))
            if isinstance(stored, dict):
                data = stored
        except (OSError, ValueError):
            pass
        known = {f.name for f in fields(cls) if not f.name.startswith("_")}
        clean = {k: v for k, v in data.items() if k in known}
        obj = cls(**clean)
        obj.validate()
        set_language(obj.language)
        return obj

    def save(self) -> None:
        payload = {k: v for k, v in asdict(self).items() if not k.startswith("_")}
        try:
            paths.write_json(paths.settings_file(), payload)
        except OSError:
            return  # keep dirty so a later save can retry
        self._dirty = False

    def save_if_dirty(self) -> None:
        if self._dirty:
            self.save()

    def touch(self) -> None:
        self._dirty = True

    # ---------------------------------------------------------------- helpers
    def validate(self) -> None:
        if self.language not in LANGUAGES:
            self.language = "en"
        if self.difficulty not in DIFFICULTY_ORDER:
            self.difficulty = "normal"
        if self.mode not in MODE_CHOICES:
            self.mode = "classic"
        if self.ui_font not in FONT_CHOICES:
            self.ui_font = "pixeloid"
        if self.particles not in PARTICLE_CHOICES:
            self.particles = "normal"
        if type(self.window_scale) is not int or self.window_scale not in SCALE_CHOICES:
            self.window_scale = 2
        if self.plane not in PLANE_COLORS:
            self.plane = "Blue"
        for name, default in (
            ("fullscreen", False), ("custom_cursor", True), ("screen_shake", True),
            ("screen_flash", True), ("show_fps", False), ("muted", False),
            ("fit_window", False), ("ghost", True),
        ):
            value = getattr(self, name)
            if not isinstance(value, bool):
                setattr(self, name, default)
        for name, default in (("master_volume", 0.8), ("music_volume", 0.5), ("sfx_volume", 0.9)):
            raw = getattr(self, name)
            try:
                value = default if isinstance(raw, bool) else float(raw)
            except (TypeError, ValueError, OverflowError):
                value = default
            if not math.isfinite(value):
                value = default
            setattr(self, name, min(1.0, max(0.0, value)))

        size = self.window_size
        if (
            not isinstance(size, (list, tuple))
            or len(size) != 2
            or any(type(v) is not int for v in size)
            or not 320 <= size[0] <= 7680
            or not 240 <= size[1] <= 4320
        ):
            self.window_size = None
        else:
            self.window_size = (int(size[0]), int(size[1]))

        raw_binds = self.keybinds if isinstance(self.keybinds, dict) else {}
        self.keybinds = {}
        for action, default in DEFAULT_KEYBINDS.items():
            key = raw_binds.get(action, default)
            self.keybinds[action] = key if _valid_key(key) else default

    @property
    def effective_master(self) -> float:
        return 0.0 if self.muted else self.master_volume

    @property
    def particle_scale(self) -> float:
        return {"low": 0.4, "normal": 1.0, "high": 1.8}[self.particles]

    def keys_for(self, action: str) -> tuple[int, ...]:
        """Built-in aliases plus the user's custom primary key for ``action``."""
        aliases = {
            "flap": FLAP_ALIASES,
            "pause": PAUSE_ALIASES,
            "mute": MUTE_ALIASES,
        }.get(action, ())
        bound = self.keybinds.get(action, DEFAULT_KEYBINDS.get(action))
        return tuple(dict.fromkeys((*aliases, bound))) if bound is not None else aliases

    def bind(self, action: str, key: int) -> None:
        if action in DEFAULT_KEYBINDS and _valid_key(key):
            self.keybinds[action] = key
            self.touch()
