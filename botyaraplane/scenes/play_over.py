"""Game-over card and its result summary rendering."""

from __future__ import annotations

import math

import pygame

from ..assets import assets
from ..constants import INK, INK_SOFT, PAPER, VIRTUAL_W
from ..i18n import t
from ..ui import draw_dim, draw_panel, draw_soft_rect

OVER_NUMBER_SCALE = 0.43


class PlayOverMixin:
    """Game-over rendering methods mixed into :class:`PlayScene`."""

    # -- game over ---------------------------------------------------------
    def _draw_over(self, surface: pygame.Surface) -> None:
        ease = 1.0 - (1.0 - self.over_anim) ** 3
        draw_dim(surface, int(150 * ease))

        title = assets.scaled_by("UI/textGameOver.png", 0.72)
        surface.blit(title, title.get_rect(center=(VIRTUAL_W // 2, int(60 + 40 * (1 - ease)))))

        panel = pygame.Rect(0, 0, 438, 214)
        panel.center = (VIRTUAL_W // 2, int(236 + 60 * (1 - ease)))
        draw_panel(surface, panel)

        # medal on the left
        medal_center = (panel.x + 78, panel.y + 88)
        if self.medal:
            medal = assets.scaled_by(f"UI/medal{self.medal.capitalize()}.png", 0.74)
            surface.blit(medal, medal.get_rect(center=medal_center))
            caption = t("play.medal")
        else:
            circle = pygame.Rect(0, 0, 84, 84)
            circle.center = medal_center
            draw_soft_rect(surface, circle, (0, 0, 0, 40), radius=42)
            caption = t("play.no_medal")
        self.fonts.draw(surface, caption, (medal_center[0], panel.y + 140), "tiny", INK_SOFT,
                        align="center", scale=self.fonts.fit_scale(caption, "tiny", 132))

        # a thin rule splits the medal from the numbers
        rule = pygame.Rect(panel.x + 150, panel.y + 26, 2, panel.h - 74)
        draw_soft_rect(surface, rule, (0, 0, 0, 40), radius=1)

        # numbers on the right
        left = panel.x + 172
        right_edge = panel.right - 24
        self.fonts.draw(surface, t("common.score"), (left, panel.y + 30), "tiny", INK_SOFT)
        score_w = assets.hud_number_width(self.score, OVER_NUMBER_SCALE)
        self._draw_number(surface, self.score, (right_edge - score_w // 2, panel.y + 56),
                          OVER_NUMBER_SCALE)
        self.fonts.draw(surface, t("common.best"), (left, panel.y + 92), "tiny", INK_SOFT)
        best = self.profile.best_for(self.difficulty, self.mode)
        best_w = assets.hud_number_width(best, OVER_NUMBER_SCALE)
        self._draw_number(surface, best, (right_edge - best_w // 2, panel.y + 96),
                          OVER_NUMBER_SCALE)

        star = assets.scaled_by("starGold.png", 0.5)
        surface.blit(star, (left, panel.y + 126))
        self.fonts.draw(surface, f"+{self.stars}", (left + 30, panel.y + 128), "body", INK,
                        bold=True)

        # footer: the small print for this run
        strip = pygame.Rect(panel.x + 18, panel.bottom - 56, panel.w - 36, 38)
        draw_soft_rect(surface, strip, (0, 0, 0, 28), radius=9)
        minutes, seconds = divmod(int(self.run_time), 60)
        cells = (
            (t("play.f_distance"), f"{int(self.distance)} M"),
            (t("play.f_perfect"), str(self.perfects)),
            (t("play.f_time"), f"{minutes}:{seconds:02d}"),
            (t("play.f_biomes"), f"{len(self.biomes_seen)}/5"),
        )
        cell_w = strip.w // len(cells)
        for index, (label, value) in enumerate(cells):
            cx = strip.x + cell_w // 2 + index * cell_w
            if index:
                pygame.draw.rect(surface, (0, 0, 0, 40),
                                 pygame.Rect(strip.x + index * cell_w, strip.y + 7, 1, strip.h - 14))
            self.fonts.draw(surface, label, (cx, strip.y + 5), "tiny", INK_SOFT, align="center",
                            scale=self.fonts.fit_scale(label, "tiny", cell_w - 10))
            self.fonts.draw(surface, value, (cx, strip.y + 19), "tiny", INK, align="center",
                            bold=True, scale=self.fonts.fit_scale(value, "tiny", cell_w - 10, True))

        if self.is_record and self.score > 0:
            pulse = 0.5 + 0.5 * math.sin(self.hint_phase * 6)
            ribbon = pygame.Rect(0, 0, 236, 34)
            ribbon.center = (panel.centerx, panel.bottom - 2)
            draw_soft_rect(surface, ribbon, (*INK, 235), radius=10, border=3, border_color=PAPER)
            label = t("play.new_best")
            self.fonts.draw(
                surface, label, (ribbon.centerx, ribbon.centery), "body",
                (255, int(190 + 50 * pulse), 70), align="center", valign="center", bold=True,
                scale=self.fonts.fit_scale(label, "body", ribbon.w - 26, bold=True),
            )

        self.widgets.draw(surface, self.app)
