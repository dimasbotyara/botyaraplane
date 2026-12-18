"""Record table plus the lifetime flight log."""

from __future__ import annotations

import pygame

from ..assets import assets
from ..constants import (
    INK,
    INK_SOFT,
    PAPER_DARK,
    VIRTUAL_H,
    VIRTUAL_W,
    YELLOW,
)
from ..i18n import t
from ..ui import draw_soft_rect
from .common import OverlayScene

MEDAL_FOR_RANK = {0: "medalGold.png", 1: "medalSilver.png", 2: "medalBronze.png"}


def format_time(seconds: float) -> str:
    seconds = int(seconds)
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


class RecordsScene(OverlayScene):
    title_key = "scores.title"
    panel = pygame.Rect(46, 44, VIRTUAL_W - 92, VIRTUAL_H - 92)

    def draw_content(self, surface: pygame.Surface) -> None:
        panel = self.panel
        table = pygame.Rect(panel.x + 24, panel.y + 66, 384, panel.h - 134)
        draw_soft_rect(surface, table, (*PAPER_DARK, 110), radius=12)

        max_rows = max(1, (table.h - 16) // 33)
        records = self.profile.records[:max_rows]
        if not records:
            self.fonts.draw(surface, t("common.empty"), table.center, "body", INK_SOFT,
                            align="center", valign="center")
        else:
            y = table.y + 8
            for index, record in enumerate(records):
                row = pygame.Rect(table.x + 8, y, table.w - 16, 30)
                if index % 2 == 0:
                    draw_soft_rect(surface, row, (255, 255, 255, 60), radius=6)
                if index in MEDAL_FOR_RANK:
                    medal = assets.scaled_by(f"UI/{MEDAL_FOR_RANK[index]}", 0.22)
                    surface.blit(medal, (row.x + 4, row.centery - medal.get_height() // 2))
                else:
                    self.fonts.draw(surface, f"{index + 1}", (row.x + 16, row.centery), "tiny",
                                    INK_SOFT, align="center", valign="center")
                self.fonts.draw(surface, str(record["score"]), (row.x + 92, row.centery), "body",
                                INK, align="right", valign="center", bold=True)
                star = assets.scaled_by("starGold.png", 0.36)
                surface.blit(star, (row.x + 104, row.centery - 7))
                self.fonts.draw(surface, str(record.get("stars", 0)), (row.x + 126, row.centery),
                                "tiny", INK_SOFT, valign="center")
                plane = assets.scaled_by(f"Planes/plane{record.get('plane', 'Blue')}1.png", 0.28)
                surface.blit(plane, (row.x + 168, row.centery - 10))
                mode = t(f"difficulty.{record.get('difficulty', 'normal')}")
                self.fonts.draw(surface, mode, (row.x + 214, row.centery), "tiny", INK_SOFT,
                                valign="center")
                self.fonts.draw(surface, record.get("date", ""), (row.right - 10, row.centery),
                                "tiny", INK_SOFT, align="right", valign="center")
                y += 33

        # ---------------------------------------------------------- flight log
        stats = pygame.Rect(table.right + 18, table.y, panel.right - table.right - 42, table.h)
        draw_soft_rect(surface, stats, (*PAPER_DARK, 110), radius=12)
        self.fonts.draw(surface, t("scores.stats"), (stats.centerx, stats.y + 12), "body", INK,
                        align="center", bold=True,
                        scale=self.fonts.fit_scale(t("scores.stats"), "body", stats.w - 20, bold=True))

        profile = self.profile
        rows = (
            (t("stats.games"), str(profile.games)),
            (t("stats.score"), str(profile.total_score)),
            (t("stats.stars"), str(profile.total_stars)),
            (t("stats.distance"), f"{int(profile.total_distance)} M"),
            (t("stats.playtime"), format_time(profile.playtime)),
            (t("stats.perfect"), str(profile.perfects)),
            (t("stats.crashes"), str(profile.crashes)),
        )
        y = stats.y + 38
        for label, value in rows:
            self.fonts.draw(surface, label, (stats.x + 14, y), "tiny", INK_SOFT,
                            scale=self.fonts.fit_scale(label, "tiny", stats.w - 90))
            self.fonts.draw(surface, value, (stats.right - 14, y - 2), "tiny", INK, align="right",
                            bold=True)
            y += 24

        best = profile.best_overall
        badge = pygame.Rect(stats.x + 14, stats.bottom - 46, stats.w - 28, 36)
        draw_soft_rect(surface, badge, (*INK, 215), radius=10)
        self.fonts.draw(surface, t("common.best"), (badge.x + 12, badge.centery), "tiny",
                        (220, 212, 190), valign="center")
        self.fonts.draw(surface, str(best), (badge.right - 12, badge.centery), "heading", YELLOW,
                        align="right", valign="center", bold=True)
