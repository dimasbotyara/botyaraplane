"""Main menu with an attract-mode flight running behind the buttons."""

from __future__ import annotations

import pygame

from .. import __version__
from ..assets import assets
from ..constants import (
    CUR_BLOCKED,
    ICON_AUDIO,
    ICON_GEAR,
    ICON_PLAY,
    ICON_POWER,
    ICON_QUESTION,
    INK,
    PAPER,
    VIRTUAL_H,
    VIRTUAL_W,
    WHITE,
    YELLOW,
)
from ..i18n import t
from ..ui import Button, IconButton, WidgetList, draw_soft_rect
from .base import Scene
from .common import Backdrop


class MenuScene(Scene):
    opaque = True
    music = "menu"

    def __init__(self, app) -> None:
        super().__init__(app)
        self.backdrop = Backdrop(app.settings.plane)
        self.widgets = WidgetList()
        self.time = 0.0
        self._build()

    # ------------------------------------------------------------------ build
    def _build(self) -> None:
        from .awards import AwardsScene
        from .hangar import HangarScene
        from .howto import HowToScene
        from .play import PlayScene
        from .records import RecordsScene
        from .settings_scene import SettingsScene

        app = self.app
        self.widgets.clear()

        play = Button(
            pygame.Rect(0, 0, 250, 58),
            lambda: t("menu.play"),
            lambda a: a.push(PlayScene(a)),
            icon=ICON_PLAY,
            role="heading",
        )
        play.rect.center = (VIRTUAL_W // 2, 228)
        self.widgets.add(play)

        grid = (
            (lambda: t("menu.hangar"), lambda a: a.push(HangarScene(a)),
             lambda: assets.scaled_by(f"Planes/plane{self.settings.plane}1.png", 0.24)),
            (lambda: t("menu.scores"), lambda a: a.push(RecordsScene(a)),
             lambda: assets.scaled_by("UI/medalGold.png", 0.17)),
            (lambda: t("menu.achievements"), lambda a: a.push(AwardsScene(a)),
             lambda: assets.scaled_by("starGold.png", 0.42)),
            (lambda: t("menu.howto"), lambda a: a.push(HowToScene(a)), ICON_QUESTION),
            (lambda: t("menu.settings"), lambda a: a.push(SettingsScene(a)), ICON_GEAR),
            (lambda: t("menu.quit"), lambda a: a.quit(), ICON_POWER),
        )
        for index, (label, action, icon) in enumerate(grid):
            column, row = index % 2, index // 2
            rect = pygame.Rect(0, 0, 158, 40)
            rect.center = (VIRTUAL_W // 2 + (-84 if column == 0 else 84), 284 + row * 46)
            self.widgets.add(Button(rect, label, action, icon=icon))

        self.mute_button = IconButton(
            pygame.Rect(VIRTUAL_W - 54, 12, 40, 40),
            lambda: CUR_BLOCKED if self.settings.muted else ICON_AUDIO,
            lambda a: a.audio.toggle_mute(),
        )
        self.widgets.add(self.mute_button)

    # ------------------------------------------------------------------ events
    def on_enter(self) -> None:
        self.backdrop.set_plane_color(self.settings.plane)

    def on_resume(self) -> None:
        self.backdrop.set_plane_color(self.settings.plane)
        self._build()

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.app.quit()
            return True
        return self.widgets.handle_event(event, self.app)

    def update(self, dt: float) -> None:
        self.time += dt
        self.backdrop.update(dt)
        self.widgets.update(dt)

    def cursor_kind(self) -> str:
        return self.widgets.hovered_cursor() or "pointer"

    # ------------------------------------------------------------------ draw
    def draw(self, surface: pygame.Surface) -> None:
        self.backdrop.draw(surface)
        self._draw_logo(surface)
        self._draw_badges(surface)
        self.widgets.draw(surface, self.app)
        self._draw_footer(surface)

    def _draw_logo(self, surface: pygame.Surface) -> None:
        # a dark plaque keeps the white letter sprites readable against the sky
        plaque = pygame.Rect(0, 0, 512, 116)
        plaque.center = (VIRTUAL_W // 2, 98)
        draw_soft_rect(surface, plaque.move(5, 7), (0, 0, 0, 70), radius=20)
        draw_soft_rect(surface, plaque, (34, 38, 62, 210), radius=20, border=3,
                       border_color=(*PAPER, 230))
        draw_soft_rect(surface, plaque.inflate(-14, -14), (0, 0, 0, 0), radius=14,
                       border=2, border_color=(*YELLOW, 90))
        for word, y in (("BOTYARA", 73), ("PLANE", 121)):
            self.fonts.draw(surface, word, (VIRTUAL_W // 2, y), "title", (174, 226, 245),
                            align="center", valign="center", bold=True, outline=INK,
                            outline_width=2, shadow=(12, 18, 32), shadow_offset=(3, 4),
                            scale=self.fonts.fit_scale(word, "title", 450, bold=True))
        tagline = t("menu.tagline")
        self.fonts.draw(
            surface, tagline, (VIRTUAL_W // 2, 170), "body", WHITE,
            align="center", outline=INK, outline_width=2,
            scale=self.fonts.fit_scale(tagline, "body", 440),
        )

    def _draw_badges(self, surface: pygame.Surface) -> None:
        best = self.profile.best_overall
        stars = self.profile.stars
        badge = pygame.Rect(12, 12, 168, 62)
        draw_soft_rect(surface, badge, (*INK, 185), radius=10, border=2, border_color=PAPER)

        self.fonts.draw(surface, t("common.best"), (badge.x + 14, badge.y + 12), "tiny", PAPER,
                        scale=self.fonts.fit_scale(t("common.best"), "tiny", 84))
        self.fonts.draw(surface, str(best), (badge.right - 14, badge.y + 7), "body", YELLOW,
                        align="right", bold=True)
        star = assets.scaled_by("starGold.png", 0.46)
        surface.blit(star, (badge.x + 12, badge.y + 34))
        self.fonts.draw(surface, t("common.stars"), (badge.x + 36, badge.y + 38), "tiny", PAPER,
                        scale=self.fonts.fit_scale(t("common.stars"), "tiny", 74))
        self.fonts.draw(surface, str(stars), (badge.right - 14, badge.y + 34), "body", WHITE,
                        align="right", bold=True)

    def _draw_footer(self, surface: pygame.Surface) -> None:
        self.fonts.draw(
            surface, f"v{__version__}", (12, VIRTUAL_H - 20), "tiny", WHITE,
            outline=INK, outline_width=1,
        )
        self.fonts.draw(
            surface, "ART & SFX: KENNEY · CC0", (VIRTUAL_W - 12, VIRTUAL_H - 20), "tiny", WHITE,
            align="right", outline=INK, outline_width=1,
        )
