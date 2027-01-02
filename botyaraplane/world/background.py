"""Parallax sky: the Kenney backdrop plus drifting cloud puffs, tinted per biome."""

from __future__ import annotations

import random

import pygame

from ..assets import assets
from ..constants import VIRTUAL_H, VIRTUAL_W
from .themes import Theme, THEMES

# Rounded lobes that overlap into one silhouette, in unit coordinates.
CLOUD_LOBES = (
    (0.20, 0.62, 0.31, 0.46),
    (0.40, 0.43, 0.38, 0.66),
    (0.66, 0.55, 0.36, 0.53),
    (0.84, 0.66, 0.27, 0.40),
)


class Cloud:
    __slots__ = ("x", "y", "scale", "speed", "alpha", "big")

    def __init__(self, x: float, y: float, scale: float, speed: float, alpha: int, big: bool) -> None:
        self.x = x
        self.y = y
        self.scale = scale
        self.speed = speed
        self.alpha = alpha
        self.big = big


class Background:
    """Three layers: tinted backdrop, far clouds, near clouds."""

    _cloud_surfaces: dict[tuple[bool, int, int, int], pygame.Surface] = {}
    #: Set to False after the first puff proves this build mangles alpha in
    #: ``smoothscale`` — the box-filter fallback then takes over (see below).
    _smoothscale_keeps_alpha: bool = True

    @classmethod
    def _cloud_image(cls, big: bool, scale: float, alpha: int) -> pygame.Surface:
        """Build a clean, antialiased puff instead of enlarging the tiny 25px PNG.

        The silhouette is drawn at 3x and reduced once. Two pitfalls are handled
        explicitly so a puff can never show up as a dark box:

        * transparent pixels start as *white* with alpha 0, so downscaling can
          never pull colour towards black (the classic dark-fringe bug);
        * the per-cloud opacity is baked into the per-pixel alpha channel with
          ``BLEND_RGBA_MULT`` — no ``set_alpha`` anywhere, whose interaction
          with SRCALPHA surfaces differs between pygame builds.
        """
        base_w, base_h = (82, 48) if big else (58, 36)
        width = max(1, round(base_w * scale))
        height = max(1, round(base_h * scale))
        alpha = max(0, min(255, int(alpha)))
        key = (big, width, height, alpha)
        cached = cls._cloud_surfaces.get(key)
        if cached is not None:
            return cached

        factor = 3
        source = pygame.Surface((base_w * factor, base_h * factor), pygame.SRCALPHA)
        source.fill((255, 255, 255, 0))  # white where nothing is drawn
        rects = [
            pygame.Rect(
                round((cx - rw / 2) * source.get_width()),
                round((cy - rh / 2) * source.get_height()),
                round(rw * source.get_width()),
                round(rh * source.get_height()),
            )
            for cx, cy, rw, rh in CLOUD_LOBES
        ]
        for rect in rects:
            pygame.draw.ellipse(source, (113, 155, 180, 72), rect.move(0, round(4 * factor)))
        for rect in rects:
            pygame.draw.ellipse(source, (255, 255, 255, 246), rect)

        if cls._smoothscale_keeps_alpha:
            result = pygame.transform.smoothscale(source, (width, height))
            if result.get_at((0, 0)).a != 0:
                # This pygame build dropped the alpha channel: stop trusting it.
                cls._smoothscale_keeps_alpha = False
                result = cls._box_scale(source, (width, height))
        else:
            result = cls._box_scale(source, (width, height))

        if alpha < 255:
            result.fill((255, 255, 255, alpha), special_flags=pygame.BLEND_RGBA_MULT)
        cls._cloud_surfaces[key] = result
        return result

    @staticmethod
    def _box_scale(source: pygame.Surface, size: tuple[int, int]) -> pygame.Surface:
        """Area-average downscale used only when smoothscale eats the alpha."""
        sw, sh = source.get_size()
        tw, th = size
        out = pygame.Surface(size, pygame.SRCALPHA)
        step_x, step_y = sw / tw, sh / th
        for ty in range(th):
            y0 = int(ty * step_y)
            y1 = max(y0 + 1, int((ty + 1) * step_y))
            for tx in range(tw):
                x0 = int(tx * step_x)
                x1 = max(x0 + 1, int((tx + 1) * step_x))
                red = green = blue = alpha_sum = count = 0
                for yy in range(y0, y1):
                    for xx in range(x0, x1):
                        r, g, b, a = source.get_at((xx, yy))
                        red += r
                        green += g
                        blue += b
                        alpha_sum += a
                        count += 1
                if count:
                    out.set_at((tx, ty),
                               (red // count, green // count, blue // count, alpha_sum // count))
        return out

    def __init__(self, theme: Theme = THEMES[0]) -> None:
        self.theme = theme
        self.tint = list(theme.tint)
        self.offset = 0.0
        self.clouds: list[Cloud] = []
        self._spawn_initial()

    # ------------------------------------------------------------------ clouds
    def _new_cloud(self, x: float | None = None) -> Cloud:
        big = random.random() < 0.55
        # Quantised so the puff cache stays tiny: 1/20 scale steps, 16-value alpha buckets.
        scale = round(random.uniform(0.78, 1.35) if big else random.uniform(0.72, 1.28), 2)
        alpha = random.randrange(6, 14) * 16
        return Cloud(
            x if x is not None else VIRTUAL_W + random.uniform(10, 260),
            random.uniform(20, VIRTUAL_H * 0.62),
            scale,
            random.uniform(0.08, 0.30),
            alpha,
            big,
        )

    def _spawn_initial(self) -> None:
        self.clouds = [self._new_cloud(random.uniform(-100, VIRTUAL_W)) for _ in range(9)]

    # ------------------------------------------------------------------ frame
    def set_theme(self, theme: Theme) -> None:
        self.theme = theme

    def update(self, dt: float, speed: float) -> None:
        self.offset = (self.offset + speed * 0.18 * dt) % VIRTUAL_W
        for cloud in self.clouds:
            cloud.x -= speed * cloud.speed * dt
            if cloud.x < -220:
                fresh = self._new_cloud()
                cloud.x, cloud.y = fresh.x, fresh.y
                cloud.scale, cloud.speed = fresh.scale, fresh.speed
                cloud.alpha, cloud.big = fresh.alpha, fresh.big
        # smooth biome colour transition
        for i, target in enumerate(self.theme.tint):
            self.tint[i] += (target - self.tint[i]) * min(1.0, dt * 1.6)

    def draw(self, surface: pygame.Surface) -> None:
        # Quantise the slowly transitioning tint so the tinted surfaces remain
        # cache-friendly. Tinting the sprites avoids a full-screen blend pass.
        tint = tuple(max(0, min(255, int(round(c / 8) * 8))) for c in self.tint)
        sky = assets.image("background.png")
        if tint != (255, 255, 255):
            sky = assets.tinted(sky, (*tint, 255))
        x = -int(self.offset)
        surface.blit(sky, (x, 0))
        surface.blit(sky, (x + VIRTUAL_W, 0))

        for cloud in self.clouds:
            # per-pixel alpha only — never surface-level set_alpha
            cloud_surface = self._cloud_image(cloud.big, cloud.scale, cloud.alpha)
            if tint != (255, 255, 255):
                cloud_surface = assets.tinted(cloud_surface, (*tint, 255))
            surface.blit(cloud_surface, (int(cloud.x), int(cloud.y)))
