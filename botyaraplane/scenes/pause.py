"""Pause overlay — the flight freezes underneath."""

from __future__ import annotations

import pygame

from ..constants import (
    ICON_GEAR,
    ICON_HOME,
    ICON_PLAY,
    ICON_RESTART,
    INK,
    INK_SOFT,
    VIRTUAL_H,
    VIRTUAL_W,
)
from ..i18n import t
from ..ui import Button, WidgetList, draw_dim, draw_panel
from .base import Scene


class PauseScene(Scene):
    opaque = False
    update_below = False   # the game world holds its breath
    title_key = "play.paused"

    def __init__(self, app, play_scene) -> None:
        super().__init__(app)
        self.play = play_scene
        self.widgets = WidgetList()
        self.time = 0.0
        self.panel = pygame.Rect(0, 0, 304, 310)
        self.panel.center = (VIRTUAL_W // 2, VIRTUAL_H // 2 + 8)
        self._build()

    def _build(self) -> None:
        from .settings_scene import SettingsScene

        entries = (
            (lambda: t("play.resume"), lambda a: self.resume(), ICON_PLAY),
            (lambda: t("play.restart"), lambda a: self.restart(), ICON_RESTART),
            (lambda: t("menu.settings"), lambda a: a.push(SettingsScene(a)), ICON_GEAR),
            (lambda: t("play.to_menu"), lambda a: self.to_menu(), ICON_HOME),
        )
        for index, (label, action, icon) in enumerate(entries):
            rect = pygame.Rect(0, 0, 232, 46)
            rect.center = (self.panel.centerx, self.panel.y + 80 + index * 54)
            self.widgets.add(Button(rect, label, action, icon=icon))

    # ------------------------------------------------------------------ actions
    def resume(self) -> None:
        self.audio.play("unpause", 0.8)
        self.app.pop()

    def restart(self) -> None:
        from .play import PlayScene

        self.app.pop()
        self.app.replace(PlayScene(self.app))

    def to_menu(self) -> None:
        from .menu import MenuScene

        self.app.pop()
        self.app.replace(MenuScene(self.app))

    # ------------------------------------------------------------------ frame
    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.KEYDOWN and event.key in self.settings.keys_for("pause"):
            if not getattr(event, "repeat", False):
                self.resume()
            return True
        return self.widgets.handle_event(event, self.app)

    def update(self, dt: float) -> None:
        self.time += dt
        self.widgets.update(dt)

    def cursor_kind(self) -> str:
        return self.widgets.hovered_cursor() or "pointer"

    def draw(self, surface: pygame.Surface) -> None:
        draw_dim(surface, 160)
        draw_panel(surface, self.panel)
        self.fonts.draw(
            surface, t("play.paused"), (self.panel.centerx, self.panel.y + 22),
            "heading", INK, align="center", bold=True,
        )
        self.widgets.draw(surface, self.app)
        self.fonts.draw(
            surface, f"{t('common.score')} {self.play.score}",
            (self.panel.centerx, self.panel.bottom - 30), "tiny", INK_SOFT, align="center",
        )
