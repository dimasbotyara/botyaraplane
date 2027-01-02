"""Scrolling, purely decorative foliage for the changing biomes."""

from __future__ import annotations

import random
from typing import TYPE_CHECKING

import pygame

from .. import paths
from ..assets import assets
from ..constants import GROUND_H, VIRTUAL_H, VIRTUAL_W
from .themes import Theme, THEMES

if TYPE_CHECKING:
    from .ground import Ground

# Picked from Kenney's foliage pack: trees, low plants, winter trees and rocky
# outcrops. They are scenery only and deliberately never take part in collision.
FOLIAGE_BY_THEME = {
    "grass": (4, 6, 7, 9, 10, 18, 19, 20, 21, 62),
    "dirt": (12, 13, 14, 15, 16, 17, 18, 19, 20, 21),
    "snow": (27, 28, 29, 36, 37, 38, 39, 40, 41),
    "ice": (30, 31, 32, 33, 34, 35, 53, 54, 55),
    "rock": (22, 23, 24, 25, 26, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61),
}

# Path construction is surprisingly hot when done per item, per frame.
_PATH_CACHE: dict[int, object] = {}


def _foliage_path(number: int):
    path = _PATH_CACHE.get(number)
    if path is None:
        path = paths.FOLIAGE / "PNG" / "Default size" / f"foliagePack_{number:03d}.png"
        _PATH_CACHE[number] = path
    return path


class Foliage:
    """A line of non-blocking scenery planted on the ground horizon.

    Decor is *pinned* to the terrain: it scrolls with the ground at the very
    same speed and its base follows the hills via ``Ground.top_at``.
    """

    def __init__(self, theme: Theme = THEMES[0], ground: "Ground | None" = None) -> None:
        self.theme = theme
        self.ground = ground
        # Keep scenery reproducible for seeded runs without sharing obstacle rolls.
        self.random = random.Random(random.getrandbits(64))
        self.items: list[dict[str, float | int]] = []
        x = -80.0
        while x < VIRTUAL_W + 260:
            self.items.append(self._new_item(x))
            x += self.random.uniform(115, 250)

    def _new_item(self, x: float) -> dict[str, float | int]:
        number = self.random.choice(FOLIAGE_BY_THEME.get(self.theme.key, FOLIAGE_BY_THEME["grass"]))
        # Keep the line-of-flight readable: full-size trees are occasional,
        # while little plants and winter/rock props make up most of the trim.
        scale = self.random.uniform(0.22, 0.34) if number not in (18, 19, 20, 21) else self.random.uniform(0.28, 0.42)
        return {"x": x, "number": number, "scale": scale}

    def set_theme(self, theme: Theme) -> None:
        self.theme = theme

    def update(self, dt: float, speed: float) -> None:
        # Same speed as the ground: the decor stays planted instead of drifting.
        for item in self.items:
            item["x"] = float(item["x"]) - speed * dt
        self.items = [item for item in self.items if float(item["x"]) > -100]
        right = max((float(item["x"]) for item in self.items), default=-100)
        while right < VIRTUAL_W + 160:
            right += self.random.uniform(130, 270)
            self.items.append(self._new_item(right))

    # ------------------------------------------------------------------ draw
    def _base_line(self, x: int, width: int) -> float:
        """Lowest point of the terrain under the sprite, so it never floats."""
        ground = self.ground
        if ground is None:
            return float(VIRTUAL_H - GROUND_H)
        # Three well-spaced samples are enough for the silhouette and avoid
        # dozens of Python-level top_at calls for every decorative item.
        left = x
        middle = x + max(1, width // 2)
        right = x + max(0, width - 1)
        return max(ground.top_at(left), ground.top_at(middle), ground.top_at(right))

    def draw(self, surface: pygame.Surface) -> None:
        for item in self.items:
            number = int(item["number"])
            sprite = assets.scaled_by(_foliage_path(number), float(item["scale"]))
            x = int(float(item["x"]))
            y = int(self._base_line(x, sprite.get_width())) - sprite.get_height()
            surface.blit(sprite, (x, y))
