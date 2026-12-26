"""Persistent player progress: records, stars, unlocked planes, awards, statistics."""

from __future__ import annotations

import json
import math
import time
from dataclasses import asdict, dataclass, field, fields
from typing import Any

from . import paths
from .constants import DIFFICULTY_ORDER, PLANE_COLORS, PLANE_PRICES

MAX_RECORDS = 10


def _integer(value: Any, default: int = 0) -> int:
    if isinstance(value, bool):
        return default
    try:
        return max(0, int(value))
    except (TypeError, ValueError, OverflowError):
        return default


def _number(value: Any) -> float:
    if isinstance(value, bool):
        return 0.0
    try:
        value = float(value)
    except (TypeError, ValueError, OverflowError):
        return 0.0
    return max(0.0, value) if math.isfinite(value) else 0.0


def _difficulty(value: Any) -> str:
    return value if value in DIFFICULTY_ORDER else "normal"


def _plane(value: Any) -> str:
    return value if value in PLANE_COLORS else "Blue"


@dataclass
class Profile:
    best: dict[str, int] = field(default_factory=dict)        # difficulty -> best score
    records: list[dict[str, Any]] = field(default_factory=list)
    stars: int = 0                                            # spendable
    total_stars: int = 0                                      # lifetime
    unlocked: list[str] = field(default_factory=lambda: ["Blue"])
    awards: list[str] = field(default_factory=list)
    games: int = 0
    total_score: int = 0
    total_distance: float = 0.0
    playtime: float = 0.0
    crashes: int = 0
    perfects: int = 0

    # ---------------------------------------------------------------- load/save
    @classmethod
    def load(cls) -> "Profile":
        data: dict[str, Any] = {}
        try:
            stored = json.loads(paths.profile_file().read_text("utf-8"))
            if isinstance(stored, dict):
                data = stored
        except (OSError, ValueError):
            pass
        known = {f.name for f in fields(cls)}
        obj = cls(**{k: v for k, v in data.items() if k in known})
        obj._validate()
        return obj

    def _validate(self) -> None:
        if not isinstance(self.best, dict):
            self.best = {}
        self.best = {key: _integer(value) for key, value in self.best.items()
                     if key in DIFFICULTY_ORDER}
        for name in ("stars", "total_stars", "games", "total_score", "crashes", "perfects"):
            setattr(self, name, _integer(getattr(self, name)))
        self.total_distance = _number(self.total_distance)
        self.playtime = _number(self.playtime)

        unlocked = self.unlocked if isinstance(self.unlocked, list) else []
        self.unlocked = ["Blue"] + list(dict.fromkeys(color for color in unlocked
                                                     if color in PLANE_COLORS and color != "Blue"))
        awards = self.awards if isinstance(self.awards, list) else []
        self.awards = list(dict.fromkeys(key for key in awards if isinstance(key, str)))

        records = self.records if isinstance(self.records, list) else []
        self.records = []
        for record in records:
            if not isinstance(record, dict):
                continue
            score = _integer(record.get("score"))
            if score <= 0:
                continue
            clean = dict(record)
            date = record.get("date", "")
            clean.update(score=score, stars=_integer(record.get("stars")),
                         difficulty=_difficulty(record.get("difficulty")),
                         plane=_plane(record.get("plane")), date=date if isinstance(date, str) else "")
            self.records.append(clean)
        self.records.sort(key=lambda record: -record["score"])
        del self.records[MAX_RECORDS:]

    def save(self) -> None:
        try:
            paths.write_json(paths.profile_file(), asdict(self))
        except OSError:
            pass

    def reset(self) -> None:
        fresh = Profile()
        for f in fields(self):
            setattr(self, f.name, getattr(fresh, f.name))
        self.save()

    # ---------------------------------------------------------------- queries
    def best_for(self, difficulty: str) -> int:
        return int(self.best.get(difficulty, 0))

    @property
    def best_overall(self) -> int:
        return max([0, *self.best.values()])

    def is_unlocked(self, color: str) -> bool:
        return color in self.unlocked

    def can_afford(self, color: str) -> bool:
        return color in PLANE_COLORS and self.stars >= PLANE_PRICES[color]

    def buy(self, color: str) -> bool:
        if color not in PLANE_COLORS:
            return False
        price = PLANE_PRICES[color]
        if color in self.unlocked or self.stars < price:
            return False
        self.stars -= price
        self.unlocked.append(color)
        self.save()
        return True

    # ---------------------------------------------------------------- updates
    def register_run(self, run: dict[str, Any]) -> bool:
        """Fold a finished run into the profile. Returns ``True`` on a new record."""
        difficulty = _difficulty(run.get("difficulty"))
        score = _integer(run.get("score"))
        stars = _integer(run.get("stars"))

        self.games += 1
        self.total_score += score
        self.total_stars += stars
        self.stars += stars
        self.total_distance += _number(run.get("distance"))
        self.playtime += _number(run.get("time"))
        self.crashes += 1 if run.get("crashed") else 0
        self.perfects += _integer(run.get("perfects"))

        is_record = score > self.best_for(difficulty)
        if is_record:
            self.best[difficulty] = score

        if score > 0:
            self.records.insert(
                0,
                {
                    "score": score,
                    "stars": stars,
                    "difficulty": difficulty,
                    "plane": _plane(run.get("plane")),
                    "date": time.strftime("%d.%m.%y"),
                },
            )
            self.records.sort(key=lambda r: -r["score"])
            del self.records[MAX_RECORDS:]
        return is_record

    def grant(self, keys: list[str]) -> None:
        for key in keys:
            if key not in self.awards:
                self.awards.append(key)
