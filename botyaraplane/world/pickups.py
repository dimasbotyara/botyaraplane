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


class Star:
    __slots__ = ("x", "y", "kind", "phase", "dead", "pull", "scale")

    def __init__(self, x: float, y: float, kind: str = "bronze") -> None:
        self.x = x
        self.y = y
        self.kind = kind if kind in STAR_SPRITES else "bronze"
        self.phase = random.uniform(0, math.tau)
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
    def rect(self) -> pygame.Rect:
        size = int(39 * self.scale)
        return pygame.Rect(int(self.x - size / 2), int(self.y - size / 2), size, size)

    def update(self, dt: float, scroll: float, magnet: tuple[float, float] | None, radius: float) -> None:
        self.phase += dt * 3.2
        self.x -= scroll * dt
        if magnet is not None:
            dx, dy = magnet[0] - self.x, magnet[1] - self.y
            distance = math.hypot(dx, dy)
            if 0.001 < distance < radius:
                force = (1.0 - distance / radius) * 620.0
                self.x += dx / distance * force * dt
                self.y += dy / distance * force * dt
                self.pull = min(1.0, self.pull + dt * 3)

    def draw(self, surface: pygame.Surface) -> None:
        sprite = assets.scaled_by(STAR_SPRITES[self.kind], self.scale)
        bob = math.sin(self.phase) * 4.0
        glow_r = 15 + math.sin(self.phase * 1.4) * 3
        glow = pygame.Surface((int(glow_r * 2), int(glow_r * 2)), pygame.SRCALPHA)
        pygame.draw.circle(glow, (*self.color, 55), (int(glow_r), int(glow_r)), int(glow_r))
        surface.blit(glow, (self.x - glow_r, self.y + bob - glow_r))
        surface.blit(sprite, (self.x - sprite.get_width() / 2, self.y + bob - sprite.get_height() / 2))


class PowerUp:
    __slots__ = ("x", "y", "kind", "phase", "dead")

    def __init__(self, x: float, y: float, kind: str) -> None:
        self.x = x
        self.y = y
        self.kind = kind
        self.phase = random.uniform(0, math.tau)
        self.dead = False

    @property
    def color(self) -> tuple[int, int, int]:
        return POWERUP_COLORS.get(self.kind, WHITE)

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x - 20), int(self.y - 20), 40, 40)

    def update(self, dt: float, scroll: float) -> None:
        self.phase += dt * 2.6
        self.x -= scroll * dt

    def draw(self, surface: pygame.Surface) -> None:
        bob = math.sin(self.phase) * 5.0
        cx, cy = int(self.x), int(self.y + bob)
        radius = 19 + int(math.sin(self.phase * 1.7) * 1.5)

        halo = pygame.Surface((radius * 4, radius * 4), pygame.SRCALPHA)
        pygame.draw.circle(halo, (*self.color, 60), (radius * 2, radius * 2), radius * 2)
        surface.blit(halo, (cx - radius * 2, cy - radius * 2))

        pygame.draw.circle(surface, INK, (cx, cy + 2), radius + 2)
        pygame.draw.circle(surface, self.color, (cx, cy), radius)
        pygame.draw.circle(surface, WHITE, (cx, cy), radius, 2)

        icons = POWERUP_ICONS.get(self.kind, (ICON_SPARKLE,))
        index = int(self.phase * 2.2) % len(icons)
        glyph = assets.tile(icons[index], 2)
        surface.blit(glyph, glyph.get_rect(center=(cx, cy)))
