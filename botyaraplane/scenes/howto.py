"""How to fly — controls, rules and credits."""

from __future__ import annotations

import math

import pygame

from .. import paths
from ..assets import assets
from ..constants import (
    ICON_HOURGLASS,
    ICON_SHIELD_FULL,
    ICON_MAGNET,
    INK,
    INK_SOFT,
    PAPER_DARK,
    VIRTUAL_H,
    VIRTUAL_W,
    WHITE,
    YELLOW,
)
from ..i18n import t
from ..ui import draw_soft_rect
from .common import OverlayScene

LINES = (
    ("howto.l1", "controls"),
    ("howto.l2", None),
    ("howto.l3", None),
    ("howto.l4", None),
    ("howto.l5", "star"),
    ("howto.l6", None),
    ("howto.l7", "power"),
    ("howto.l8", None),
    ("howto.l9", None),
)


class HowToScene(OverlayScene):
    title_key = "howto.title"
    panel = pygame.Rect(40, 40, VIRTUAL_W - 80, VIRTUAL_H - 84)

    def draw_content(self, surface: pygame.Surface) -> None:
        panel = self.panel
        box = pygame.Rect(panel.x + 24, panel.y + 52, panel.w - 48, panel.h - 128)
        draw_soft_rect(surface, box, (*PAPER_DARK, 100), radius=12)

        y = box.y + 12
        for key, marker in LINES:
            text = t(key)
            text_x = box.x + (100 if marker == "controls" else 64)
            self.fonts.draw(surface, text, (text_x, y), "body", INK,
                            scale=self.fonts.fit_scale(text, "body", box.right - text_x - 12))
            if marker == "controls":
                # Kenney's input-prompt keycaps make the take-off controls clear
                # at a glance (the accompanying line also spells out SPACE/W/UP).
                space = pygame.Surface((48, 16), pygame.SRCALPHA)
                for segment, tile_index in enumerate((235, 236, 237)):
                    tile = assets.image(paths.INPUT_PROMPTS / f"tile_{tile_index:04d}.png")
                    space.blit(tile, (segment * 16, 0))
                key_w = assets.image(paths.INPUT_PROMPTS / "tile_0086.png")
                surface.blit(pygame.transform.scale(space, (48, 18)), (box.x + 8, y + 1))
                surface.blit(pygame.transform.scale(key_w, (22, 22)), (box.x + 62, y - 1))
            elif marker == "star":
                surface.blit(assets.scaled_by("starGold.png", 0.46), (box.x + 24, y - 2))
            elif marker == "power":
                bob = int(math.sin(self.time * 3) * 2)
                for i, icon in enumerate((ICON_SHIELD_FULL, ICON_HOURGLASS[0], ICON_MAGNET)):
                    glyph = assets.tile_inverted(icon)
                    surface.blit(glyph, (box.x + 8 + i * 17, y + bob))
            y += 25

        plane = assets.scaled_by(f"Planes/plane{self.settings.plane}1.png", 0.62)
        drift = (self.time * 70) % (box.w + 140) - 70
        surface.blit(plane, (box.x + drift, box.bottom - 46 + math.sin(self.time * 2) * 5))

        credits = t("howto.credits")
        self.fonts.draw(
            surface, credits, (panel.right - 24, panel.bottom - 36), "tiny", INK_SOFT,
            align="right", scale=self.fonts.fit_scale(credits, "tiny", panel.w - 220),
        )
