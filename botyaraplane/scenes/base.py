"""Scene base class — the app keeps a stack of these."""

from __future__ import annotations

import pygame


class Scene:
    #: an opaque scene hides whatever is underneath it
    opaque = True
    #: should the scene below keep animating while this one is on top?
    update_below = True
    #: music track this scene wants ("menu", "game" or None to keep the current one)
    music = None

    def __init__(self, app) -> None:
        self.app = app

    # -- convenience ------------------------------------------------------
    @property
    def fonts(self):
        return self.app.fonts

    @property
    def audio(self):
        return self.app.audio

    @property
    def settings(self):
        return self.app.settings

    @property
    def profile(self):
        return self.app.profile

    # -- lifecycle --------------------------------------------------------
    def on_enter(self) -> None:
        """Called once when the scene is pushed."""

    def on_resume(self) -> None:
        """Called when the scene above was popped."""

    def on_exit(self) -> None:
        """Called when the scene is removed from the stack."""

    # -- frame ------------------------------------------------------------
    def handle_event(self, event: pygame.event.Event) -> bool:
        return False

    def update(self, dt: float) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        pass

    def toast_layout(self) -> tuple[int, int, int] | None:
        """Where the global toast column should sit while this scene is on top.

        ``(right_edge, top, width)`` or ``None`` for the default corner.
        """
        return None

    def cursor_kind(self) -> str:
        return "pointer"
