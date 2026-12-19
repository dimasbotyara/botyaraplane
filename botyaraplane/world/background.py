"""Parallax sky: the Kenney backdrop plus drifting cloud puffs, tinted per biome."""

from __future__ import annotations

import random

import pygame

from ..assets import assets
from ..constants import VIRTUAL_H, VIRTUAL_W
from .themes import Theme, THEMES


class Cloud:
    __slots__ = ("x", "y", "scale", "speed", "alpha", "big")

    def __init__(self, x: float, y: float, scale: float, speed: float, alpha: int, big: bool) -> None:
        self.x = x
        self.y = y
        self.scale = scale
        self.speed = speed
        self.alpha = alpha
        self.big = big


class Background:
    """Three layers: tinted backdrop, far clouds, near clouds."""

    def __init__(self, theme: Theme = THEMES[0]) -> None:
        self.theme = theme
        self.tint = list(theme.tint)
        self.offset = 0.0
        self.clouds: list[Cloud] = []
        self._spawn_initial()

    # ------------------------------------------------------------------ clouds
    def _new_cloud(self, x: float | None = None) -> Cloud:
        big = random.random() < 0.55
        return Cloud(
            x if x is not None else VIRTUAL_W + random.uniform(10, 260),
            random.uniform(20, VIRTUAL_H * 0.62),
            random.uniform(0.8, 2.4) if big else random.uniform(0.5, 1.4),
            random.uniform(0.08, 0.30),
            random.randint(90, 210),
            big,
        )

    def _spawn_initial(self) -> None:
        self.clouds = [self._new_cloud(random.uniform(-100, VIRTUAL_W)) for _ in range(9)]

    # ------------------------------------------------------------------ frame
    def set_theme(self, theme: Theme) -> None:
        self.theme = theme

    def update(self, dt: float, speed: float) -> None:
        self.offset = (self.offset + speed * 0.18 * dt) % VIRTUAL_W
        for cloud in self.clouds:
            cloud.x -= speed * cloud.speed * dt
            if cloud.x < -220:
                fresh = self._new_cloud()
                cloud.x, cloud.y = fresh.x, fresh.y
                cloud.scale, cloud.speed = fresh.scale, fresh.speed
                cloud.alpha, cloud.big = fresh.alpha, fresh.big
        # smooth biome colour transition
        for i, target in enumerate(self.theme.tint):
            self.tint[i] += (target - self.tint[i]) * min(1.0, dt * 1.6)

    def draw(self, surface: pygame.Surface) -> None:
        sky = assets.image("background.png")
        x = -int(self.offset)
        surface.blit(sky, (x, 0))
        surface.blit(sky, (x + VIRTUAL_W, 0))

        for cloud in self.clouds:
            name = "puffLarge.png" if cloud.big else "puffSmall.png"
            puff = assets.scaled_by(name, cloud.scale)
            if cloud.alpha < 255:
                puff = puff.copy()
                puff.fill((255, 255, 255, cloud.alpha), special_flags=pygame.BLEND_RGBA_MULT)
            surface.blit(puff, (int(cloud.x), int(cloud.y)))

        tint = tuple(int(max(0, min(255, c))) for c in self.tint)
        if tint != (255, 255, 255):
            veil = pygame.Surface((VIRTUAL_W, VIRTUAL_H))
            veil.fill(tint)
            surface.blit(veil, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
