"""Settings screen with GAME / AUDIO / VIDEO / DATA tabs."""

from __future__ import annotations

import pygame

from ..constants import (
    DIFFICULTY_ORDER,
    ICON_AUDIO,
    ICON_EYE,
    ICON_GEAR,
    ICON_TRASH,
    INK,
    INK_SOFT,
    PAPER,
    VIRTUAL_H,
    VIRTUAL_W,
    YELLOW,
)
from ..i18n import LANGUAGE_NAMES, LANGUAGES, set_language, t
from ..settings import (
    DEFAULT_KEYBINDS,
    FONT_CHOICES,
    FONT_LABELS,
    KEYBIND_ACTIONS,
    MODE_CHOICES,
    PARTICLE_CHOICES,
    SCALE_CHOICES,
)
from ..ui import Button, OptionRow, SliderRow, TextRow, ToggleRow, WidgetList, draw_dim, draw_panel, draw_soft_rect
from .. import paths
from .common import OverlayScene

TABS = ("game", "audio", "video", "data", "controls")
TAB_LABELS = {
    "game": {"en": "GAME", "ru": "ИГРА"},
    "audio": {"en": "AUDIO", "ru": "ЗВУК"},
    "video": {"en": "VIDEO", "ru": "ЭКРАН"},
    "data": {"en": "DATA", "ru": "ДАННЫЕ"},
    "controls": {"en": "KEYS", "ru": "КЛАВИШИ"},
}
TAB_ICONS = {
    "game": ICON_GEAR, "audio": ICON_AUDIO, "video": ICON_EYE,
    "data": ICON_TRASH, "controls": ICON_GEAR,
}


class SettingsScene(OverlayScene):
    title_key = "settings.title"
    hint_key = "settings.hint"
    panel = pygame.Rect(46, 44, VIRTUAL_W - 92, VIRTUAL_H - 92)

    def __init__(self, app) -> None:
        self.tab = "game"
        self.rows = WidgetList()
        self.confirm: WidgetList | None = None
        self.flash_message = ""
        self.flash_timer = 0.0
        self.capture_action: str | None = None
        super().__init__(app)

    # ------------------------------------------------------------------ build
    def build(self) -> None:
        self._build_tabs()
        self._build_rows()

    def _build_tabs(self) -> None:
        width = 128
        total = width * len(TABS) + 8 * (len(TABS) - 1)
        x = self.panel.centerx - total // 2
        for key in TABS:
            rect = pygame.Rect(x, self.panel.y + 18, width, 38)
            self.widgets.add(
                Button(
                    rect,
                    (lambda k=key: TAB_LABELS[k].get(self.settings.language, TAB_LABELS[k]["en"])),
                    (lambda a, k=key: self.switch_tab(k)),
                    icon=TAB_ICONS[key],
                )
            )
            x += width + 8

    def switch_tab(self, key: str) -> None:
        if key != self.tab:
            self.capture_action = None
            self.tab = key
            self.widgets.index = TABS.index(key)
            self._build_rows()

    def _row_rect(self, index: int) -> pygame.Rect:
        # Seven compact rows fit above the Back button without scrolling.
        compact = self.tab in ("game", "controls")
        spacing = 38 if compact else 44
        height = 32 if compact else 38
        return pygame.Rect(self.panel.x + 26, self.panel.y + 78 + index * spacing,
                           self.panel.w - 52, height)

    def _build_rows(self) -> None:
        self.rows.clear()
        settings = self.settings
        app = self.app

        def mark() -> None:
            settings.touch()

        if self.tab == "game":
            def set_language_value(value: str) -> None:
                settings.language = value
                set_language(value)
                mark()

            self.rows.add(OptionRow(
                self._row_rect(0), lambda: t("settings.language"), list(LANGUAGES),
                lambda: settings.language, set_language_value,
                lambda v: LANGUAGE_NAMES.get(v, v),
            ))
            self.rows.add(OptionRow(
                self._row_rect(1), lambda: t("settings.difficulty"), list(DIFFICULTY_ORDER),
                lambda: settings.difficulty,
                lambda v: (setattr(settings, "difficulty", v), mark()),
                lambda v: t(f"difficulty.{v}"),
            ))
            self.rows.add(OptionRow(
                self._row_rect(2), lambda: t("settings.mode"), list(MODE_CHOICES),
                lambda: settings.mode,
                lambda v: (setattr(settings, "mode", v), mark()),
                lambda v: t(f"mode.{v}"),
            ))
            self.rows.add(OptionRow(
                self._row_rect(3), lambda: t("settings.font"), list(FONT_CHOICES),
                lambda: settings.ui_font,
                lambda v: app.set_font_face(v),
                lambda v: FONT_LABELS.get(v, v),
            ))
            self.rows.add(OptionRow(
                self._row_rect(4), lambda: t("settings.particles"), list(PARTICLE_CHOICES),
                lambda: settings.particles,
                lambda v: (setattr(settings, "particles", v), mark()),
                lambda v: t(f"particles.{v}"),
            ))
            self.rows.add(ToggleRow(
                self._row_rect(5), lambda: t("settings.shake"),
                lambda: settings.screen_shake,
                lambda v: (setattr(settings, "screen_shake", v), mark()),
            ))
            self.rows.add(ToggleRow(
                self._row_rect(6), lambda: t("settings.flash"),
                lambda: settings.screen_flash,
                lambda v: (setattr(settings, "screen_flash", v), mark()),
            ))

        elif self.tab == "audio":
            def set_muted(value: bool) -> None:
                if value != settings.muted:
                    app.toggle_mute()
                else:
                    app.audio.apply_volumes()

            def volume_setter(name: str):
                def setter(value: float) -> None:
                    setattr(settings, name, round(value, 3))
                    app.audio.apply_volumes()
                    mark()
                return setter

            self.rows.add(SliderRow(self._row_rect(0), lambda: t("settings.master"),
                                    lambda: settings.master_volume, volume_setter("master_volume")))
            self.rows.add(SliderRow(self._row_rect(1), lambda: t("settings.music"),
                                    lambda: settings.music_volume, volume_setter("music_volume")))
            self.rows.add(SliderRow(self._row_rect(2), lambda: t("settings.sfx"),
                                    lambda: settings.sfx_volume, volume_setter("sfx_volume")))
            self.rows.add(ToggleRow(
                self._row_rect(3), lambda: t("settings.mute"),
                lambda: settings.muted, set_muted,
            ))

        elif self.tab == "video":
            def set_scale(value: int) -> None:
                settings.window_scale = value
                settings.window_size = None
                settings.fit_window = False
                settings.fullscreen = False
                mark()
                app.apply_display()

            def set_fit(value: bool) -> None:
                settings.fit_window = value
                settings.window_size = None
                settings.fullscreen = False
                mark()
                app.apply_display()

            def set_fullscreen(value: bool) -> None:
                # Use the same geometry-preserving path as F11. In particular,
                # leaving fullscreen must restore a manually resized window (or
                # fit-to-desktop), rather than silently falling back to scale 2.
                if value != settings.fullscreen:
                    app.toggle_fullscreen()
                else:
                    mark()

            self.rows.add(OptionRow(
                self._row_rect(0), lambda: t("settings.scale"), list(SCALE_CHOICES),
                lambda: settings.window_scale, set_scale,
                lambda v: (t("settings.custom_size") if settings.window_size is not None
                           else f"{v}X  ({800 * v}×{480 * v})"),
            ))
            self.rows.add(ToggleRow(
                self._row_rect(1), lambda: t("settings.fit_window"),
                lambda: settings.fit_window, set_fit,
            ))
            self.rows.add(ToggleRow(
                self._row_rect(2), lambda: t("settings.fullscreen"),
                lambda: settings.fullscreen, set_fullscreen,
            ))
            self.rows.add(ToggleRow(
                self._row_rect(3), lambda: t("settings.cursor"),
                lambda: settings.custom_cursor,
                lambda v: (setattr(settings, "custom_cursor", v), app.cursor.set_enabled(v), mark()),
            ))
            self.rows.add(ToggleRow(
                self._row_rect(4), lambda: t("settings.fps"),
                lambda: settings.show_fps,
                lambda v: (setattr(settings, "show_fps", v), mark()),
            ))
            self.rows.add(ToggleRow(
                self._row_rect(5), lambda: t("settings.ghost"),
                lambda: settings.ghost,
                lambda v: (setattr(settings, "ghost", v), mark()),
            ))

        elif self.tab == "controls":
            labels = {"flap": "settings.flap", "pause": "settings.pause", "mute": "settings.mute"}
            for index, action in enumerate(KEYBIND_ACTIONS):
                self.rows.add(Button(
                    self._row_rect(index),
                    lambda a=action: (t("settings.press_key") if self.capture_action == a
                                      else f"{t(labels[a])}: {self._key_label(a)}"),
                    lambda app, a=action: self.begin_capture(a),
                ))
            self.rows.add(TextRow(self._row_rect(3), lambda: t("settings.key_hint"), lambda: ""))
            self.rows.add(Button(
                self._row_rect(4), lambda: t("settings.reset_keys"),
                lambda app: self.reset_keys(),
            ))

        else:  # data
            profile = self.profile
            self.rows.add(TextRow(self._row_rect(0), lambda: t("stats.games"), lambda: str(profile.games)))
            self.rows.add(TextRow(self._row_rect(1), lambda: t("stats.stars"), lambda: str(profile.total_stars)))
            self.rows.add(TextRow(self._row_rect(2), lambda: t("common.best"), lambda: str(profile.best_overall)))
            reset = Button(
                pygame.Rect(self.panel.centerx - 130, self.panel.y + 78 + 3 * 44 + 10, 260, 44),
                lambda: t("settings.reset"),
                lambda a: self.ask_reset(),
                icon=ICON_TRASH,
            )
            self.rows.add(reset)

    # ------------------------------------------------------------------ key capture
    def _key_label(self, action: str) -> str:
        key = self.settings.keybinds.get(action, DEFAULT_KEYBINDS[action])
        return pygame.key.name(key).upper()

    def begin_capture(self, action: str) -> None:
        self.capture_action = action
        self.audio.suppress_hover()

    def reset_keys(self) -> None:
        self.settings.keybinds = dict(DEFAULT_KEYBINDS)
        self.settings.touch()
        self.capture_action = None
        self._build_rows()

    # ------------------------------------------------------------------ reset flow
    def ask_reset(self) -> None:
        self.confirm = WidgetList()
        box = pygame.Rect(0, 0, 360, 170)
        box.center = (VIRTUAL_W // 2, VIRTUAL_H // 2)
        self.confirm_box = box
        yes = Button(pygame.Rect(box.x + 36, box.bottom - 66, 130, 44),
                     lambda: t("common.yes"), lambda a: self.do_reset())
        no = Button(pygame.Rect(box.right - 166, box.bottom - 66, 130, 44),
                    lambda: t("common.no"), lambda a: self.cancel_reset())
        self.confirm.add(no)
        self.confirm.add(yes)
        self.confirm.index = 0

    def cancel_reset(self) -> None:
        self.confirm = None
        self.audio.suppress_hover()

    def do_reset(self) -> None:
        self.profile.reset()
        self.settings.plane = "Blue"
        self.settings.touch()
        self.settings.save()
        self.confirm = None
        self.audio.suppress_hover()
        self.flash_message = t("settings.reset_done")
        self.flash_timer = 2.5
        self.audio.play("ui_back", 0.9)
        self._build_rows()

    # ------------------------------------------------------------------ frame
    def handle_event(self, event: pygame.event.Event) -> bool:
        if self.capture_action is not None:
            if event.type == pygame.KEYDOWN:
                if getattr(event, "repeat", False):
                    return True
                if event.key == pygame.K_ESCAPE:
                    self.capture_action = None
                else:
                    self.settings.bind(self.capture_action, event.key)
                    self.audio.play("ui_toggle", 0.7)
                    self.capture_action = None
                self._build_rows()
                return True
            if event.type == pygame.MOUSEBUTTONDOWN:
                self.capture_action = None
                self._build_rows()
                return True
        if self.confirm is not None:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.cancel_reset()
                return True
            return self.confirm.handle_event(event, self.app)
        # The rows and tabs have separate widget lists. Route Tab explicitly so
        # keyboard users can always leave the Audio tab as well as mouse users.
        if event.type == pygame.KEYDOWN and event.key == pygame.K_TAB:
            direction = -1 if event.mod & pygame.KMOD_SHIFT else 1
            self.switch_tab(TABS[(TABS.index(self.tab) + direction) % len(TABS)])
            self.audio.play("ui_move", 0.5)
            return True
        if self.rows.handle_event(event, self.app):
            return True
        return super().handle_event(event)

    def update(self, dt: float) -> None:
        super().update(dt)
        self.rows.update(dt)
        if self.confirm is not None:
            self.confirm.update(dt)
        self.flash_timer = max(0.0, self.flash_timer - dt)

    def cursor_kind(self) -> str:
        if self.confirm is not None:
            return self.confirm.hovered_cursor() or "pointer"
        return self.rows.hovered_cursor() or super().cursor_kind()

    # ------------------------------------------------------------------ draw
    def draw_content(self, surface: pygame.Surface) -> None:
        # mark the active tab with a chunky underline
        for index, key in enumerate(TABS):
            widget = self.widgets.widgets[index]
            if key == self.tab:
                marker = pygame.Rect(widget.rect.x + 6, widget.rect.bottom + 3, widget.rect.w - 12, 6)
                draw_soft_rect(surface, marker, INK, radius=3)
                draw_soft_rect(surface, marker.inflate(-6, -2), YELLOW, radius=2)
            else:
                draw_soft_rect(surface, widget.rect, (20, 20, 30, 70), radius=6)
        self.rows.draw(surface, self.app)

        if self.tab == "data":
            self.fonts.draw(
                surface, str(paths.data_dir()),
                (self.panel.centerx, self.panel.bottom - 74), "tiny", INK_SOFT,
                align="center",
                scale=self.fonts.fit_scale(str(paths.data_dir()), "tiny", self.panel.w - 80),
            )
        if self.flash_timer > 0:
            self.fonts.draw(
                surface, self.flash_message, (self.panel.centerx, self.panel.bottom - 52),
                "body", (200, 80, 70), align="center", bold=True,
            )

        if self.confirm is not None:
            self._draw_confirm(surface)

    def _draw_confirm(self, surface: pygame.Surface) -> None:
        draw_dim(surface, 170, (10, 12, 20))
        draw_panel(surface, self.confirm_box)
        self.fonts.draw(
            surface, t("settings.reset_q"),
            (self.confirm_box.centerx, self.confirm_box.y + 42), "body", INK,
            align="center", bold=True,
            scale=self.fonts.fit_scale(t("settings.reset_q"), "body", self.confirm_box.w - 48, bold=True),
        )
        self.confirm.draw(surface, self.app)
