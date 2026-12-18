"""Award gallery — twelve little goals to chase."""

from __future__ import annotations

import pygame

from ..achievements import AWARDS
from ..assets import assets
from ..constants import (
    ICON_LOCK,
    INK,
    INK_SOFT,
    PAPER,
    PAPER_DARK,
    VIRTUAL_H,
    VIRTUAL_W,
    YELLOW,
)
from ..i18n import achievement_text, t
from ..ui import draw_soft_rect
from .common import OverlayScene


class AwardsScene(OverlayScene):
    title_key = "awards.title"
    panel = pygame.Rect(32, 40, VIRTUAL_W - 64, VIRTUAL_H - 84)

    def draw_content(self, surface: pygame.Surface) -> None:
        panel = self.panel
        owned = set(self.profile.awards)
        progress = t("awards.progress", done=len(owned & {a.key for a in AWARDS}), total=len(AWARDS))
        self.fonts.draw(
            surface, progress, (panel.right - 22, panel.bottom - 36), "tiny", INK_SOFT,
            align="right",
        )

        columns, card_w, card_h, gap = 3, 228, 64, 9
        grid_w = columns * card_w + (columns - 1) * gap
        start_x = panel.centerx - grid_w // 2
        start_y = panel.y + 40

        for index, award in enumerate(AWARDS):
            column, row = index % columns, index // columns
            rect = pygame.Rect(start_x + column * (card_w + gap),
                               start_y + row * (card_h + gap), card_w, card_h)
            unlocked = award.key in owned
            draw_soft_rect(
                surface, rect,
                (*YELLOW, 230) if unlocked else (*PAPER_DARK, 120),
                radius=10, border=2, border_color=INK if unlocked else (150, 140, 126),
            )

            icon_box = pygame.Rect(rect.x + 7, rect.centery - 17, 34, 34)
            draw_soft_rect(surface, icon_box, (*INK, 225) if unlocked else (96, 90, 82, 190),
                           radius=8)
            glyph = assets.tile(award.icon if unlocked else ICON_LOCK, 2)
            surface.blit(glyph, glyph.get_rect(center=icon_box.center))

            name = achievement_text(award.key, "name")
            desc = achievement_text(award.key, "desc")
            text_x = rect.x + 50
            self.fonts.draw(surface, name, (text_x, rect.y + 9), "tiny",
                            INK if unlocked else (84, 78, 70), bold=True,
                            scale=self.fonts.fit_scale(name, "tiny", rect.w - 60, bold=True))
            lines = self.fonts.wrap(desc, "tiny", rect.w - 60)
            y = rect.y + 26
            for line in lines[:2]:
                self.fonts.draw(surface, line, (text_x, y), "tiny",
                                INK_SOFT if unlocked else (112, 104, 94))
                y += 15
