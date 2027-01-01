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
from .settings import Settings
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
        self.running = True
        self.scenes: list = []
        self.fade = 0.0
        self.mouse_pos = (0, 0)
        self.fps_value = 0.0
        self._buffer: pygame.Surface | None = None

    # ------------------------------------------------------------------ display
    def _set_window_icon(self) -> None:
        try:
            icon = assets.plane_frames(self.settings.plane)[0]
            pygame.display.set_icon(pygame.transform.smoothscale(icon, (64, 53)))
        except Exception:
            pass

    def apply_display(self, initial: bool = False) -> None:
        """(Re)create the window for the current scale / fullscreen setting."""
        if self.settings.fullscreen:
            self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            scale = max(1, int(self.settings.window_scale))
            size = (VIRTUAL_W * scale, VIRTUAL_H * scale)
            desktop = pygame.display.get_desktop_sizes()
            if desktop:
                max_w, max_h = desktop[0]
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
        scale = min(sw / VIRTUAL_W, sh / VIRTUAL_H)
        width, height = int(VIRTUAL_W * scale), int(VIRTUAL_H * scale)
        self.dest_rect = pygame.Rect((sw - width) // 2, (sh - height) // 2, width, height)

    def to_virtual(self, pos: tuple[int, int]) -> tuple[int, int]:
        x = (pos[0] - self.dest_rect.x) * VIRTUAL_W / max(1, self.dest_rect.w)
        y = (pos[1] - self.dest_rect.y) * VIRTUAL_H / max(1, self.dest_rect.h)
        return int(x), int(y)

    def toggle_fullscreen(self) -> None:
        self.settings.fullscreen = not self.settings.fullscreen
        self.settings.touch()
        self.apply_display()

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
        scene = self.scene
        name = type(scene).__name__ if scene else "MenuScene"
        labels = {"SettingsScene": "settings.title", "HangarScene": "hangar.title",
                  "RecordsScene": "scores.title", "AwardsScene": "awards.title",
                  "HowToScene": "howto.title", "PauseScene": "play.paused"}
        if name == "PlayScene":
            state = getattr(scene, "state", "ready")
            label = t("play.game_over" if state in ("dying", "over") else "play.flying").capitalize()
            detail = f"{label} · {scene.plane.color}"
        elif name in labels:
            detail = t(labels[name]).capitalize()
        else:
            detail = ""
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
        while self.running:
            dt = min(0.05, self.clock.tick(FPS) / 1000.0)
            self.fps_value = self.clock.get_fps()
            self._pump_events()
            self._update(dt)
            self._draw()
        self.shutdown()

    def _pump_events(self) -> None:
        raw_mouse = pygame.mouse.get_pos()
        self.mouse_pos = self.to_virtual(raw_mouse)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                continue
            if event.type == pygame.VIDEORESIZE and not self.settings.fullscreen:
                self._recalc_dest()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F11 or (
                    event.key == pygame.K_RETURN and event.mod & pygame.KMOD_ALT
                ):
                    self.toggle_fullscreen()
                    continue
                if event.key == pygame.K_m and not (event.mod & pygame.KMOD_CTRL):
                    muted = self.audio.toggle_mute()
                    self.toast(t("audio.muted" if muted else "audio.unmuted"), icon=None)
                    continue
                if event.key == pygame.K_q and event.mod & pygame.KMOD_CTRL:
                    self.running = False
                    continue
            translated = self._translate(event)
            self.cursor.handle_event(translated)
            if self.scene is not None:
                self.scene.handle_event(translated)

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
            veil = pygame.Surface((VIRTUAL_W, VIRTUAL_H), pygame.SRCALPHA)
            veil.fill((10, 12, 20, int(170 * self.fade)))
            canvas.blit(veil, (0, 0))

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
    def shutdown(self) -> None:
        self.settings.save_if_dirty()
        self.profile.save()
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
