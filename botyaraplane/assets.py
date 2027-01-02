"""Lazy asset manager: images, cursor tiles, fonts, sounds, masks, 9-slice panels."""

from __future__ import annotations

from pathlib import Path

import pygame

from . import paths
from .constants import PLANE_COLORS, PLANE_SCALE

FONT_FILES = {
    "pixeloid": paths.FONTS / "pixeloid" / "PixeloidSans.ttf",
    "pixeloid_bold": paths.FONTS / "pixeloid" / "PixeloidSans-Bold.ttf",
    "departure": paths.FONTS / "departure-mono" / "DepartureMono-Regular.otf",
    "monogram": paths.FONTS / "monogram" / "monogram.ttf",
    "sporty": paths.FONTS / "born2bsporty" / "Born2bSportyV2.ttf",
}

SOUND_FILES = {
    "flap": "phaseJump1.ogg",
    "flap_alt": "phaseJump2.ogg",
    "point": "pepSound1.ogg",
    "perfect": "pepSound3.ogg",
    "star_bronze": "powerUp7.ogg",
    "star_silver": "powerUp9.ogg",
    "star_gold": "powerUp11.ogg",
    "crash": "spaceTrash2.ogg",
    "fall": "lowDown.ogg",
    "hit_ground": "spaceTrash4.ogg",
    "ui_move": "tone1.ogg",
    "ui_click": "twoTone1.ogg",
    "ui_back": "lowRandom.ogg",
    "ui_toggle": "tone1.ogg",
    "pause": "phaserDown1.ogg",
    "unpause": "phaserUp1.ogg",
    "ready": "highUp.ogg",
    "record": "zapThreeToneUp.ogg",
    "award": "threeTone1.ogg",
    "unlock": "powerUp12.ogg",
    "deny": "lowThreeTone.ogg",
    "shield": "powerUp3.ogg",
    "slowmo": "phaserDown3.ogg",
    "magnet": "powerUp5.ogg",
    "medal": "threeTone2.ogg",
    "whoosh": "phaserUp4.ogg",
}


class Assets:
    """Everything on disk, loaded on first use and cached forever."""

    def __init__(self) -> None:
        self._images: dict[str, pygame.Surface] = {}
        self._scaled: dict[tuple[str, int, int], pygame.Surface] = {}
        self._tiles: dict[tuple[int, int], pygame.Surface] = {}
        self._fonts: dict[tuple[str, int], pygame.font.Font] = {}
        self._sounds: dict[str, pygame.mixer.Sound | None] = {}
        self._masks: dict[int, pygame.mask.Mask] = {}
        self._nine: dict[tuple[str, int, int, int], pygame.Surface] = {}
        self._flipped: dict[int, pygame.Surface] = {}
        self._inverted: dict[tuple[int, int], pygame.Surface] = {}
        self._hud: dict[tuple[str, int], pygame.Surface] = {}
        # (id(source), fill color, blend mode) -> (source, cached copy). Keeping
        # a reference to the source guarantees its id cannot be recycled.
        self._tinted: dict[tuple, tuple[pygame.Surface, pygame.Surface]] = {}

    # ------------------------------------------------------------------ images
    def image(self, path: str | Path) -> pygame.Surface:
        key = str(path)
        surface = self._images.get(key)
        if surface is None:
            full = Path(path)
            if not full.is_absolute():
                full = paths.TAPPY / path
            surface = pygame.image.load(str(full))
            surface = surface.convert_alpha() if pygame.display.get_surface() else surface
            self._images[key] = surface
        return surface

    def scaled(self, path: str | Path, size: tuple[int, int]) -> pygame.Surface:
        key = (str(path), int(size[0]), int(size[1]))
        surface = self._scaled.get(key)
        if surface is None:
            surface = pygame.transform.smoothscale(self.image(path), (key[1], key[2]))
            self._scaled[key] = surface
        return surface

    def scaled_by(self, path: str | Path, factor: float) -> pygame.Surface:
        base = self.image(path)
        size = (max(1, round(base.get_width() * factor)), max(1, round(base.get_height() * factor)))
        return self.scaled(path, size)

    # ------------------------------------------------------------------ planes
    def plane_frames(self, color: str, scale: float = PLANE_SCALE) -> list[pygame.Surface]:
        color = color if color in PLANE_COLORS else "Blue"
        return [
            self.scaled_by(paths.PLANES / f"plane{color}{i}.png", scale) for i in (1, 2, 3)
        ]

    # ------------------------------------------------------------------ cursor pack
    def tile(self, index: int, scale: int = 1) -> pygame.Surface:
        key = (int(index), int(scale))
        surface = self._tiles.get(key)
        if surface is None:
            base = self.image(paths.tile(index))
            surface = base if scale == 1 else pygame.transform.scale_by(base, scale)
            self._tiles[key] = surface
        return surface

    def tile_inverted(self, index: int, scale: int = 1) -> pygame.Surface:
        """Cursor tile with inverted colours: dark glyph + light outline.

        The pack is drawn white-on-black-outline, which reads well on dark panels;
        inverting it makes the same glyph readable on the yellow buttons.
        """
        key = (int(index), int(scale))
        cached = self._inverted.get(key)
        if cached is not None:
            return cached
        source = self.tile(index, scale)
        out = pygame.Surface(source.get_size(), pygame.SRCALPHA)
        out.fill((255, 255, 255, 255))
        out.blit(source, (0, 0), special_flags=pygame.BLEND_RGB_SUB)
        alpha = source.copy()
        alpha.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_ADD)
        out.blit(alpha, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        self._inverted[key] = out
        return out

    # ------------------------------------------------------------------ HUD digits
    def hud_digit(self, char: str, scale: float) -> pygame.Surface:
        """A Kenney fish-pack HUD digit (``hud_number_3.png``), cropped to its
        glyph box and scaled — the game's score display style."""
        char = str(char)
        if not char.isdigit():
            raise ValueError(f"not a digit: {char!r}")
        # Quantise the scale so the cache stays small: 1/64 steps are plenty.
        step = max(1, round(float(scale) * 64))
        key = (char, step)
        cached = self._hud.get(key)
        if cached is None:
            sprite = self.image(paths.FISH_HUD / f"hud_number_{char}.png")
            box = sprite.get_bounding_rect()
            factor = step / 64
            target = (max(1, round(box.w * factor)), max(1, round(box.h * factor)))
            glyph = sprite.subsurface(box)
            cached = (
                glyph
                if glyph.get_size() == target
                else pygame.transform.smoothscale(glyph, target)
            )
            self._hud[key] = cached
        return cached

    @staticmethod
    def hud_digit_gap(digit: pygame.Surface) -> int:
        """Kerning between HUD digits, proportional to their rendered height."""
        return max(2, round(digit.get_height() * 0.07))

    def hud_number_width(self, value: int | str, scale: float) -> int:
        """Rendered width of ``value`` in HUD digits at ``scale`` (with kerning)."""
        text = str(value)
        if not text:
            return 0
        digits = [self.hud_digit(char, scale) for char in text]
        gap = self.hud_digit_gap(digits[0])
        return sum(d.get_width() for d in digits) + gap * (len(digits) - 1)

    # ------------------------------------------------------------------ letters/digits
    def letter(self, char: str) -> pygame.Surface | None:
        char = char.upper()
        if "A" <= char <= "Z":
            return self.image(paths.LETTERS / f"letter{char}.png")
        if "0" <= char <= "9":
            return self.image(paths.NUMBERS / f"number{char}.png")
        return None

    # ------------------------------------------------------------------ fonts
    def font(self, face: str, size: int) -> pygame.font.Font:
        key = (face, int(size))
        font = self._fonts.get(key)
        if font is None:
            path = FONT_FILES.get(face, FONT_FILES["pixeloid"])
            font = pygame.font.Font(str(path), int(size))
            self._fonts[key] = font
        return font

    # ------------------------------------------------------------------ audio
    def sound(self, name: str) -> pygame.mixer.Sound | None:
        if name in self._sounds:
            return self._sounds[name]
        filename = SOUND_FILES.get(name)
        sound: pygame.mixer.Sound | None = None
        if filename and pygame.mixer.get_init():
            try:
                sound = pygame.mixer.Sound(str(paths.AUDIO / filename))
            except pygame.error:
                sound = None
        self._sounds[name] = sound
        return sound

    # ------------------------------------------------------------------ helpers
    def mask(self, surface: pygame.Surface) -> pygame.mask.Mask:
        key = id(surface)
        mask = self._masks.get(key)
        if mask is None:
            mask = pygame.mask.from_surface(surface, 64)
            self._masks[key] = mask
        return mask

    def flipped_v(self, surface: pygame.Surface) -> pygame.Surface:
        key = id(surface)
        flipped = self._flipped.get(key)
        if flipped is None:
            flipped = pygame.transform.flip(surface, False, True)
            self._flipped[key] = flipped
        return flipped

    def tinted(
        self,
        surface: pygame.Surface,
        color: tuple[int, int, int, int],
        *,
        add: bool = False,
        opacity: int | None = None,
    ) -> pygame.Surface:
        """Cached per-pixel recolour/alpha bake, so hot draw loops stop copying.

        ``color`` is a multiplier (or an additive colour when ``add`` is true).
        ``opacity`` is applied once, separately, for fades; this avoids squaring
        alpha when a coloured particle is faded out.
        """
        key = (id(surface), color, add, opacity)
        entry = self._tinted.get(key)
        if entry is None or entry[0] is not surface:
            out = surface.copy()
            out.fill(color, special_flags=pygame.BLEND_RGBA_ADD if add else pygame.BLEND_RGBA_MULT)
            if opacity is not None:
                out.fill((255, 255, 255, max(0, min(255, int(opacity)))),
                         special_flags=pygame.BLEND_RGBA_MULT)
            entry = (surface, out)
            self._tinted[key] = entry
            if len(self._tinted) > 2048:
                self._tinted.clear()
        return entry[1]

    def nine_slice(
        self, path: str | Path, size: tuple[int, int], border: int = 24
    ) -> pygame.Surface:
        """Stretch a rounded panel/button sprite to any size, keeping its corners crisp."""
        key = (str(path), int(size[0]), int(size[1]), int(border))
        cached = self._nine.get(key)
        if cached is not None:
            return cached

        src = self.image(path)
        sw, sh = src.get_size()
        w, h = max(border * 2 + 1, int(size[0])), max(border * 2 + 1, int(size[1]))
        b = min(border, sw // 2 - 1, sh // 2 - 1)
        out = pygame.Surface((w, h), pygame.SRCALPHA)

        cols_src = [(0, b), (b, sw - 2 * b), (sw - b, b)]
        rows_src = [(0, b), (b, sh - 2 * b), (sh - b, b)]
        cols_dst = [(0, b), (b, w - 2 * b), (w - b, b)]
        rows_dst = [(0, b), (b, h - 2 * b), (h - b, b)]

        for (sx, sw_), (dx, dw) in zip(cols_src, cols_dst):
            for (sy, sh_), (dy, dh) in zip(rows_src, rows_dst):
                piece = src.subsurface(pygame.Rect(sx, sy, sw_, sh_))
                if (sw_, sh_) != (dw, dh):
                    piece = pygame.transform.scale(piece, (dw, dh))
                out.blit(piece, (dx, dy))

        self._nine[key] = out
        return out


#: Process-wide instance — the game is a single window, a singleton is plenty.
assets = Assets()
