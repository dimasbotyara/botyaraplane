"""Small sliding notifications (used for awards and hangar unlocks)."""

from __future__ import annotations

from dataclasses import dataclass, field

import pygame

from ..assets import assets
from ..constants import INK, INK_SOFT, VIRTUAL_W, YELLOW
from .widgets import draw_soft_rect

TOAST_W = 268
TOAST_H = 54
LIFETIME = 3.4


@dataclass
class Toast:
    title: str
    subtitle: str = ""
    icon: int | None = None
    age: float = 0.0
    slide: float = 0.0
    color: tuple[int, int, int] = field(default=YELLOW)


class ToastStack:
    def __init__(self) -> None:
        self.items: list[Toast] = []

    def push(self, title: str, subtitle: str = "", icon: int | None = None, color=YELLOW) -> None:
        self.items.append(Toast(title, subtitle, icon, color=color))
        del self.items[:-4]

    def clear(self) -> None:
        self.items.clear()

    def update(self, dt: float) -> None:
        for toast in list(self.items):
            toast.age += dt
            # slide in fast, hold, slide out
            if toast.age < LIFETIME - 0.45:
                toast.slide += (1.0 - toast.slide) * min(1.0, dt * 9.0)
            else:
                toast.slide += (0.0 - toast.slide) * min(1.0, dt * 9.0)
            if toast.age > LIFETIME:
                self.items.remove(toast)

    def draw(self, surface: pygame.Surface, app, layout: tuple[int, int, int] | None = None) -> None:
        """Draw the stack.

        ``layout`` is ``(right_edge, top, width)`` so a scene can tuck the column
        somewhere it will not cover its own panels (see the game-over screen).
        """
        right, y, width = layout or (VIRTUAL_W - 10, 14, TOAST_W)
        for toast in self.items:
            x = right - int(width * toast.slide)
            rect = pygame.Rect(x, y, width, TOAST_H)
            draw_soft_rect(surface, rect.move(3, 4), (0, 0, 0, 90), radius=10)
            draw_soft_rect(surface, rect, (*toast.color, 245), radius=10, border=3, border_color=INK)
            text_x = rect.x + 16
            if toast.icon is not None:
                icon = assets.tile_inverted(toast.icon, 2)
                surface.blit(icon, (rect.x + 10, rect.centery - 16))
                text_x = rect.x + 48
            text_w = rect.right - 12 - text_x
            single = not toast.subtitle
            app.fonts.draw(
                surface, toast.title, (text_x, rect.y + (18 if single else 10)), "tiny", INK,
                bold=True, scale=app.fonts.fit_scale(toast.title, "tiny", text_w, bold=True),
            )
            if toast.subtitle:
                app.fonts.draw(
                    surface, toast.subtitle, (text_x, rect.y + 28), "tiny", INK_SOFT,
                    scale=app.fonts.fit_scale(toast.subtitle, "tiny", text_w),
                )
            y += TOAST_H + 8
