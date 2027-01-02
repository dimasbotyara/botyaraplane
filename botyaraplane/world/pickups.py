"""Collectables: Kenney stars and cursor-pack power-up badges."""

from __future__ import annotations

import math
import random

import pygame

from ..assets import assets
from ..constants import (
    ICON_HOURGLASS,
    ICON_SHIELD_FULL,
    ICON_MAGNET,
    ICON_SPARKLE,
    INK,
    STAR_VALUES,
    WHITE,
)

STAR_SPRITES = {
    "bronze": "starBronze.png",
    "silver": "starSilver.png",
    "gold": "starGold.png",
}
STAR_COLORS = {
    "bronze": (205, 137, 76),
    "silver": (214, 222, 230),
    "gold": (255, 214, 92),
}
STAR_SOUNDS = {"bronze": "star_bronze", "silver": "star_silver", "gold": "star_gold"}

POWERUP_ICONS = {
    "shield": (ICON_SHIELD_FULL,),
    "slowmo": ICON_HOURGLASS,
    "magnet": (ICON_MAGNET,),
}
POWERUP_COLORS = {
    "shield": (120, 200, 255),
    "slowmo": (190, 160, 255),
    "magnet": (255, 190, 90),
}

# Glow discs are redrawn only for a handful of discrete radii, never per frame.
_GLOW_CACHE: dict[tuple[tuple[int, int, int], int, int], pygame.Surface] = {}


def _glow(color: tuple[int, int, int], radius: int, alpha: int) -> pygame.Surface:
    key = (color, radius, alpha)
    surface = _GLOW_CACHE.get(key)
    if surface is None:
        size = radius * 2 + 2
        surface = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(surface, (*color, alpha), (radius + 1, radius + 1), radius)
        _GLOW_CACHE[key] = surface
    return surface


class Star:
    __slots__ = ("x", "y", "kind", "phase", "dead", "pull", "scale")

    def __init__(self, x: float, y: float, kind: str = "bronze", phase: float | None = None) -> None:
        self.x = x
        self.y = y
        self.kind = kind if kind in STAR_SPRITES else "bronze"
        self.phase = random.uniform(0, math.tau) if phase is None else float(phase)
        self.dead = False
        self.pull = 0.0
        self.scale = 0.78

    @property
    def value(self) -> int:
        return STAR_VALUES[self.kind]

    @property
    def color(self) -> tuple[int, int, int]:
        return STAR_COLORS[self.kind]

    @property
    def bob(self) -> float:
        return math.sin(self.phase) * 4.0

    @property
    def rect(self) -> pygame.Rect:
        """Collection box follows the visual bob so pickup matches the sprite."""
        size = int(39 * self.scale)
        return pygame.Rect(
            int(self.x - size / 2), int(self.y + self.bob - size / 2), size, size
        )

    def update(self, dt: float, scroll: float, magnet: tuple[float, float] | None, radius: float) -> None:
        self.phase += dt * 3.2
        self.x -= scroll * dt
        if magnet is not None:
            dx, dy = magnet[0] - self.x, magnet[1] - (self.y + self.bob)
            distance = math.hypot(dx, dy)
            if 0.001 < distance < radius:
                force = (1.0 - distance / radius) * 620.0
                self.x += dx / distance * force * dt
                self.y += dy / distance * force * dt
                self.pull = min(1.0, self.pull + dt * 3)

    def draw(self, surface: pygame.Surface) -> None:
        sprite = assets.scaled_by(STAR_SPRITES[self.kind], self.scale)
        bob = self.bob
        glow_r = int(15 + math.sin(self.phase * 1.4) * 3)
        glow = _glow(self.color, glow_r, 55)
        surface.blit(glow, (int(self.x) - glow_r - 1, int(self.y + bob) - glow_r - 1))
        surface.blit(sprite, (self.x - sprite.get_width() / 2, self.y + bob - sprite.get_height() / 2))


class PowerUp:
    __slots__ = ("x", "y", "kind", "phase", "dead")

    def __init__(self, x: float, y: float, kind: str, phase: float | None = None) -> None:
        self.x = x
        self.y = y
        self.kind = kind
        self.phase = random.uniform(0, math.tau) if phase is None else float(phase)
        self.dead = False

    @property
    def color(self) -> tuple[int, int, int]:
        return POWERUP_COLORS.get(self.kind, WHITE)

    @property
    def bob(self) -> float:
        return math.sin(self.phase) * 5.0

    @property
    def radius(self) -> int:
        return 19 + int(math.sin(self.phase * 1.7) * 1.5)

    @property
    def rect(self) -> pygame.Rect:
        """Collection box follows the visual bob."""
        return pygame.Rect(int(self.x - 20), int(self.y + self.bob - 20), 40, 40)

    def update(self, dt: float, scroll: float) -> None:
        self.phase += dt * 2.6
        self.x -= scroll * dt

    def draw(self, surface: pygame.Surface) -> None:
        cx, cy = int(self.x), int(self.y + self.bob)
        radius = self.radius

        halo = _glow(self.color, radius * 2, 60)
        surface.blit(halo, (cx - radius * 2 - 1, cy - radius * 2 - 1))

        pygame.draw.circle(surface, INK, (cx, cy + 2), radius + 2)
        pygame.draw.circle(surface, self.color, (cx, cy), radius)
        pygame.draw.circle(surface, WHITE, (cx, cy), radius, 2)

        icons = POWERUP_ICONS.get(self.kind, (ICON_SPARKLE,))
        index = int(self.phase * 2.2) % len(icons)
        glyph = assets.tile(icons[index], 2)
        surface.blit(glyph, glyph.get_rect(center=(cx, cy)))
