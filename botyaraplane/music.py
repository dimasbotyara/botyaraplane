"""A tiny chiptune generator.

The Kenney audio pack ships sound effects but no music, so the soundtrack is
synthesised at start-up: square-wave lead, pulse arpeggios, triangle bass and
noise percussion, rendered into a seamless loop and handed to ``pygame.mixer``.

NumPy is used when available (fast path); otherwise a pure-Python renderer runs
in a background thread so start-up never blocks.
"""

from __future__ import annotations

import math
import threading
from array import array

try:  # optional, only a speed-up
    import numpy as _np
except Exception:  # pragma: no cover - numpy is not required
    _np = None

import pygame

A4 = 440.0
NOTE_INDEX = {"C": -9, "C#": -8, "D": -7, "D#": -6, "E": -5, "F": -4,
              "F#": -3, "G": -2, "G#": -1, "A": 0, "A#": 1, "B": 2}


def note_freq(name: str) -> float:
    """``"A4"`` / ``"C#5"`` -> frequency in Hz. ``"--"`` means silence (0 Hz)."""
    if not name or name in ("--", "."):
        return 0.0
    octave = int(name[-1])
    semitone = NOTE_INDEX[name[:-1].upper()]
    return A4 * (2.0 ** (semitone / 12.0 + (octave - 4)))


# --------------------------------------------------------------------------------------
# Song data: (bars, bpm, lead, bass, arp-chords, percussion pattern)
# --------------------------------------------------------------------------------------
MENU_SONG = {
    "bpm": 104,
    "chords": [
        ("A3", ("A4", "C5", "E5")),
        ("F3", ("F4", "A4", "C5")),
        ("C4", ("C5", "E5", "G5")),
        ("G3", ("G4", "B4", "D5")),
    ],
    "lead": [
        "E5", "--", "C5", "--", "A4", "--", "B4", "--",
        "C5", "--", "A4", "--", "F4", "--", "G4", "--",
        "G4", "--", "E5", "--", "C5", "--", "D5", "--",
        "B4", "--", "D5", "--", "G4", "--", "--", "--",
    ],
    "lead_vol": 0.20,
    "hat": 0.05,
}

GAME_SONG = {
    "bpm": 138,
    "chords": [
        ("C3", ("C4", "E4", "G4")),
        ("G3", ("G4", "B4", "D5")),
        ("A3", ("A4", "C5", "E5")),
        ("F3", ("F4", "A4", "C5")),
    ],
    "lead": [
        "C5", "E5", "G5", "E5", "C5", "--", "G4", "--",
        "B4", "D5", "G5", "D5", "B4", "--", "D5", "--",
        "A4", "C5", "E5", "C5", "A4", "--", "E5", "--",
        "F4", "A4", "C5", "A4", "F4", "--", "G4", "A4",
    ],
    "lead_vol": 0.22,
    "hat": 0.08,
}

ALT_GAME_SONG = {
    "bpm": 124,
    "chords": [
        ("D3", ("D4", "F4", "A4")),
        ("A3", ("A4", "C5", "E5")),
        ("B3", ("B4", "D5", "F5")),
        ("G3", ("G4", "B4", "D5")),
    ],
    "lead": [
        "D5", "F5", "A5", "--", "F5", "E5", "D5", "--",
        "E5", "A5", "C5", "--", "B4", "A4", "E5", "--",
        "D5", "F5", "B5", "A5", "F5", "--", "D5", "--",
        "G5", "D5", "B4", "D5", "G4", "A4", "D5", "--",
    ],
    "lead_vol": 0.18,
    "hat": 0.06,
}

SONGS = {"menu": MENU_SONG, "game": GAME_SONG, "game_alt": ALT_GAME_SONG}

# Biome variations share the composed material but deliberately change the tempo,
# so a new biome is audible without shipping five large audio files.
BIOME_SONGS = {
    "game_grass": {**GAME_SONG, "bpm": 138},
    "game_dirt": {**ALT_GAME_SONG, "bpm": 126},
    "game_snow": {**GAME_SONG, "bpm": 148},
    "game_ice": {**ALT_GAME_SONG, "bpm": 116},
    "game_rock": {**GAME_SONG, "bpm": 156},
}
BIOME_TRACKS = {
    "grass": "game_grass",
    "dirt": "game_dirt",
    "snow": "game_snow",
    "ice": "game_ice",
    "rock": "game_rock",
}
ALL_SONGS = {**SONGS, **BIOME_SONGS}


# --------------------------------------------------------------------------------------
# Waveforms
# --------------------------------------------------------------------------------------
def _env(i: int, n: int, attack: int, release: int) -> float:
    if i < attack:
        return i / max(1, attack)
    if i > n - release:
        return max(0.0, (n - i) / max(1, release))
    return 1.0


def _render_note_py(freq: float, n: int, sr: int, kind: str, vol: float, duty: float) -> list[float]:
    if freq <= 0.0 or vol <= 0.0:
        return [0.0] * n
    out = [0.0] * n
    period = sr / freq
    attack = max(1, int(sr * 0.004))
    release = max(1, int(n * 0.35))
    for i in range(n):
        phase = (i % period) / period
        if kind == "square":
            value = 1.0 if phase < duty else -1.0
        elif kind == "triangle":
            value = 4.0 * abs(phase - 0.5) - 1.0
        else:  # saw
            value = 2.0 * phase - 1.0
        out[i] = value * vol * _env(i, n, attack, release)
    return out


def _render_noise_py(n: int, vol: float, seed: int = 12345) -> list[float]:
    out = [0.0] * n
    state = seed
    for i in range(n):
        state = (state * 1103515245 + 12345) & 0x7FFFFFFF
        value = (state / 0x3FFFFFFF) - 1.0
        out[i] = value * vol * max(0.0, 1.0 - i / n) ** 2
    return out


def _render_song_py(song: dict, sr: int) -> list[float]:
    beat = 60.0 / song["bpm"]
    step = beat / 2.0                      # eighth notes
    step_n = int(sr * step)
    bars = len(song["chords"])
    total = step_n * 8 * bars
    buf = [0.0] * total
    cache: dict[tuple, list[float]] = {}

    def mix(samples: list[float], at: int) -> None:
        for i, value in enumerate(samples):
            pos = at + i
            if pos >= total:
                break
            buf[pos] += value

    def note(freq: float, n: int, kind: str, vol: float, duty: float = 0.5) -> list[float]:
        key = (round(freq, 2), n, kind, round(vol, 3), round(duty, 2))
        cached = cache.get(key)
        if cached is None:
            cached = _render_note_py(freq, n, sr, kind, vol, duty)
            cache[key] = cached
        return cached

    lead = song["lead"]
    for bar, (bass_note, chord) in enumerate(song["chords"]):
        bar_start = bar * 8 * step_n
        bass_f = note_freq(bass_note)
        for eighth in range(8):
            at = bar_start + eighth * step_n
            # bass on every eighth, a touch shorter
            mix(note(bass_f, int(step_n * 0.9), "triangle", 0.30), at)
            # arpeggio cycles through the chord
            arp_f = note_freq(chord[eighth % len(chord)])
            mix(note(arp_f, int(step_n * 0.5), "square", 0.10, 0.25), at)
            # lead
            idx = bar * 8 + eighth
            if idx < len(lead):
                lead_f = note_freq(lead[idx])
                if lead_f:
                    mix(note(lead_f, int(step_n * 0.95), "square", song["lead_vol"], 0.5), at)
            # percussion: kick on 0/4, hat on odd eighths
            if eighth in (0, 4):
                mix(note(70.0, int(step_n * 0.5), "triangle", 0.34), at)
            if eighth % 2 == 1:
                key = ("noise", int(step_n * 0.25), round(song["hat"], 3))
                hat = cache.get(key)
                if hat is None:
                    hat = _render_noise_py(int(step_n * 0.25), song["hat"])
                    cache[key] = hat
                mix(hat, at)
    return buf


def _render_song_np(song: dict, sr: int):
    beat = 60.0 / song["bpm"]
    step_n = int(sr * beat / 2.0)
    bars = len(song["chords"])
    total = step_n * 8 * bars
    buf = _np.zeros(total, dtype=_np.float32)

    def env(n: int, release_ratio: float = 0.35):
        t = _np.arange(n, dtype=_np.float32)
        attack = max(1, int(sr * 0.004))
        release = max(1, int(n * release_ratio))
        e = _np.ones(n, dtype=_np.float32)
        e[:attack] = _np.linspace(0.0, 1.0, attack, dtype=_np.float32)
        e[n - release:] = _np.linspace(1.0, 0.0, release, dtype=_np.float32)
        return e

    def tone(freq: float, n: int, kind: str, vol: float, duty: float = 0.5):
        if freq <= 0:
            return _np.zeros(n, dtype=_np.float32)
        phase = (_np.arange(n, dtype=_np.float32) * (freq / sr)) % 1.0
        if kind == "square":
            wave = _np.where(phase < duty, 1.0, -1.0).astype(_np.float32)
        elif kind == "triangle":
            wave = (4.0 * _np.abs(phase - 0.5) - 1.0).astype(_np.float32)
        else:
            wave = (2.0 * phase - 1.0).astype(_np.float32)
        return wave * vol * env(n)

    def add(samples, at: int) -> None:
        end = min(total, at + len(samples))
        if end > at:
            buf[at:end] += samples[: end - at]

    rng = _np.random.default_rng(7)
    lead = song["lead"]
    for bar, (bass_note, chord) in enumerate(song["chords"]):
        bar_start = bar * 8 * step_n
        bass_f = note_freq(bass_note)
        for eighth in range(8):
            at = bar_start + eighth * step_n
            add(tone(bass_f, int(step_n * 0.9), "triangle", 0.30), at)
            add(tone(note_freq(chord[eighth % len(chord)]), int(step_n * 0.5), "square", 0.10, 0.25), at)
            idx = bar * 8 + eighth
            if idx < len(lead) and note_freq(lead[idx]):
                add(tone(note_freq(lead[idx]), int(step_n * 0.95), "square", song["lead_vol"]), at)
            if eighth in (0, 4):
                add(tone(70.0, int(step_n * 0.5), "triangle", 0.34), at)
            if eighth % 2 == 1:
                n = int(step_n * 0.25)
                noise = rng.uniform(-1.0, 1.0, n).astype(_np.float32)
                noise *= song["hat"] * _np.linspace(1.0, 0.0, n, dtype=_np.float32) ** 2
                add(noise, at)
    return buf


def _to_sound(samples, channels: int) -> pygame.mixer.Sound | None:
    """Clip/soft-limit a float buffer and wrap it into a pygame Sound."""
    if _np is not None and not isinstance(samples, list):
        data = _np.tanh(samples * 1.2) * 20000.0
        pcm = data.astype(_np.int16)
        if channels == 2:
            pcm = _np.repeat(pcm[:, None], 2, axis=1)
        return pygame.mixer.Sound(buffer=pcm.tobytes())

    pcm = array("h")
    for value in samples:
        v = math.tanh(value * 1.2) * 20000.0
        iv = int(max(-32000, min(32000, v)))
        pcm.append(iv)
        if channels == 2:
            pcm.append(iv)
    return pygame.mixer.Sound(buffer=pcm.tobytes())


class MusicPlayer:
    """Generates the loops in a worker thread and plays them on a reserved channel."""

    def __init__(self) -> None:
        self.tracks: dict[str, pygame.mixer.Sound] = {}
        self.current: str | None = None
        self.volume = 0.5
        self.enabled = True
        self._channel: pygame.mixer.Channel | None = None
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()
        self._pending: set[str] = set()
        self._failed = False

    # ------------------------------------------------------------------ build
    def start_generation(self) -> None:
        if self._thread is not None or not pygame.mixer.get_init():
            return
        self._thread = threading.Thread(target=self._generate_all, daemon=True)
        self._thread.start()

    def _render_track(self, name: str) -> None:
        song = ALL_SONGS[name]
        freq, _size, channels = pygame.mixer.get_init()
        channels = 2 if channels >= 2 else 1
        samples = _render_song_np(song, freq) if _np is not None else _render_song_py(song, freq)
        sound = _to_sound(samples, channels)
        if sound is None:
            return
        with self._lock:
            self.tracks[name] = sound
            self._pending.discard(name)
            if self.current == name:
                self._start(name)

    def _generate_all(self) -> None:
        try:
            for name in SONGS:
                self._render_track(name)
        except Exception:
            self._failed = True

    def _generate_one(self, name: str) -> None:
        try:
            self._render_track(name)
        except Exception:
            with self._lock:
                self._pending.discard(name)
            self._failed = True

    # ------------------------------------------------------------------ playback
    def _start(self, name: str) -> None:
        sound = self.tracks.get(name)
        if sound is None or not self.enabled:
            return
        if self._channel is None:
            try:
                self._channel = pygame.mixer.Channel(0)
            except pygame.error:
                return
        self._channel.stop()
        sound.set_volume(self.volume)
        self._channel.play(sound, loops=-1, fade_ms=600)

    def play(self, name: str) -> None:
        if not pygame.mixer.get_init():
            return
        if self.current == name and self._channel is not None and self._channel.get_busy():
            return
        self.current = name
        with self._lock:
            if name in self.tracks:
                self._start(name)
                return
            if name in ALL_SONGS and name not in self._pending:
                self._pending.add(name)
                threading.Thread(target=self._generate_one, args=(name,), daemon=True).start()

    def stop(self) -> None:
        self.current = None
        if self._channel is not None:
            self._channel.fadeout(400)

    def set_volume(self, volume: float) -> None:
        self.volume = max(0.0, min(1.0, volume))
        with self._lock:
            track = self.tracks.get(self.current or "")
        if track is not None:
            track.set_volume(self.volume)
        if self.volume <= 0.001:
            if self._channel is not None:
                self._channel.pause()
        elif self._channel is not None and self.current:
            self._channel.unpause()
            if not self._channel.get_busy():
                with self._lock:
                    self._start(self.current)
