"""Persistent player progress: records, stars, unlocked planes, awards, statistics."""

from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass, field, fields
from typing import Any

from . import paths
from .constants import PLANE_PRICES

MAX_RECORDS = 10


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
        path = paths.profile_file()
        if path.exists():
            try:
                data = json.loads(path.read_text("utf-8"))
            except (OSError, ValueError):
                data = {}
        known = {f.name for f in fields(cls)}
        obj = cls(**{k: v for k, v in data.items() if k in known})
        if "Blue" not in obj.unlocked:
            obj.unlocked.insert(0, "Blue")
        return obj

    def save(self) -> None:
        try:
            paths.profile_file().write_text(
                json.dumps(asdict(self), indent=2, ensure_ascii=False), "utf-8"
            )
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
        return self.stars >= PLANE_PRICES.get(color, 0)

    def buy(self, color: str) -> bool:
        price = PLANE_PRICES.get(color, 0)
        if color in self.unlocked or self.stars < price:
            return False
        self.stars -= price
        self.unlocked.append(color)
        self.save()
        return True

    # ---------------------------------------------------------------- updates
    def register_run(self, run: dict[str, Any]) -> bool:
        """Fold a finished run into the profile. Returns ``True`` on a new record."""
        difficulty = run.get("difficulty", "normal")
        score = int(run.get("score", 0))
        stars = int(run.get("stars", 0))

        self.games += 1
        self.total_score += score
        self.total_stars += stars
        self.stars += stars
        self.total_distance += float(run.get("distance", 0.0))
        self.playtime += float(run.get("time", 0.0))
        self.crashes += 1 if run.get("crashed") else 0
        self.perfects += int(run.get("perfects", 0))

        is_record = score > self.best_for(difficulty)
        if is_record:
            self.best[difficulty] = score

        if score > 0:
            self.records.append(
                {
                    "score": score,
                    "stars": stars,
                    "difficulty": difficulty,
                    "plane": run.get("plane", "Blue"),
                    "date": time.strftime("%d.%m.%y"),
                }
            )
            self.records.sort(key=lambda r: (-r["score"], r["date"]))
            del self.records[MAX_RECORDS:]
        return is_record

    def grant(self, keys: list[str]) -> None:
        for key in keys:
            if key not in self.awards:
                self.awards.append(key)
