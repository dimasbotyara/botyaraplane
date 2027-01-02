"""Flight-only visual effects and their small data types.

The mixin keeps the rendering methods on ``PlayScene`` while this module owns
the code, so the simulation and the existing scene API stay independent.
"""

from __future__ import annotations

import math

import pygame

from .. import paths
from ..assets import assets
from ..constants import ICON_HOURGLASS, ICON_MAGNET, ICON_SHIELD_FULL, INK, VIRTUAL_H, VIRTUAL_W, WHITE
from ..i18n import t

POWER_ICONS = {
    "shield": (ICON_SHIELD_FULL,),
    "slowmo": ICON_HOURGLASS,
    "magnet": (ICON_MAGNET,),
}
POWER_COLORS = {
    "shield": (120, 200, 255),
    "slowmo": (190, 160, 255),
    "magnet": (255, 190, 90),
}
EMOTE_SIZE = 40


class FloatingText:
    __slots__ = ("text", "x", "y", "life", "color", "role")

    def __init__(self, text: str, x: float, y: float, color=WHITE, role: str = "body") -> None:
        self.text = text
        self.x = x
        self.y = y
        self.life = 1.1
        self.color = color
        self.role = role


class ActiveEmote:
    """A brief decorative reaction that rides along with the plane."""

    __slots__ = ("name", "dx", "dy", "rise", "life", "duration", "style")

    def __init__(self, name: str, dx: float, dy: float, style: int) -> None:
        self.name = name
        self.dx = dx            # offset from the plane, captured at spawn
        self.dy = dy
        self.rise = 0.0         # gentle float-up accumulated over the lifetime
        self.life = 3.0
        self.duration = 3.0
        self.style = style



class PlayEffectsMixin:
    """Rendering hooks mixed into :class:`PlayScene`."""

    def _draw_ghost(self, surface: pygame.Surface) -> None:
        if not self.settings.ghost or self.ghost_plane is None or not self.ghost_path:
            return
        if self.ghost_time > self.ghost_path[-1][0]:
            return
        sprite = self.ghost_plane.rotated()
        ghost = assets.tinted(sprite, (110, 160, 255, 90))
        surface.blit(ghost, sprite.get_rect(center=(int(self.ghost_plane.x), int(self.ghost_plane.y))))

    def _draw_floaters(self, surface: pygame.Surface) -> None:
        for floater in self.floaters:
            alpha = max(0.0, min(1.0, floater.life / 1.1))
            text = self.fonts.render(
                floater.text, floater.role, floater.color, outline=INK, outline_width=2, bold=True
            )
            opacity = max(0, min(255, int(255 * alpha) // 16 * 16))
            ghost = assets.tinted(text, (255, 255, 255, opacity))
            surface.blit(ghost, ghost.get_rect(center=(int(floater.x), int(floater.y))))

    def _emote_center(self, emote: ActiveEmote) -> tuple[int, int]:
        """Emotes ride the plane: spawn offset plus the gentle float-up."""
        return (
            int(self.plane.x + emote.dx),
            int(self.plane.y + emote.dy - emote.rise),
        )

    def _draw_emotes(self, surface: pygame.Surface) -> None:
        for emote in self.emotes:
            key = (emote.style, emote.name)
            sprite = self._emote_cache.get(key)
            if sprite is None:
                source = assets.image(paths.EMOTES / f"Style {emote.style}" / f"{emote.name}.png")
                # Nearest-neighbour scaling keeps the pack's pixel art sharp.
                sprite = pygame.transform.scale(source, (EMOTE_SIZE, EMOTE_SIZE))
                self._emote_cache[key] = sprite
            age = emote.duration - emote.life
            fade_in = min(1.0, age / 0.3)
            fade_out = min(1.0, emote.life / 0.45)
            alpha = max(0, min(255, int(255 * min(fade_in, fade_out))))
            # Bake the fade into the per-pixel alpha: surface-level set_alpha
            # shows up as a dark box on some pygame builds.
            faded = assets.tinted(sprite, (255, 255, 255, alpha))
            surface.blit(faded, faded.get_rect(center=self._emote_center(emote)))

    def _draw_ready(self, surface: pygame.Surface) -> None:
        banner = assets.scaled_by("UI/textGetReady.png", 0.8)
        bob = math.sin(self.hint_phase * 3.0) * 4
        surface.blit(banner, banner.get_rect(center=(VIRTUAL_W // 2, 150 + bob)))

        hand = assets.image("UI/tap.png") if int(self.hint_phase * 3) % 2 else assets.image("UI/tapTick.png")
        surface.blit(hand, hand.get_rect(center=(int(self.plane.x + 70), int(self.plane.y + 60))))
        self.fonts.draw(
            surface, t("play.tap"), (VIRTUAL_W // 2, VIRTUAL_H - 110), "body", WHITE,
            align="center", outline=INK, outline_width=2,
        )
