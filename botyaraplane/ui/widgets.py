"""Buttons, option rows, sliders and toggles — keyboard and mouse friendly."""

from __future__ import annotations

from functools import lru_cache
from typing import Callable, Iterable, Sequence

import pygame

from ..assets import assets
from ..constants import (
    ICON_CHEVRON_LEFT,
    ICON_CHEVRON_RIGHT,
    INK,
    INK_SOFT,
    PAPER,
    PAPER_DARK,
    WHITE,
    YELLOW,
    YELLOW_DARK,
)
from .. import paths

PANEL_IMG = paths.UI / "UIbg.png"
BUTTON_IMG = paths.UI / "buttonLarge.png"
BUTTON_SMALL_IMG = paths.UI / "buttonSmall.png"


IconSpec = "int | pygame.Surface | Callable[[], int | pygame.Surface]"


def resolve_icon(icon, scale: int = 1) -> pygame.Surface:
    """Turn an icon spec into a surface: a tile index, a sprite, or a callable."""
    if callable(icon):
        icon = icon()
    if isinstance(icon, pygame.Surface):
        return icon
    return assets.tile_inverted(int(icon), scale)


# --------------------------------------------------------------------------------------
# drawing helpers
# --------------------------------------------------------------------------------------
def draw_panel(
    surface: pygame.Surface,
    rect: pygame.Rect,
    *,
    alpha: int = 255,
    shadow: bool = True,
) -> None:
    """Kenney's rounded parchment panel, stretched to ``rect``."""
    if shadow:
        ghost = assets.tinted(assets.nine_slice(PANEL_IMG, (rect.w, rect.h), 26), (0, 0, 0, 120))
        surface.blit(ghost, (rect.x + 6, rect.y + 8))
    panel = assets.nine_slice(PANEL_IMG, (rect.w, rect.h), 26)
    if alpha < 255:
        panel = assets.tinted(panel, (255, 255, 255, alpha))
    surface.blit(panel, rect.topleft)


@lru_cache(maxsize=384)
def _alpha_layer(size: tuple[int, int], color: tuple[int, ...], radius: int) -> pygame.Surface:
    layer = pygame.Surface(size, pygame.SRCALPHA)
    pygame.draw.rect(layer, color, layer.get_rect(), border_radius=radius)
    return layer


@lru_cache(maxsize=32)
def _dim_veil(size: tuple[int, int], alpha: int, color: tuple[int, int, int]) -> pygame.Surface:
    veil = pygame.Surface(size, pygame.SRCALPHA)
    veil.fill((*color, alpha))
    return veil


def draw_soft_rect(
    surface: pygame.Surface,
    rect: pygame.Rect,
    color: Sequence[int],
    radius: int = 6,
    border: int = 0,
    border_color: Sequence[int] | None = None,
) -> None:
    if len(color) == 4:
        layer = _alpha_layer(tuple(rect.size), tuple(color), radius)
        surface.blit(layer, rect.topleft)
    else:
        pygame.draw.rect(surface, color, rect, border_radius=radius)
    if border and border_color:
        pygame.draw.rect(surface, border_color, rect, width=border, border_radius=radius)


def draw_dim(surface: pygame.Surface, alpha: int = 140, color=(14, 18, 30)) -> None:
    # Fade alpha in 16-value buckets so the cached veil is reused during the
    # game-over animation instead of allocating a new surface every frame.
    alpha = max(0, min(255, int(alpha)))
    alpha = 255 if alpha == 255 else alpha // 16 * 16
    veil = _dim_veil(surface.get_size(), alpha, tuple(color))
    surface.blit(veil, (0, 0))


# --------------------------------------------------------------------------------------
# base widget
# --------------------------------------------------------------------------------------
class Widget:
    focusable = True

    def __init__(self, rect: pygame.Rect, enabled: bool = True) -> None:
        self.rect = pygame.Rect(rect)
        self.enabled = enabled
        self.hovered = False
        self.pressed = False
        self.anim = 0.0  # 0..1 hover/focus animation

    # -- interaction -------------------------------------------------------
    def hit(self, pos: tuple[int, int]) -> bool:
        return self.enabled and self.rect.collidepoint(pos)

    def on_activate(self, app) -> None:  # noqa: D401 - simple hook
        """Enter / space / left click."""

    def on_adjust(self, direction: int, app) -> bool:
        """Left/right arrows or mouse wheel. Returns True if the value changed."""
        return False

    def on_mouse_down(self, pos: tuple[int, int], app) -> bool:
        if self.hit(pos):
            self.pressed = True
            return True
        return False

    def on_mouse_up(self, pos: tuple[int, int], app) -> bool:
        was = self.pressed
        self.pressed = False
        if was and self.hit(pos):
            self.on_activate(app)
            return True
        return False

    def on_mouse_drag(self, pos: tuple[int, int], app) -> None:
        """Called while the left button is held down over this widget."""

    def cursor_kind(self) -> str:
        return "hand" if self.enabled else "blocked"

    # -- frame -------------------------------------------------------------
    def update(self, dt: float, focused: bool) -> None:
        target = 1.0 if (focused or self.hovered) else 0.0
        speed = 9.0 * dt
        self.anim += (target - self.anim) * min(1.0, speed)

    def draw(self, surface: pygame.Surface, app, focused: bool) -> None:  # pragma: no cover
        raise NotImplementedError


# --------------------------------------------------------------------------------------
# buttons
# --------------------------------------------------------------------------------------
class Button(Widget):
    def __init__(
        self,
        rect: pygame.Rect,
        label: str | Callable[[], str],
        on_click: Callable[[object], None] | None = None,
        *,
        icon: int | None = None,
        enabled: bool = True,
        small: bool = False,
        role: str = "body",
    ) -> None:
        super().__init__(rect, enabled)
        self._label = label
        self.on_click = on_click
        self.icon = icon
        self.small = small
        self.role = role

    @property
    def label(self) -> str:
        return self._label() if callable(self._label) else self._label

    def on_activate(self, app) -> None:
        if not self.enabled:
            if app is not None:
                app.audio.play("deny", 0.6)
            return
        if app is not None:
            app.audio.play("ui_click")
        if self.on_click:
            self.on_click(app)

    def draw(self, surface: pygame.Surface, app, focused: bool) -> None:
        lift = int(round(3 * self.anim))
        rect = self.rect.move(0, (2 if self.pressed else 0) - lift // 2)
        image_path = BUTTON_SMALL_IMG if self.small else BUTTON_IMG
        sprite = assets.nine_slice(image_path, rect.size, 20)

        shadow = assets.tinted(sprite, (0, 0, 0, 110))
        surface.blit(shadow, (rect.x + 3, rect.y + 5 + lift))

        if not self.enabled:
            sprite = assets.tinted(sprite, (120, 120, 128, 255))
        surface.blit(sprite, rect.topleft)

        if self.anim > 0.02 and self.enabled:
            step = int(16 * self.anim)
            glow = assets.tinted(sprite, (step * 4, step * 3, 0, 0), add=True)
            surface.blit(glow, rect.topleft)

        fonts = app.fonts if app else None
        label = self.label
        text_color = INK if self.enabled else (90, 88, 96)
        icon = resolve_icon(self.icon) if self.icon is not None else None
        icon_w = icon.get_width() + 6 if icon is not None else 0
        if fonts is not None:
            scale = fonts.fit_scale(label, self.role, rect.w - 28 - icon_w, bold=True)
            text = fonts.render(label, self.role, text_color, bold=True, scale=scale)
            total_w = text.get_width() + icon_w
            tx = rect.centerx - total_w // 2 + icon_w
            surface.blit(text, (tx, rect.centery - text.get_height() // 2))
            if icon is not None:
                if not self.enabled:
                    icon = assets.tinted(icon, (150, 150, 158, 255))
                surface.blit(icon, icon.get_rect(midright=(tx - 6, rect.centery)))


class IconButton(Widget):
    """Small square button carrying a single cursor-pack glyph."""

    def __init__(
        self,
        rect: pygame.Rect,
        icon: int | Callable[[], int],
        on_click: Callable[[object], None] | None = None,
        *,
        tooltip: str = "",
        enabled: bool = True,
    ) -> None:
        super().__init__(rect, enabled)
        self._icon = icon
        self.on_click = on_click
        self.tooltip = tooltip

    @property
    def icon(self) -> int:
        return self._icon() if callable(self._icon) else self._icon

    def on_activate(self, app) -> None:
        if not self.enabled:
            return
        if app is not None:
            app.audio.play("ui_click")
        if self.on_click:
            self.on_click(app)

    def draw(self, surface: pygame.Surface, app, focused: bool) -> None:
        rect = self.rect.move(0, 2 if self.pressed else 0)
        base = (*YELLOW, 255) if self.anim > 0.3 else (*PAPER, 235)
        draw_soft_rect(surface, rect, base, radius=8, border=2, border_color=INK)
        glyph = resolve_icon(self.icon, 2)
        surface.blit(glyph, glyph.get_rect(center=rect.center))


# --------------------------------------------------------------------------------------
# setting rows
# --------------------------------------------------------------------------------------
class Row(Widget):
    def __init__(self, rect: pygame.Rect, label: str | Callable[[], str], enabled: bool = True) -> None:
        super().__init__(rect, enabled)
        self._label = label

    @property
    def label(self) -> str:
        return self._label() if callable(self._label) else self._label

    def draw_background(self, surface: pygame.Surface, focused: bool) -> None:
        if self.anim > 0.01:
            glow = self.rect.inflate(int(8 * self.anim), int(4 * self.anim))
            alpha = int(210 * self.anim) // 16 * 16
            draw_soft_rect(surface, glow, (*YELLOW, alpha), radius=8)
        draw_soft_rect(surface, self.rect, (*PAPER_DARK, 90), radius=8)

    def draw_label(self, surface: pygame.Surface, app) -> None:
        label = self.label
        app.fonts.draw(
            surface,
            label,
            (self.rect.x + 16, self.rect.centery),
            "body",
            INK,
            valign="center",
            scale=app.fonts.fit_scale(label, "body", self.rect.w - 32),
        )


class TextRow(Row):
    """Non-interactive informational row (label on the left, value on the right)."""

    focusable = False

    def __init__(self, rect: pygame.Rect, label, value: Callable[[], str] | str) -> None:
        super().__init__(rect, label)
        self._value = value

    @property
    def value(self) -> str:
        return self._value() if callable(self._value) else self._value

    def draw(self, surface: pygame.Surface, app, focused: bool) -> None:
        draw_soft_rect(surface, self.rect, (*PAPER_DARK, 70), radius=8)
        self.draw_label(surface, app)
        app.fonts.draw(
            surface,
            self.value,
            (self.rect.right - 16, self.rect.centery),
            "body",
            INK_SOFT,
            align="right",
            valign="center",
        )


class OptionRow(Row):
    """``< VALUE >`` selector cycling through a list of options."""

    def __init__(
        self,
        rect: pygame.Rect,
        label,
        values: Sequence,
        getter: Callable[[], object],
        setter: Callable[[object], None],
        formatter: Callable[[object], str] | None = None,
    ) -> None:
        super().__init__(rect, label)
        self.values = list(values)
        self.getter = getter
        self.setter = setter
        self.formatter = formatter or (lambda v: str(v))

    @property
    def index(self) -> int:
        try:
            return self.values.index(self.getter())
        except ValueError:
            return 0

    def on_adjust(self, direction: int, app) -> bool:
        if not self.values:
            return False
        new = (self.index + direction) % len(self.values)
        self.setter(self.values[new])
        if app is not None:
            app.audio.play("ui_toggle", 0.7)
        return True

    def on_activate(self, app) -> None:
        self.on_adjust(1, app)

    def on_mouse_down(self, pos: tuple[int, int], app) -> bool:
        if not self.hit(pos):
            return False
        # the control sits on the right: its left half steps back, its right half
        # steps forward; clicks on the label area step forward as well
        if pos[0] < self.rect.right - 232:
            self.on_adjust(1, app)
        elif pos[0] < self.rect.right - 116:
            self.on_adjust(-1, app)
        else:
            self.on_adjust(1, app)
        return True

    def on_mouse_up(self, pos, app) -> bool:
        self.pressed = False
        return False

    def draw(self, surface: pygame.Surface, app, focused: bool) -> None:
        self.draw_background(surface, focused)
        self.draw_label(surface, app)
        value = self.formatter(self.getter())
        cx = self.rect.right - 124
        app.fonts.draw(
            surface, value, (cx, self.rect.centery), "body", INK,
            align="center", valign="center",
            scale=app.fonts.fit_scale(value, "body", 176),
        )
        alpha = 255 if self.anim > 0.4 else 150
        for index, x in ((ICON_CHEVRON_LEFT, self.rect.right - 226),
                         (ICON_CHEVRON_RIGHT, self.rect.right - 38)):
            arrow = assets.tinted(assets.tile_inverted(index), (255, 255, 255, alpha))
            surface.blit(arrow, (x, self.rect.centery - 8))


class ToggleRow(Row):
    def __init__(self, rect: pygame.Rect, label, getter: Callable[[], bool], setter: Callable[[bool], None]) -> None:
        super().__init__(rect, label)
        self.getter = getter
        self.setter = setter

    def on_activate(self, app) -> None:
        self.setter(not self.getter())
        if app is not None:
            app.audio.play("ui_toggle", 0.8)

    def on_adjust(self, direction: int, app) -> bool:
        want = direction > 0
        if want != self.getter():
            self.setter(want)
            if app is not None:
                app.audio.play("ui_toggle", 0.8)
            return True
        return False

    def draw(self, surface: pygame.Surface, app, focused: bool) -> None:
        self.draw_background(surface, focused)
        self.draw_label(surface, app)
        on = bool(self.getter())
        track = pygame.Rect(0, 0, 62, 24)
        track.midright = (self.rect.right - 18, self.rect.centery)
        draw_soft_rect(surface, track, (*(YELLOW if on else (150, 142, 128)), 255), radius=12,
                       border=2, border_color=INK)
        knob = pygame.Rect(0, 0, 20, 20)
        knob.center = (track.right - 14 if on else track.left + 14, track.centery)
        draw_soft_rect(surface, knob, PAPER if on else PAPER_DARK, radius=10, border=2, border_color=INK)


class SliderRow(Row):
    def __init__(
        self,
        rect: pygame.Rect,
        label,
        getter: Callable[[], float],
        setter: Callable[[float], None],
        *,
        step: float = 0.1,
        tick_sound: str | None = "ui_move",
    ) -> None:
        super().__init__(rect, label)
        self.getter = getter
        self.setter = setter
        self.step = step
        self.tick_sound = tick_sound

    @property
    def bar_rect(self) -> pygame.Rect:
        bar = pygame.Rect(0, 0, 170, 16)
        bar.midright = (self.rect.right - 58, self.rect.centery)
        return bar

    def _set_from_pos(self, x: int, app) -> None:
        bar = self.bar_rect
        value = (x - bar.x) / max(1, bar.w)
        self.setter(max(0.0, min(1.0, value)))
        if app is not None and self.tick_sound:
            app.audio.play(self.tick_sound, 0.35)

    def on_adjust(self, direction: int, app) -> bool:
        value = max(0.0, min(1.0, self.getter() + direction * self.step))
        self.setter(value)
        if app is not None and self.tick_sound:
            app.audio.play(self.tick_sound, 0.45)
        return True

    def on_activate(self, app) -> None:
        self.on_adjust(1, app)

    def on_mouse_down(self, pos, app) -> bool:
        if not self.hit(pos):
            return False
        self.pressed = True
        self._set_from_pos(pos[0], app)
        return True

    def on_mouse_drag(self, pos, app) -> None:
        if self.pressed:
            bar = self.bar_rect
            value = (pos[0] - bar.x) / max(1, bar.w)
            self.setter(max(0.0, min(1.0, value)))

    def on_mouse_up(self, pos, app) -> bool:
        was_pressed = self.pressed
        self.pressed = False
        return was_pressed

    def cursor_kind(self) -> str:
        return "grab" if self.pressed else "hand"

    def draw(self, surface: pygame.Surface, app, focused: bool) -> None:
        self.draw_background(surface, focused)
        self.draw_label(surface, app)
        value = max(0.0, min(1.0, float(self.getter())))
        bar = self.bar_rect
        draw_soft_rect(surface, bar, (150, 142, 128), radius=8, border=2, border_color=INK)
        fill = pygame.Rect(bar.x + 2, bar.y + 2, int((bar.w - 4) * value), bar.h - 4)
        if fill.w > 2:
            draw_soft_rect(surface, fill, YELLOW, radius=6)
        knob = pygame.Rect(0, 0, 14, 26)
        knob.center = (bar.x + 2 + int((bar.w - 4) * value), bar.centery)
        draw_soft_rect(surface, knob, PAPER, radius=4, border=2, border_color=INK)
        app.fonts.draw(
            surface, f"{int(round(value * 100)):3d}%",
            (self.rect.right - 14, self.rect.centery), "tiny", INK_SOFT,
            align="right", valign="center",
        )


# --------------------------------------------------------------------------------------
# container
# --------------------------------------------------------------------------------------
class WidgetList:
    """Keeps focus, routes events, draws everything in order."""

    def __init__(self, widgets: Iterable[Widget] = ()) -> None:
        self.widgets: list[Widget] = list(widgets)
        self.index = self._first_focusable()
        self.wrap = True

    # -- composition -------------------------------------------------------
    def add(self, widget: Widget) -> Widget:
        self.widgets.append(widget)
        if self.index < 0:
            self.index = self._first_focusable()
        return widget

    def clear(self) -> None:
        self.widgets.clear()
        self.index = -1

    def _first_focusable(self) -> int:
        for i, widget in enumerate(self.widgets):
            if widget.focusable and widget.enabled:
                return i
        return -1

    @property
    def focused(self) -> Widget | None:
        if 0 <= self.index < len(self.widgets):
            return self.widgets[self.index]
        return None

    def focus(self, widget: Widget) -> None:
        if widget in self.widgets:
            self.index = self.widgets.index(widget)

    def move_focus(self, delta: int, app=None) -> None:
        if not self.widgets:
            return
        order = [i for i, w in enumerate(self.widgets) if w.focusable and w.enabled]
        if not order:
            return
        if self.index in order:
            pos = (order.index(self.index) + delta) % len(order)
        else:
            pos = 0 if delta > 0 else len(order) - 1
        self.index = order[pos]
        if app is not None:
            app.audio.play("ui_move", 0.5)

    # -- events ------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event, app) -> bool:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_TAB:
                self.move_focus(-1 if event.mod & pygame.KMOD_SHIFT else 1, app)
                return True
            if event.key in (pygame.K_DOWN, pygame.K_s):
                self.move_focus(1, app)
                return True
            if event.key in (pygame.K_UP, pygame.K_w):
                self.move_focus(-1, app)
                return True
            if event.key in (pygame.K_LEFT, pygame.K_a):
                widget = self.focused
                return bool(widget and widget.on_adjust(-1, app))
            if event.key in (pygame.K_RIGHT, pygame.K_d):
                widget = self.focused
                return bool(widget and widget.on_adjust(1, app))
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                if getattr(event, "repeat", False):
                    return True
                widget = self.focused
                if widget is not None:
                    widget.on_activate(app)
                    return True
        elif event.type == pygame.MOUSEMOTION:
            previous = self.focused
            was_hovered = previous is not None and previous.hovered
            dragging = next((w for w in self.widgets if w.pressed), None)
            hovered = None
            for i, widget in enumerate(self.widgets):
                widget.hovered = widget.hit(event.pos)
                if widget.hovered and widget.focusable and widget.enabled:
                    hovered = i
            if dragging is not None and event.buttons[0]:
                dragging.on_mouse_drag(event.pos, app)
            elif hovered is not None:
                if self.index != hovered:
                    self.index = hovered
                    if app is not None:
                        app.audio.play_hover()
            elif was_hovered:
                self.index = -1
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i, widget in enumerate(self.widgets):
                if widget.on_mouse_down(event.pos, app):
                    if widget.focusable:
                        self.index = i
                    return True
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            handled = False
            for widget in list(self.widgets):
                was_pressed = widget.pressed
                handled |= widget.on_mouse_up(event.pos, app)
                # Dragging outside must not leave a mouse-focused button glowing.
                if was_pressed and not widget.hit(event.pos) and self.focused is widget:
                    self.index = -1
            return handled
        elif event.type == pygame.WINDOWLEAVE:
            focused = self.focused
            if focused is not None and focused.hovered:
                self.index = -1
            for widget in self.widgets:
                widget.hovered = False
        elif event.type == pygame.MOUSEWHEEL:
            widget = self.focused
            if widget is not None and widget.hovered:
                return widget.on_adjust(1 if event.y > 0 else -1, app)
        return False

    # -- frame -------------------------------------------------------------
    def update(self, dt: float) -> None:
        focused = self.focused
        for widget in self.widgets:
            widget.update(dt, widget is focused)

    def hovered_cursor(self) -> str | None:
        for widget in self.widgets:
            if widget.hovered and widget.focusable:
                return widget.cursor_kind()
        return None

    def draw(self, surface: pygame.Surface, app) -> None:
        focused = self.focused
        for widget in self.widgets:
            widget.draw(surface, app, widget is focused)
