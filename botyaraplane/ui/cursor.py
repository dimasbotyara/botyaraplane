"""Custom mouse cursor drawn from the Kenney pixel cursor pack."""

from __future__ import annotations

import pygame

from ..assets import assets
from ..constants import CUR_BLOCKED, CUR_GRAB, CUR_HAND, CUR_POINTER

#: kind -> (tile index, hotspot)
KINDS = {
    "pointer": (CUR_POINTER, (1, 1)),
    "hand": (CUR_HAND, (5, 1)),
    "grab": (CUR_GRAB, (5, 2)),
    "blocked": (CUR_BLOCKED, (8, 8)),
}


class Cursor:
    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled
        self.kind = "pointer"
        self.pressed = False
        self.visible = True
        self._applied: bool | None = None

    # ------------------------------------------------------------------ state
    def set_enabled(self, enabled: bool) -> None:
        self.enabled = enabled
        self.apply()

    def apply(self) -> None:
        """Hide the OS pointer only while our own cursor is being drawn."""
        want_system = not (self.enabled and self.visible)
        if self._applied != want_system:
            pygame.mouse.set_visible(want_system)
            self._applied = want_system

    def set_kind(self, kind: str) -> None:
        if kind in KINDS:
            self.kind = kind

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.pressed = True
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.pressed = False

    # ------------------------------------------------------------------ draw
    def draw(self, surface: pygame.Surface, pos: tuple[int, int] | None = None) -> None:
        self.apply()
        if not (self.enabled and self.visible) or not pygame.mouse.get_focused():
            return
        kind = self.kind
        if self.pressed and kind in ("pointer", "hand"):
            kind = "grab"
        index, hotspot = KINDS[kind]
        sprite = assets.tile(index)
        x, y = pos if pos is not None else pygame.mouse.get_pos()
        shadow = sprite.copy()
        shadow.fill((0, 0, 0, 90), special_flags=pygame.BLEND_RGBA_MULT)
        surface.blit(shadow, (x - hotspot[0] + 2, y - hotspot[1] + 2))
        surface.blit(sprite, (x - hotspot[0], y - hotspot[1]))
