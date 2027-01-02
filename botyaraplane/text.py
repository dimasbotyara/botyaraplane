"""Pixel-font text rendering: role-based sizes, outlines, shadows, caching.

Every face is used at (a multiple of) its native pixel grid so the glyphs stay crisp:
Pixeloid 9, Departure Mono 11, monogram 16, Born2bSporty 12.  The role table below is
tuned so that all four faces end up with a comparable cap height for the same role.
"""

from __future__ import annotations

from functools import lru_cache

import pygame

from .assets import assets
from .constants import INK, WHITE

ROLES = ("tiny", "body", "heading", "title")

#: face -> role -> pixel size
ROLE_SIZES: dict[str, dict[str, int]] = {
    "pixeloid": {"tiny": 9, "body": 18, "heading": 27, "title": 36},
    "departure": {"tiny": 11, "body": 22, "heading": 33, "title": 44},
    "monogram": {"tiny": 16, "body": 32, "heading": 44, "title": 64},
    "sporty": {"tiny": 12, "body": 24, "heading": 36, "title": 48},
}

#: faces that ship a real bold cut
BOLD_FACE = {"pixeloid": "pixeloid_bold"}


@lru_cache(maxsize=16)
def _outline_offsets(width: int) -> tuple[tuple[int, int], ...]:
    return tuple(
        (dx, dy)
        for dx in range(-width, width + 1)
        for dy in range(-width, width + 1)
        if dx or dy
    )


class FontBook:
    """Resolves (role, bold) into a concrete font for the currently selected face."""

    def __init__(self, face: str = "pixeloid") -> None:
        self.face = face if face in ROLE_SIZES else "pixeloid"
        self._cache: dict[tuple, pygame.Surface] = {}

    # ------------------------------------------------------------------ setup
    def set_face(self, face: str) -> None:
        if face in ROLE_SIZES and face != self.face:
            self.face = face
            self._cache.clear()

    def size_for(self, role: str) -> int:
        return ROLE_SIZES[self.face].get(role, ROLE_SIZES[self.face]["body"])

    def font(self, role: str = "body", bold: bool = False, scale: float = 1.0) -> pygame.font.Font:
        face = BOLD_FACE.get(self.face, self.face) if bold else self.face
        size = max(6, round(self.size_for(role) * scale))
        return assets.font(face, size)

    def line_height(self, role: str = "body", bold: bool = False) -> int:
        return self.font(role, bold).get_height()

    def measure(self, text: str, role: str = "body", bold: bool = False) -> tuple[int, int]:
        return self.font(role, bold).size(text)

    # ------------------------------------------------------------------ render
    def render(
        self,
        text: str,
        role: str = "body",
        color: tuple[int, int, int] = WHITE,
        *,
        bold: bool = False,
        outline: tuple[int, int, int] | None = None,
        outline_width: int = 2,
        shadow: tuple[int, int, int] | None = None,
        shadow_offset: tuple[int, int] = (0, 2),
        scale: float = 1.0,
    ) -> pygame.Surface:
        key = (
            self.face, role, text, color, bold, outline, outline_width,
            shadow, shadow_offset, round(scale, 3),
        )
        cached = self._cache.get(key)
        if cached is not None:
            return cached

        font = self.font(role, bold, scale)
        base = font.render(text, False, color)

        pad_x = outline_width if outline else 0
        pad_y = outline_width if outline else 0
        extra_x = abs(shadow_offset[0]) if shadow else 0
        extra_y = abs(shadow_offset[1]) if shadow else 0
        surface = pygame.Surface(
            (base.get_width() + pad_x * 2 + extra_x, base.get_height() + pad_y * 2 + extra_y),
            pygame.SRCALPHA,
        )

        if shadow:
            ghost = font.render(text, False, shadow)
            surface.blit(ghost, (pad_x + shadow_offset[0], pad_y + shadow_offset[1]))
        if outline:
            ring = font.render(text, False, outline)
            w = outline_width
            for dx, dy in _outline_offsets(w):
                surface.blit(ring, (pad_x + dx, pad_y + dy))
        surface.blit(base, (pad_x, pad_y))

        if len(self._cache) > 900:
            self._cache.clear()
        self._cache[key] = surface
        return surface

    # ------------------------------------------------------------------ draw
    def draw(
        self,
        target: pygame.Surface,
        text: str,
        pos: tuple[float, float],
        role: str = "body",
        color: tuple[int, int, int] = WHITE,
        *,
        align: str = "left",
        valign: str = "top",
        **kwargs,
    ) -> pygame.Rect:
        surface = self.render(text, role, color, **kwargs)
        rect = surface.get_rect()
        if align == "center":
            rect.centerx = int(pos[0])
        elif align == "right":
            rect.right = int(pos[0])
        else:
            rect.left = int(pos[0])
        if valign == "center":
            rect.centery = int(pos[1])
        elif valign == "bottom":
            rect.bottom = int(pos[1])
        else:
            rect.top = int(pos[1])
        target.blit(surface, rect)
        return rect

    def draw_outlined(
        self,
        target: pygame.Surface,
        text: str,
        pos: tuple[float, float],
        role: str = "body",
        color: tuple[int, int, int] = WHITE,
        outline: tuple[int, int, int] = INK,
        **kwargs,
    ) -> pygame.Rect:
        return self.draw(target, text, pos, role, color, outline=outline, **kwargs)

    # ------------------------------------------------------------------ helpers
    def fit_scale(self, text: str, role: str, max_width: int, bold: bool = False) -> float:
        """Shrink factor so ``text`` fits into ``max_width`` (never grows above 1.0)."""
        width = self.measure(text, role, bold)[0]
        if width <= max_width or width == 0:
            return 1.0
        return max(0.4, max_width / width)

    def wrap(self, text: str, role: str, max_width: int, bold: bool = False) -> list[str]:
        font = self.font(role, bold)
        words = text.split(" ")
        lines: list[str] = []
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if current and font.size(candidate)[0] > max_width:
                lines.append(current)
                current = word
            else:
                current = candidate
        if current:
            lines.append(current)
        return lines
