"""The scrolling ground strip. Segments remember their biome so changes slide in."""

from __future__ import annotations

from collections import deque

import pygame

from ..assets import assets
from ..constants import GROUND_H, VIRTUAL_H, VIRTUAL_W
from .themes import Theme, THEMES

SEGMENT_W = 808


class Ground:
    def __init__(self, theme: Theme = THEMES[0]) -> None:
        self.theme = theme
        self.top = VIRTUAL_H - GROUND_H
        self.segments: deque[list] = deque()  # [x, image_name]
        x = 0.0
        while x < VIRTUAL_W + SEGMENT_W:
            self.segments.append([x, theme.ground])
            x += SEGMENT_W - 8

    def set_theme(self, theme: Theme) -> None:
        self.theme = theme

    def update(self, dt: float, speed: float) -> None:
        for segment in self.segments:
            segment[0] -= speed * dt
        while self.segments and self.segments[0][0] + SEGMENT_W < -8:
            self.segments.popleft()
        while not self.segments or self.segments[-1][0] < VIRTUAL_W:
            last = self.segments[-1][0] if self.segments else 0.0
            self.segments.append([last + SEGMENT_W - 8, self.theme.ground])

    def draw(self, surface: pygame.Surface) -> None:
        for x, name in self.segments:
            surface.blit(assets.image(name), (int(x), self.top))

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(0, self.top + 14, VIRTUAL_W, GROUND_H)
