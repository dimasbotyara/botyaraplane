"""In-flight HUD rendering, kept separate from flight simulation."""

from __future__ import annotations

import pygame

from ..assets import assets
from ..constants import (
    ICON_SPARKLE, INK, POWERUP_DURATION, VIRTUAL_H, VIRTUAL_W, WHITE, YELLOW,
)
from ..i18n import t
from ..ui import draw_soft_rect
from ..world import theme_at
from .play_effects import POWER_COLORS, POWER_ICONS

HUD_NUMBER_SCALE = 0.56


class PlayHudMixin:
    """HUD methods mixed into :class:`PlayScene`."""

    # -- HUD ---------------------------------------------------------------
    def _draw_number(self, surface: pygame.Surface, value: int, center: tuple[int, int], scale: float) -> None:
        """Lay out Kenney fish-pack HUD digits with the game's soft drop shadow."""
        text = str(value)
        digits = [assets.hud_digit(char, scale) for char in text]
        if not digits:
            return
        gap = assets.hud_digit_gap(digits[0])
        total = sum(d.get_width() for d in digits) + gap * (len(digits) - 1)
        x = center[0] - total // 2
        baseline = center[1] + max(d.get_height() for d in digits) // 2
        for digit in digits:
            y = baseline - digit.get_height()
            ghost = assets.tinted(digit, (0, 0, 0, 110))
            surface.blit(ghost, (x + 3, y + 4))
            surface.blit(digit, (x, y))
            x += digit.get_width() + gap

    def _draw_hud(self, surface: pygame.Surface) -> None:
        if self.state in ("playing", "dying", "ready"):
            self._draw_number(surface, self.score, (VIRTUAL_W // 2, 54), HUD_NUMBER_SCALE)

        # stars + power-ups (top left)
        star = assets.scaled_by("starGold.png", 0.55)
        count = str(self.stars)
        chip = pygame.Rect(8, 8, 34 + self.fonts.measure(count, "body", True)[0] + 14, 32)
        draw_soft_rect(surface, chip, (*INK, 120), radius=9)
        surface.blit(star, (chip.x + 6, chip.centery - star.get_height() // 2))
        self.fonts.draw(surface, count, (chip.x + 36, chip.centery), "body", WHITE, bold=True,
                        valign="center")

        y = 48
        for kind, remaining in self.powers.items():
            self._draw_power_chip(surface, kind, (14, y), remaining / POWERUP_DURATION[kind])
            y += 30
        if self.plane.shield:
            self._draw_power_chip(surface, "shield", (14, y), 1.0)

        # biome + best (top right)
        theme = theme_at(self.theme_index)
        biome = t(f"biome.{theme.key}")
        best = max(self.profile.best_for(self.difficulty, self.mode), self.score)
        best_text = f"{t('common.best')} {best}"
        width = max(self.fonts.measure(biome, "tiny")[0],
                    self.fonts.measure(best_text, "tiny")[0]) + 20
        chip = pygame.Rect(VIRTUAL_W - 8 - width, 8, width, 38)
        draw_soft_rect(surface, chip, (*INK, 120), radius=9)
        self.fonts.draw(surface, biome, (chip.right - 10, chip.y + 6), "tiny", theme.accent,
                        align="right")
        self.fonts.draw(surface, best_text, (chip.right - 10, chip.y + 21), "tiny", YELLOW,
                        align="right")

        if self.settings.show_fps:
            label = f"{self.app.fps_value:.0f} FPS"
            chip = pygame.Rect(8, VIRTUAL_H - 28, self.fonts.measure(label, "tiny")[0] + 16, 20)
            draw_soft_rect(surface, chip, (*INK, 120), radius=7)
            self.fonts.draw(surface, label, chip.center, "tiny", WHITE, align="center",
                            valign="center")

    def _draw_power_chip(self, surface: pygame.Surface, kind: str, pos: tuple[int, int], ratio: float) -> None:
        color = POWER_COLORS.get(kind, WHITE)
        rect = pygame.Rect(pos[0], pos[1], 96, 24)
        draw_soft_rect(surface, rect, (*INK, 180), radius=8, border=2, border_color=color)
        icons = POWER_ICONS.get(kind, (ICON_SPARKLE,))
        icon = assets.tinted(assets.tile(icons[int(self.hint_phase * 3) % len(icons)]), (*color, 255))
        surface.blit(icon, (rect.x + 4, rect.y + 4))
        bar = pygame.Rect(rect.x + 24, rect.centery - 4, 64, 8)
        draw_soft_rect(surface, bar, (60, 60, 75), radius=4)
        fill = pygame.Rect(bar.x, bar.y, int(bar.w * max(0.0, min(1.0, ratio))), bar.h)
        if fill.w > 1:
            draw_soft_rect(surface, fill, color, radius=4)
