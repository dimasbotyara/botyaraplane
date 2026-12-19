"""Scrolling, purely decorative foliage for the changing biomes."""

from __future__ import annotations

import random

import pygame

from .. import paths
from ..assets import assets
from ..constants import GROUND_H, VIRTUAL_H, VIRTUAL_W
from .themes import Theme, THEMES

# Picked from Kenney's foliage pack: trees, low plants, winter trees and rocky
# outcrops. They are scenery only and deliberately never take part in collision.
FOLIAGE_BY_THEME = {
    "grass": (4, 6, 7, 9, 10, 18, 19, 20, 21, 62),
    "dirt": (12, 13, 14, 15, 16, 17, 18, 19, 20, 21),
    "snow": (27, 28, 29, 36, 37, 38, 39, 40, 41),
    "ice": (30, 31, 32, 33, 34, 35, 53, 54, 55),
    "rock": (22, 23, 24, 25, 26, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61),
}


class Foliage:
    """A drifting line of non-blocking scenery anchored to the ground horizon."""

    def __init__(self, theme: Theme = THEMES[0]) -> None:
        self.theme = theme
        # Cosmetic randomness must not alter deterministic obstacle/spawn rolls.
        self.random = random.Random()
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
        for item in self.items:
            item["x"] = float(item["x"]) - speed * dt * 0.72
        self.items = [item for item in self.items if float(item["x"]) > -100]
        right = max((float(item["x"]) for item in self.items), default=-100)
        while right < VIRTUAL_W + 160:
            right += self.random.uniform(130, 270)
            self.items.append(self._new_item(right))

    def draw(self, surface: pygame.Surface) -> None:
        ground_y = VIRTUAL_H - GROUND_H
        for item in self.items:
            number = int(item["number"])
            path = paths.FOLIAGE / "PNG" / "Default size" / f"foliagePack_{number:03d}.png"
            sprite = assets.scaled_by(path, float(item["scale"]))
            surface.blit(sprite, (int(float(item["x"])), ground_y - sprite.get_height()))
