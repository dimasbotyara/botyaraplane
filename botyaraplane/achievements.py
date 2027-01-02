"""Award definitions + the rules that unlock them."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Callable

_LOG = logging.getLogger(__name__)

from .constants import (
    ICON_CHECK,
    ICON_CLOCK,
    ICON_FLAG,
    ICON_SHIELD_FULL,
    ICON_SPARKLE,
    ICON_TROPHY,
    PLANE_COLORS,
)


@dataclass(frozen=True)
class Award:
    key: str
    icon: int
    #: ``(run, profile) -> bool`` where *run* is the finished run summary.
    rule: Callable[[dict, "object"], bool]


def _score(n: int) -> Callable[[dict, object], bool]:
    return lambda run, profile: run.get("score", 0) >= n


AWARDS: tuple[Award, ...] = (
    Award("first_flight", ICON_FLAG, lambda run, p: getattr(p, "games", 0) >= 1),
    Award("score_10", ICON_TROPHY, _score(10)),
    Award("score_25", ICON_TROPHY, _score(25)),
    Award("score_50", ICON_TROPHY, _score(50)),
    Award("stars_100", ICON_SPARKLE, lambda run, p: getattr(p, "total_stars", 0) >= 100),
    Award("ten_in_run", ICON_SPARKLE, lambda run, p: run.get("stars", 0) >= 10),
    Award(
        "all_planes",
        ICON_CHECK,
        lambda run, p: all(c in getattr(p, "unlocked", []) for c in PLANE_COLORS),
    ),
    Award("perfect_5", ICON_CHECK, lambda run, p: run.get("perfects", 0) >= 5),
    Award("survivor", ICON_CLOCK, lambda run, p: run.get("time", 0.0) >= 60.0),
    Award("globetrotter", ICON_FLAG, lambda run, p: run.get("biomes", 0) >= 5),
    Award("shieldbreaker", ICON_SHIELD_FULL, lambda run, p: run.get("shield_saves", 0) >= 1),
    Award(
        "hardcore",
        ICON_TROPHY,
        lambda run, p: run.get("difficulty") == "hard" and run.get("score", 0) >= 20,
    ),
)

AWARDS_BY_KEY = {a.key: a for a in AWARDS}


def evaluate(run: dict, profile: "object") -> list[str]:
    """Return the keys of awards that *just* became true for this profile."""
    unlocked: list[str] = []
    owned = set(getattr(profile, "awards", []) or [])
    for award in AWARDS:
        if award.key in owned:
            continue
        try:
            if award.rule(run, profile):
                _LOG.info("award unlocked: %s", award.key)
                unlocked.append(award.key)
        except Exception:  # a broken rule must never crash a run
            _LOG.exception("award rule %r failed", award.key)
            continue
    return unlocked
