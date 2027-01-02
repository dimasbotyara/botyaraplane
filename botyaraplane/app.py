"""Window, main loop and the scene stack."""

from __future__ import annotations

import os
import sys

import pygame

from .assets import assets
from .audio import Audio
from .constants import FPS, GAME_TITLE, INK, VIRTUAL_H, VIRTUAL_W
from .i18n import set_language, t
from .profile import Profile
from .settings import DEFAULT_KEYBINDS, Settings
from .text import FontBook
from .ui import Cursor, ToastStack


class App:
    """Owns the display, global input, the scene stack and shared services."""

    def __init__(self) -> None:
        os.environ.setdefault("SDL_RENDER_SCALE_QUALITY", "0")  # crisp pixels
        os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

        try:
            pygame.mixer.pre_init(44100, -16, 2, 512)
        except pygame.error:
            pass
        pygame.init()
        try:
            pygame.mixer.init()
        except pygame.error:
            pass

        self.settings = Settings.load()
        self.profile = Profile.load()
        if not self.profile.is_unlocked(self.settings.plane):
            self.settings.plane = "Blue"
            self.settings.touch()
        set_language(self.settings.language)

        self.screen: pygame.Surface | None = None
        self.canvas: pygame.Surface | None = None
        self.dest_rect = pygame.Rect(0, 0, VIRTUAL_W, VIRTUAL_H)
        self.apply_display(initial=True)

        pygame.display.set_caption(GAME_TITLE)
        self._set_window_icon()

        self.fonts = FontBook(self.settings.ui_font)
        self.audio = Audio(self.settings)
        self.cursor = Cursor(self.settings.custom_cursor)
        self.toasts = ToastStack()

        self.clock = pygame.time.Clock()
        # Repeat is useful for menu navigation, but gameplay must explicitly
        # ignore it (otherwise a held SPACE flaps every few frames).
        pygame.key.set_repeat(300, 45)
        self.running = True
        self.scenes: list = []
        self.fade = 0.0
        self.mouse_pos = (0, 0)
        self.fps_value = 0.0
        self._buffer: pygame.Surface | None = None
        self._veil: pygame.Surface | None = None
        self._settings_save_timer = 0.0
        self._held_keys: set[int] = set()
        self._key_down_ticks: dict[int, int] = {}
        self._shutdown = False

    # ------------------------------------------------------------------ display
    def _set_window_icon(self) -> None:
        try:
            icon = assets.plane_frames(self.settings.plane)[0]
            pygame.display.set_icon(pygame.transform.smoothscale(icon, (64, 53)))
        except Exception:
            pass

    def apply_display(self, initial: bool = False) -> None:
        """(Re)create the window for the current scale / fullscreen setting."""
        desktop_sizes = [size for size in pygame.display.get_desktop_sizes()
                         if size[0] >= 320 and size[1] >= 240]
        desktop = desktop_sizes[0] if desktop_sizes else None
        max_w, max_h = desktop or (7680, 4320)
        if self.settings.fullscreen:
            self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        elif self.settings.fit_window and desktop is not None:
            self.screen = pygame.display.set_mode(
                (max_w, max(240, max_h - 60)), pygame.RESIZABLE
            )
        elif self.settings.window_size is not None:
            size = (max(320, min(self.settings.window_size[0], max_w)),
                    max(240, min(self.settings.window_size[1], max_h)))
            if self.settings.window_size != size:
                self.settings.window_size = size
                self.settings.touch()
            self.screen = pygame.display.set_mode(size, pygame.RESIZABLE)
        else:
            scale = max(1, int(self.settings.window_scale))
            size = (VIRTUAL_W * scale, VIRTUAL_H * scale)
            if desktop is not None:
                while scale > 1 and (size[0] > max_w or size[1] > max_h - 60):
                    scale -= 1
                    size = (VIRTUAL_W * scale, VIRTUAL_H * scale)
                if scale != self.settings.window_scale:
                    # keep the Settings row honest about the size actually on screen
                    self.settings.window_scale = scale
                    self.settings.touch()
            self.screen = pygame.display.set_mode(size, pygame.RESIZABLE)
        self.canvas = pygame.Surface((VIRTUAL_W, VIRTUAL_H)).convert()
        self._recalc_dest()

    def _recalc_dest(self) -> None:
        assert self.screen is not None
        sw, sh = self.screen.get_size()
        scale = max(0.01, min(sw / VIRTUAL_W, sh / VIRTUAL_H))
        width, height = max(1, int(VIRTUAL_W * scale)), max(1, int(VIRTUAL_H * scale))
        self.dest_rect = pygame.Rect((sw - width) // 2, (sh - height) // 2, width, height)

    def to_virtual(self, pos: tuple[int, int]) -> tuple[int, int]:
        x = (pos[0] - self.dest_rect.x) * VIRTUAL_W / max(1, self.dest_rect.w)
        y = (pos[1] - self.dest_rect.y) * VIRTUAL_H / max(1, self.dest_rect.h)
        return int(x), int(y)

    def toggle_fullscreen(self) -> None:
        if not self.settings.fullscreen and self.screen is not None:
            # Preserve the exact windowed geometry for the trip back from
            # fullscreen, including a manually resized window.
            if not self.settings.fit_window:
                self.settings.window_size = self.screen.get_size()
        self.settings.fullscreen = not self.settings.fullscreen
        self.settings.touch()
        self.apply_display()

    def toggle_mute(self) -> bool:
        """Mute/unmute with consistent feedback from both keyboard and menu."""
        muted = self.audio.toggle_mute()
        self.toast(t("audio.muted" if muted else "audio.unmuted"), icon=None)
        return muted

    # ------------------------------------------------------------------ scenes
    @property
    def scene(self):
        return self.scenes[-1] if self.scenes else None

    def push(self, scene) -> None:
        self.scenes.append(scene)
        scene.on_enter()
        self._sync_music()
        self.fade = 1.0

    def pop(self) -> None:
        if not self.scenes:
            return
        scene = self.scenes.pop()
        self.audio.suppress_hover()
        scene.on_exit()
        if self.scenes:
            self.scenes[-1].on_resume()
        self._sync_music()
        self.fade = 0.8

    def replace(self, scene) -> None:
        self.audio.suppress_hover()
        while self.scenes:
            self.scenes.pop().on_exit()
        self.push(scene)

    def pop_to_root(self) -> None:
        self.audio.suppress_hover()
        while len(self.scenes) > 1:
            self.scenes.pop().on_exit()
        if self.scenes:
            self.scenes[-1].on_resume()
        self._sync_music()
        self.fade = 0.8

    def _sync_music(self) -> None:
        for scene in reversed(self.scenes):
            if getattr(scene, "music", None):
                self.audio.play_music(scene.music)
                return

    def _sync_caption(self) -> None:
        """Derive captions from scene metadata instead of a class-name table."""
        scene = self.scene
        detail = ""
        if scene is not None:
            key = getattr(scene, "caption_key", None)
            if key is None:
                key = getattr(scene, "title_key", "")
            if callable(key):
                key = key()
            if key:
                detail = t(key).capitalize()
            plane = getattr(scene, "plane", None)
            if plane is not None and detail:
                detail = f"{detail} · {plane.color}"
        caption = f"{GAME_TITLE} — {detail}" if detail else GAME_TITLE
        if pygame.display.get_caption()[0] != caption:
            pygame.display.set_caption(caption)

    # ------------------------------------------------------------------ helpers
    def toast(self, title: str, subtitle: str = "", icon: int | None = None, color=None) -> None:
        from .constants import YELLOW

        self.toasts.push(title, subtitle, icon, color or YELLOW)

    def set_font_face(self, face: str) -> None:
        self.settings.ui_font = face
        self.settings.touch()
        self.fonts.set_face(face)

    def quit(self) -> None:
        self.running = False

    # ------------------------------------------------------------------ loop
    def run(self) -> None:
        from .scenes.menu import MenuScene

        self.push(MenuScene(self))
        fixed_dt = 1.0 / FPS
        accumulator = 0.0
        try:
            while self.running:
                # Clamp a suspended/background tab so it cannot cause a spiral
                # of catch-up updates. Simulation always advances in fixed steps.
                frame_dt = min(0.1, self.clock.tick(FPS) / 1000.0)
                self.fps_value = self.clock.get_fps()
                self._pump_events()
                if not self.running:
                    break
                accumulator += frame_dt
                steps = 0
                while accumulator >= fixed_dt and steps < 8:
                    self._update(fixed_dt)
                    accumulator -= fixed_dt
                    steps += 1
                if steps == 8:
                    accumulator = 0.0  # drop excess time after a long stall
                if self.running:
                    self._draw()
        finally:
            self.shutdown()

    def _pump_events(self) -> None:
        raw_mouse = pygame.mouse.get_pos()
        self.mouse_pos = self.to_virtual(raw_mouse)
        for event in pygame.event.get():
            event = self._touch_to_mouse(event)
            if event is None:
                continue
            if event.type == pygame.QUIT:
                self.running = False
                continue
            if event.type == pygame.VIDEORESIZE and not self.settings.fullscreen:
                # Remember manual resize so the next launch opens the same size.
                # A manual resize also leaves fit-to-desktop mode.
                size = getattr(event, "size", None) or (event.w, event.h)
                self.settings.window_size = (max(320, size[0]), max(240, size[1]))
                self.settings.fit_window = False
                self.settings.touch()
                self._recalc_dest()
            if event.type == pygame.KEYDOWN and getattr(self.scene, "capture_action", None):
                # Key-capture mode takes precedence over global shortcuts so any
                # key (including M or F11) can be bound deliberately.
                self.scene.handle_event(event)
                continue
            if event.type == pygame.KEYUP:
                self._held_keys.discard(event.key)
                self._key_down_ticks.pop(event.key, None)
            if event.type == getattr(pygame, "WINDOWFOCUSLOST", -1):
                self._held_keys.clear()
                self._key_down_ticks.clear()
            if event.type == pygame.KEYDOWN:
                now = pygame.time.get_ticks()
                previous = self._key_down_ticks.get(event.key)
                repeat_delay = pygame.key.get_repeat()[0]
                repeated = bool(getattr(event, "repeat", False)) or (
                    event.key in self._held_keys
                    and previous is not None
                    and repeat_delay > 0
                    and now - previous >= repeat_delay
                )
                self._key_down_ticks[event.key] = now
                if repeated:
                    # pygame versions differ in whether SDL exposes `repeat`;
                    # the held-key set gives scenes one consistent signal.
                    event.repeat = True
                else:
                    self._held_keys.add(event.key)
                # An explicitly rebound key belongs to its scene action, not to
                # a global shortcut with the same physical key. Defaults keep
                # their traditional global behaviour (M mute, F11 fullscreen).
                custom_actions = {
                    action
                    for action, bound in self.settings.keybinds.items()
                    if bound == event.key and bound != DEFAULT_KEYBINDS.get(action)
                }
                if not repeated and not custom_actions and (
                    event.key == pygame.K_F11
                    or (event.key == pygame.K_RETURN and event.mod & pygame.KMOD_ALT)
                ):
                    self.toggle_fullscreen()
                    continue
                if (
                    not repeated
                    and event.key in self.settings.keys_for("mute")
                    and not (event.mod & pygame.KMOD_CTRL)
                    and not (custom_actions - {"mute"})
                ):
                    self.toggle_mute()
                    continue
                if not repeated and event.key == pygame.K_q and event.mod & pygame.KMOD_CTRL:
                    self.running = False
                    continue
            translated = self._translate(event)
            self.cursor.handle_event(translated)
            if self.scene is not None:
                self.scene.handle_event(translated)

    def _touch_to_mouse(self, event: pygame.event.Event) -> pygame.event.Event | None:
        """Map touch gestures onto mouse events so menus and flight work on tablets.

        SDL touch coordinates are normalized to the window, unlike mouse
        coordinates. Convert them before ``_translate`` applies the virtual-canvas
        transform; otherwise taps land in the top-left corner.
        """
        finger_down = getattr(pygame, "FINGERDOWN", None)
        finger_up = getattr(pygame, "FINGERUP", None)
        finger_motion = getattr(pygame, "FINGERMOTION", None)
        kind = None
        if finger_down is not None and event.type == finger_down:
            kind = pygame.MOUSEBUTTONDOWN
        elif finger_up is not None and event.type == finger_up:
            kind = pygame.MOUSEBUTTONUP
        elif finger_motion is not None and event.type == finger_motion:
            kind = pygame.MOUSEMOTION
        if kind is None:
            return event
        width, height = self.screen.get_size() if self.screen is not None else (VIRTUAL_W, VIRTUAL_H)
        x = getattr(event, "x", None)
        y = getattr(event, "y", None)
        if x is None or y is None:
            x, y = event.pos
        pos = (int(max(0.0, min(1.0, x)) * (width - 1)),
               int(max(0.0, min(1.0, y)) * (height - 1)))
        self.mouse_pos = self.to_virtual(pos)
        if kind == pygame.MOUSEMOTION:
            rel = (getattr(event, "dx", 0.0) * width, getattr(event, "dy", 0.0) * height)
            return pygame.event.Event(kind, pos=pos, buttons=(1, 0, 0), rel=rel)
        return pygame.event.Event(kind, button=1, pos=pos)

    def _translate(self, event: pygame.event.Event) -> pygame.event.Event:
        if event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            data = dict(event.__dict__)
            data["pos"] = self.to_virtual(event.pos)
            if "rel" in data:
                sx = VIRTUAL_W / max(1, self.dest_rect.w)
                sy = VIRTUAL_H / max(1, self.dest_rect.h)
                data["rel"] = (event.rel[0] * sx, event.rel[1] * sy)
            return pygame.event.Event(event.type, data)
        return event

    def _update(self, dt: float) -> None:
        self._sync_caption()
        if self.settings._dirty:
            self._settings_save_timer += dt
            if self._settings_save_timer >= 1.0:
                self.settings.save()
                self._settings_save_timer = 0.0
        else:
            self._settings_save_timer = 0.0
        self.fade = max(0.0, self.fade - dt * 4.5)
        self.toasts.update(dt)
        start = self._lowest_visible()
        for index in range(start, len(self.scenes)):
            scene = self.scenes[index]
            is_top = index == len(self.scenes) - 1
            if is_top:
                scene.update(dt)
            elif self.scenes[index + 1].update_below:
                scene.update(dt)
        if self.scene is not None:
            self.cursor.set_kind(self.scene.cursor_kind())

    def _lowest_visible(self) -> int:
        start = 0
        for index in range(len(self.scenes) - 1, -1, -1):
            if self.scenes[index].opaque:
                start = index
                break
        return start

    def _draw(self) -> None:
        assert self.screen is not None and self.canvas is not None
        canvas = self.canvas
        canvas.fill(INK)
        for index in range(self._lowest_visible(), len(self.scenes)):
            self.scenes[index].draw(canvas)
        layout = self.scenes[-1].toast_layout() if self.scenes else None
        self.toasts.draw(canvas, self, layout)
        self.cursor.draw(canvas, self.mouse_pos)

        if self.fade > 0.001:
            if self._veil is None:
                self._veil = pygame.Surface((VIRTUAL_W, VIRTUAL_H), pygame.SRCALPHA)
            self._veil.fill((10, 12, 20, int(170 * self.fade)))
            canvas.blit(self._veil, (0, 0))

        self.screen.fill((8, 10, 16))
        if self.dest_rect.size == (VIRTUAL_W, VIRTUAL_H):
            self.screen.blit(canvas, self.dest_rect.topleft)
        else:
            pygame.transform.scale(canvas, self.dest_rect.size, self._scaled_buffer())
            self.screen.blit(self._buffer, self.dest_rect.topleft)
        pygame.display.flip()

    def _scaled_buffer(self) -> pygame.Surface:
        if self._buffer is None or self._buffer.get_size() != self.dest_rect.size:
            self._buffer = pygame.Surface(self.dest_rect.size).convert()
        return self._buffer

    # ------------------------------------------------------------------ teardown
    def shutdown(self, *, quit_pygame: bool = True) -> None:
        if self._shutdown:
            return
        self._shutdown = True
        self.settings.save_if_dirty()
        self.profile.save()
        if quit_pygame:
            pygame.quit()


def main() -> int:
    app = App()
    try:
        app.run()
    except KeyboardInterrupt:
        app.shutdown()
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
