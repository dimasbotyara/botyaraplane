"""The player's plane: physics, propeller animation, tilt, masks and effects."""

from __future__ import annotations

import math
from functools import lru_cache

import pygame

from ..assets import assets
from ..constants import (
    FLAP_IMPULSE,
    GRAVITY,
    MAX_FALL_SPEED,
    PLANE_TRAILS,
    PLANE_X,
    PROP_FPS,
    TILT_DOWN,
    TILT_UP,
    WHITE,
)

ANGLE_STEP = 6     # degrees a cached rotation is quantised to
MASK_SHRINK = 0.86  # the hit mask is a little smaller than the sprite (forgiving)


@lru_cache(maxsize=32)
def _shield_bubble(radius: int) -> pygame.Surface:
    bubble = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
    pygame.draw.circle(bubble, (120, 200, 255, 70), (radius, radius), radius)
    pygame.draw.circle(bubble, (190, 235, 255, 180), (radius, radius), radius, 3)
    return bubble


class Plane:
    def __init__(self, color: str = "Blue") -> None:
        self.color = color
        self.x = PLANE_X
        self.y = 240.0
        self.vy = 0.0
        self.angle = 0.0
        self.frame_time = 0.0
        self.alive = True
        self.state = "idle"          # idle | flying | dead
        self.shield = False
        self.flash = 0.0
        self.spin = 0.0
        self.bob_phase = 0.0
        self._rot_cache: dict[tuple, pygame.Surface] = {}
        self._mask_cache: dict[tuple, pygame.mask.Mask] = {}
        self._puff_timer = 0.0

    # ------------------------------------------------------------------ setup
    def set_color(self, color: str) -> None:
        if color != self.color:
            self.color = color
            self._rot_cache.clear()
            self._mask_cache.clear()

    def reset(self, x: float | None = None, y: float = 240.0) -> None:
        self.x = PLANE_X if x is None else x
        self.y = y
        self.vy = 0.0
        self.angle = 0.0
        self.spin = 0.0
        self.alive = True
        self.state = "idle"
        self.shield = False
        self.flash = 0.0

    # ------------------------------------------------------------------ control
    def flap(self, particles=None) -> None:
        if self.state == "dead":
            return
        self.state = "flying"
        self.vy = FLAP_IMPULSE
        self.angle = TILT_UP
        if particles is not None:
            particles.puff(self.x - 26, self.y + 14, 3,
                           color=PLANE_TRAILS.get(self.color, WHITE))

    def kill(self) -> None:
        self.state = "dead"
        self.alive = False
        self.vy = min(self.vy, -170.0)
        self.spin = 260.0
        self.flash = 0.25

    # ------------------------------------------------------------------ frame
    @property
    def frame_index(self) -> int:
        return int(self.frame_time * PROP_FPS) % 3

    def update(self, dt: float, particles=None, gravity_scale: float = 1.0) -> None:
        self.frame_time += dt
        self.flash = max(0.0, self.flash - dt)

        if self.state == "idle":
            self.bob_phase += dt * 3.0
            self.y += math.sin(self.bob_phase) * 18.0 * dt
            self.angle += (math.sin(self.bob_phase) * 6.0 - self.angle) * min(1.0, dt * 4)
        elif self.state == "flying":
            self.vy = min(MAX_FALL_SPEED, self.vy + GRAVITY * gravity_scale * dt)
            self.y += self.vy * dt
            target = TILT_UP if self.vy < 0 else min(TILT_DOWN, self.vy * 0.12)
            speed = 7.0 if self.vy < 0 else 3.4
            self.angle += (target - self.angle) * min(1.0, dt * speed)
        else:  # dead
            self.vy = min(MAX_FALL_SPEED, self.vy + GRAVITY * 1.25 * gravity_scale * dt)
            self.y += self.vy * dt
            self.angle += self.spin * dt

        if particles is not None and self.state == "flying":
            self._puff_timer += dt
            if self._puff_timer > 0.11:
                self._puff_timer = 0.0
                particles.puff(self.x - 30, self.y + 12, 1, speed=40,
                               color=PLANE_TRAILS.get(self.color, WHITE))

    # ------------------------------------------------------------------ visuals
    def current_frame(self) -> pygame.Surface:
        return assets.plane_frames(self.color)[self.frame_index]

    def rotated(self) -> pygame.Surface:
        angle = round(self.angle / ANGLE_STEP) * ANGLE_STEP
        key = (self.color, self.frame_index, angle % 360)
        surface = self._rot_cache.get(key)
        if surface is None:
            surface = pygame.transform.rotate(self.current_frame(), -angle)
            self._rot_cache[key] = surface
            if len(self._rot_cache) > 400:
                self._rot_cache.clear()
        return surface

    @property
    def rect(self) -> pygame.Rect:
        return self.rotated().get_rect(center=(int(self.x), int(self.y)))

    @property
    def hit_rect(self) -> pygame.Rect:
        """Slightly forgiving collision box."""
        return self.rect.inflate(-14, -12)

    def _mask_surface(self) -> pygame.Surface:
        rotated = self.rotated()
        width = max(1, int(rotated.get_width() * MASK_SHRINK))
        height = max(1, int(rotated.get_height() * MASK_SHRINK))
        return pygame.transform.scale(rotated, (width, height))

    def mask(self) -> pygame.mask.Mask:
        angle = round(self.angle / ANGLE_STEP) * ANGLE_STEP
        key = (self.color, self.frame_index, angle % 360)
        mask = self._mask_cache.get(key)
        if mask is None:
            mask = pygame.mask.from_surface(self._mask_surface(), 80)
            self._mask_cache[key] = mask
            if len(self._mask_cache) > 400:
                self._mask_cache.clear()
        return mask

    @property
    def mask_rect(self) -> pygame.Rect:
        """Screen rect that the collision mask lives in."""
        return self.mask().get_rect(center=(int(self.x), int(self.y)))

    def draw(self, surface: pygame.Surface) -> None:
        sprite = self.rotated()
        rect = sprite.get_rect(center=(int(self.x), int(self.y)))

        if self.shield:
            radius = 46 + int(math.sin(self.frame_time * 7.0) * 3)
            bubble = _shield_bubble(radius)
            surface.blit(bubble, bubble.get_rect(center=rect.center))

        shadow = assets.tinted(sprite, (0, 0, 0, 90))
        surface.blit(shadow, rect.move(3, 5))
        surface.blit(sprite, rect)

        if self.state == "flying":
            # Two cheap arcs read as a spinning propeller vortex and avoid a
            # per-frame transparent surface allocation.
            cx, cy = rect.centerx - 23, rect.centery + 8
            phase = self.frame_time * 15.0
            color = PLANE_TRAILS.get(self.color, WHITE)
            pygame.draw.arc(surface, color, pygame.Rect(cx - 10, cy - 10, 20, 20),
                            phase, phase + 4.4, 1)
            pygame.draw.arc(surface, color, pygame.Rect(cx - 7, cy - 7, 14, 14),
                            -phase, -phase + 3.8, 1)

        if self.flash > 0.0:
            alpha = int(220 * min(1.0, self.flash * 4)) // 16 * 16
            glow = assets.tinted(sprite, (*WHITE, alpha))
            surface.blit(glow, rect, special_flags=pygame.BLEND_RGBA_ADD)
