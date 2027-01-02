"""Shared scene building blocks: the animated backdrop, logo lettering, overlay base."""

from __future__ import annotations

import math
import random

import pygame

from ..assets import assets
from ..constants import (
    GROUND_H,
    ICON_LEFT,
    INK,
    INK_SOFT,
    PAPER,
    VIRTUAL_H,
    VIRTUAL_W,
    WHITE,
    YELLOW,
)
from ..i18n import t
from ..ui import Button, WidgetList, draw_dim, draw_panel, draw_soft_rect
from ..world import Background, Ground, ParticleSystem, Plane, theme_at
from .base import Scene


# --------------------------------------------------------------------------------------
# logo lettering built from the Kenney letter sprites
# --------------------------------------------------------------------------------------
def word_width(word: str, scale: float, spacing: int = 2) -> int:
    total = 0
    for char in word:
        sprite = assets.letter(char)
        if sprite is None:
            total += int(22 * scale)
            continue
        total += int(sprite.get_width() * scale) + spacing
    return max(0, total - spacing)


def draw_word(
    surface: pygame.Surface,
    word: str,
    center: tuple[int, int],
    scale: float = 0.7,
    *,
    wave: float = 0.0,
    amplitude: float = 5.0,
    spacing: int = 2,
    shadow: bool = True,
) -> pygame.Rect:
    """Draw a word with the cartoon letter sprites, optionally bobbing like a wave."""
    width = word_width(word, scale, spacing)
    x = center[0] - width // 2
    top, bottom = VIRTUAL_H, 0
    for index, char in enumerate(word):
        sprite = assets.letter(char)
        if sprite is None:
            x += int(22 * scale) + spacing
            continue
        scaled = assets.scaled_by(
            (
                f"Letters/letter{char.upper()}.png"
                if char.isalpha()
                else f"Numbers/number{char}.png"
            ),
            scale,
        )
        offset = math.sin(wave + index * 0.55) * amplitude
        y = int(center[1] - scaled.get_height() / 2 + offset)
        if shadow:
            ghost = assets.tinted(scaled, (0, 0, 0, 90))
            surface.blit(ghost, (x + 3, y + 5))
        surface.blit(scaled, (x, y))
        top = min(top, y)
        bottom = max(bottom, y + scaled.get_height())
        x += scaled.get_width() + spacing
    return pygame.Rect(center[0] - width // 2, top, width, max(0, bottom - top))


# --------------------------------------------------------------------------------------
# attract-mode scenery
# --------------------------------------------------------------------------------------
class Backdrop:
    """Scrolling scenery with an autopilot plane — used behind the menus."""

    def __init__(self, plane_color: str = "Blue") -> None:
        self.theme_index = random.randrange(5)
        theme = theme_at(self.theme_index)
        self.background = Background(theme)
        self.ground = Ground(theme)
        self.particles = ParticleSystem(0.7)
        self.plane = Plane(plane_color)
        self.plane.x = -90.0
        self.plane.y = VIRTUAL_H * 0.35
        self.plane.state = "idle"
        self.speed = 120.0
        self.timer = 0.0
        self.theme_timer = 0.0
        self.flight_phase = random.uniform(0, 6.0)

    def set_plane_color(self, color: str) -> None:
        self.plane.set_color(color)

    def update(self, dt: float) -> None:
        self.timer += dt
        self.theme_timer += dt
        if self.theme_timer > 14.0:
            self.theme_timer = 0.0
            self.theme_index += 1
            theme = theme_at(self.theme_index)
            self.background.set_theme(theme)
            self.ground.set_theme(theme)

        self.background.update(dt, self.speed)
        self.ground.update(dt, self.speed)

        # the demo plane drifts across the screen on a lazy sine path
        self.flight_phase += dt
        self.plane.x += 92.0 * dt
        if self.plane.x > VIRTUAL_W + 120:
            self.plane.x = -120.0
            self.plane.y = random.uniform(90, VIRTUAL_H * 0.55)
        self.plane.y += math.sin(self.flight_phase * 1.3) * 26.0 * dt
        self.plane.angle = math.sin(self.flight_phase * 1.3 + 1.2) * 9.0
        self.plane.frame_time += dt
        if random.random() < dt * 9:
            from ..constants import PLANE_TRAILS
            self.particles.puff(self.plane.x - 28, self.plane.y + 12, 1, speed=25,
                                color=PLANE_TRAILS.get(self.plane.color, WHITE))
        self.particles.update(dt, self.speed * 0.4)

    def draw(self, surface: pygame.Surface) -> None:
        self.background.draw(surface)
        self.particles.draw(surface)
        self.plane.draw(surface)
        self.ground.draw(surface)


# --------------------------------------------------------------------------------------
# generic overlay screen (settings / hangar / records / awards / how-to-fly)
# --------------------------------------------------------------------------------------
class OverlayScene(Scene):
    opaque = False
    update_below = True
    title_key = ""
    panel = pygame.Rect(54, 34, VIRTUAL_W - 108, VIRTUAL_H - 76)
    dim_alpha = 150
    show_back_button = True
    hint_key = ""

    def __init__(self, app) -> None:
        super().__init__(app)
        self.widgets = WidgetList()
        self.time = 0.0
        self.build()
        if self.show_back_button:
            self.back_button = Button(
                pygame.Rect(self.panel.x + 18, self.panel.bottom - 56, 150, 42),
                lambda: t("common.back"),
                lambda app: self.close(),
                icon=ICON_LEFT,
            )
            self.widgets.add(self.back_button)

    # -- to override -------------------------------------------------------
    def build(self) -> None:
        """Create widgets here."""

    def draw_content(self, surface: pygame.Surface) -> None:
        """Draw everything that is not a widget."""

    # -- plumbing ----------------------------------------------------------
    def close(self) -> None:
        self.audio.play("ui_back", 0.8)
        self.settings.save_if_dirty()
        self.app.pop()

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            self.close()
            return True
        return self.widgets.handle_event(event, self.app)

    def update(self, dt: float) -> None:
        self.time += dt
        self.widgets.update(dt)

    def cursor_kind(self) -> str:
        return self.widgets.hovered_cursor() or "pointer"

    def draw(self, surface: pygame.Surface) -> None:
        draw_dim(surface, self.dim_alpha)
        draw_panel(surface, self.panel)
        if self.title_key:
            title = t(self.title_key)
            banner = pygame.Rect(0, 0, min(self.panel.w - 60, max(220, len(title) * 20)), 44)
            banner.midtop = (self.panel.centerx, self.panel.y - 18)
            draw_soft_rect(surface, banner, (*INK, 235), radius=12, border=3, border_color=PAPER)
            self.fonts.draw(
                surface, title, banner.center, "heading", YELLOW,
                align="center", valign="center", bold=True,
                scale=self.fonts.fit_scale(title, "heading", banner.w - 24, bold=True),
            )
        self.draw_content(surface)
        self.widgets.draw(surface, self.app)
        if self.hint_key:
            self.fonts.draw(
                surface, t(self.hint_key),
                (self.panel.right - 18, self.panel.bottom - 34),
                "tiny", INK_SOFT, align="right",
            )
