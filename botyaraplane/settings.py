"""User settings — loaded from / saved to a small JSON file."""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, field, fields
from typing import Any

from . import paths
from .constants import DIFFICULTY_ORDER, PLANE_COLORS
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


@dataclass
class Settings:
    language: str = "en"
    difficulty: str = "normal"
    master_volume: float = 0.8
    music_volume: float = 0.5
    sfx_volume: float = 0.9
    window_scale: int = 2
    fullscreen: bool = False
    ui_font: str = "pixeloid"
    custom_cursor: bool = True
    screen_shake: bool = True
    particles: str = "normal"
    show_fps: bool = False
    plane: str = "Blue"
    muted: bool = False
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
        if self.ui_font not in FONT_CHOICES:
            self.ui_font = "pixeloid"
        if self.particles not in PARTICLE_CHOICES:
            self.particles = "normal"
        if type(self.window_scale) is not int or self.window_scale not in SCALE_CHOICES:
            self.window_scale = 2
        if self.plane not in PLANE_COLORS:
            self.plane = "Blue"
        for name, default in (("fullscreen", False), ("custom_cursor", True),
                              ("screen_shake", True), ("show_fps", False), ("muted", False)):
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

    @property
    def effective_master(self) -> float:
        return 0.0 if self.muted else self.master_volume

    @property
    def particle_scale(self) -> float:
        return {"low": 0.4, "normal": 1.0, "high": 1.8}[self.particles]
