"""Sound-effect dispatcher + music control, wired to the user's volume settings."""

from __future__ import annotations

import random

import pygame

from .assets import assets
from .music import MusicPlayer
from .settings import Settings


class Audio:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.music = MusicPlayer()
        self.available = pygame.mixer.get_init() is not None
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
        gain = self.sfx_gain * volume
        if gain <= 0.004:
            return
        sound = assets.sound(name)
        if sound is None:
            return
        channel = pygame.mixer.find_channel(True)
        if channel is None:
            return
        sound.set_volume(min(1.0, gain))
        channel.play(sound)

    def play_any(self, names: tuple[str, ...], volume: float = 1.0) -> None:
        self.play(random.choice(names), volume)

    # ------------------------------------------------------------------ music
    def play_music(self, track: str) -> None:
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
