"""Sound-effect dispatcher + music control, wired to the user's volume settings."""

from __future__ import annotations

import os
import random

import pygame

from .assets import assets
from .music import MusicPlayer
from .settings import Settings


class Audio:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.hover_silenced_until = 0
        self.music = MusicPlayer()
        self.available = (
            pygame.mixer.get_init() is not None
            and os.environ.get("BOTYARAPLANE_DISABLE_AUDIO") != "1"
        )
        if self.available:
            pygame.mixer.set_num_channels(24)
            pygame.mixer.set_reserved(1)  # channel 0 belongs to the music
            self.music.start_generation()
        self.apply_volumes()

    # ------------------------------------------------------------------ volumes
    def apply_volumes(self) -> None:
        master = self.settings.effective_master
        self.music.set_volume(master * self.settings.music_volume)

    @property
    def sfx_gain(self) -> float:
        return self.settings.effective_master * self.settings.sfx_volume

    # ------------------------------------------------------------------ sfx
    def play(self, name: str, volume: float = 1.0) -> None:
        if not self.available:
            return
        if name in ("ui_move", "ui_click"):
            volume *= 0.25
        gain = self.sfx_gain * volume
        if gain <= 0.004:
            return
        sound = assets.sound(name)
        if sound is None:
            return
        channel = pygame.mixer.find_channel(True)
        if channel is None:
            return
        # Keep the shared Sound at its default unity volume. Sound.set_volume()
        # also changes sounds already playing on other channels, whereas a
        # channel gain is local to this playback and remains independent.
        channel.set_volume(min(1.0, gain))
        channel.play(sound)

    def suppress_hover(self, seconds: float = 1.0) -> None:
        self.hover_silenced_until = pygame.time.get_ticks() + int(seconds * 1000)

    def play_hover(self) -> None:
        if pygame.time.get_ticks() >= self.hover_silenced_until:
            self.play("ui_move", 0.35)

    def play_any(self, names: tuple[str, ...], volume: float = 1.0) -> None:
        self.play(random.choice(names), volume)

    # ------------------------------------------------------------------ music
    def play_music(self, track: str) -> None:
        if self.available:
            self.music.play(track)

    def stop_music(self) -> None:
        self.music.stop()

    def toggle_mute(self) -> bool:
        self.settings.muted = not self.settings.muted
        self.settings.touch()
        self.apply_volumes()
        if not self.settings.muted:
            self.play("ui_toggle")
        return self.settings.muted
