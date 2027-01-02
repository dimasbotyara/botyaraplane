"""The scrolling ground strip. Segments remember their biome so changes slide in."""

from __future__ import annotations

from collections import deque

import pygame

from ..assets import assets
from ..constants import GROUND_H, VIRTUAL_H, VIRTUAL_W
from .themes import Theme, THEMES

SEGMENT_W = 808

#: column -> first opaque row, per ground bitmap (the strip has a hilly top edge)
_TOP_CACHE: dict[str, list[int]] = {}


def _heightmap(name: str) -> list[int]:
    """Silhouette of a ground bitmap: the visible surface offset for every column."""
    cached = _TOP_CACHE.get(name)
    if cached is None:
        image = assets.image(name)
        width, height = image.get_size()
        tops: list[int] = []
        for x in range(width):
            top = height
            for y in range(height):
                if image.get_at((x, y))[3] > 40:
                    top = y
                    break
            if top >= height:
                # fully transparent column (should not happen) — reuse the neighbour
                top = tops[-1] if tops else height - 1
            tops.append(top)
        _TOP_CACHE[name] = tops
        cached = tops
    return cached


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

    def top_at(self, x: float) -> float:
        """Visible ground surface at screen column ``x``, hills included.

        Decor and anything else that must *stand on* the terrain uses this
        instead of the flat ``top`` line (the bitmap silhouette varies by up
        to ~55 px between peaks and dips).
        """
        if not self.segments:
            return float(self.top)
        segment = self.segments[0]
        for candidate in self.segments:
            if candidate[0] > x:
                break
            segment = candidate  # right-most start not beyond x wins (matches draw order)
        name = segment[1]
        tops = _TOP_CACHE.get(name)
        if tops is None:
            tops = _heightmap(name)
        column = int(x - segment[0])
        column = max(0, min(len(tops) - 1, column))
        return float(self.top + tops[column])

    def draw(self, surface: pygame.Surface) -> None:
        for x, name in self.segments:
            surface.blit(assets.image(name), (int(x), self.top))

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(0, self.top + 14, VIRTUAL_W, GROUND_H)
