"""Cheap particle effects: engine puffs, sparkles, crash debris, speed lines."""

from __future__ import annotations

import math
import random

import pygame

from ..assets import assets
from ..constants import VIRTUAL_H, WHITE


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "kind", "size",
                 "color", "rot", "spin", "sprite", "gravity", "fade")

    def __init__(self, x, y, vx, vy, life, kind, size=4.0, color=WHITE,
                 sprite=None, gravity=0.0, spin=0.0, fade=True):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.life = life
        self.max_life = life
        self.kind = kind
        self.size = size
        self.color = color
        self.sprite = sprite
        self.gravity = gravity
        self.rot = random.uniform(0, 360)
        self.spin = spin
        self.fade = fade


class ParticleSystem:
    def __init__(self, budget: float = 1.0) -> None:
        self.budget = budget
        self.items: list[Particle] = []
        self.max_items = 320

    # ------------------------------------------------------------------ spawn
    def _count(self, base: int) -> int:
        return max(1, int(round(base * self.budget)))

    def puff(self, x: float, y: float, count: int = 1, speed: float = 60.0) -> None:
        for _ in range(self._count(count)):
            self.items.append(
                Particle(
                    x + random.uniform(-4, 4), y + random.uniform(-5, 5),
                    -speed + random.uniform(-25, 10), random.uniform(-18, 18),
                    random.uniform(0.45, 0.85), "puff",
                    size=random.uniform(0.35, 0.65),
                    sprite="puffSmall.png" if random.random() < 0.6 else "puffLarge.png",
                )
            )
        self._trim()

    def sparkle(self, x: float, y: float, color=(255, 220, 120), count: int = 8) -> None:
        for _ in range(self._count(count)):
            angle = random.uniform(0, math.tau)
            speed = random.uniform(40, 170)
            self.items.append(
                Particle(x, y, math.cos(angle) * speed, math.sin(angle) * speed,
                         random.uniform(0.3, 0.7), "spark",
                         size=random.uniform(2, 4), color=color, gravity=120.0)
            )
        self._trim()

    def debris(self, x: float, y: float, color=(220, 90, 80), count: int = 14) -> None:
        for _ in range(self._count(count)):
            angle = random.uniform(-math.pi, 0.2)
            speed = random.uniform(90, 300)
            self.items.append(
                Particle(x, y, math.cos(angle) * speed, math.sin(angle) * speed,
                         random.uniform(0.6, 1.3), "spark",
                         size=random.uniform(2.5, 5.5), color=color,
                         gravity=720.0, spin=random.uniform(-360, 360))
            )
        self._trim()

    def ring(self, x: float, y: float, color=(255, 255, 255), count: int = 14, speed: float = 150.0) -> None:
        total = self._count(count)
        for i in range(total):
            angle = math.tau * i / max(1, total)
            self.items.append(
                Particle(x, y, math.cos(angle) * speed, math.sin(angle) * speed,
                         0.45, "spark", size=3.0, color=color)
            )
        self._trim()

    def _trim(self) -> None:
        if len(self.items) > self.max_items:
            del self.items[: len(self.items) - self.max_items]

    # ------------------------------------------------------------------ frame
    def clear(self) -> None:
        self.items.clear()

    def update(self, dt: float, scroll: float = 0.0) -> None:
        for particle in list(self.items):
            particle.life -= dt
            if particle.life <= 0:
                self.items.remove(particle)
                continue
            particle.vy += particle.gravity * dt
            particle.x += (particle.vx - scroll) * dt
            particle.y += particle.vy * dt
            particle.rot += particle.spin * dt
            if particle.x < -60 or particle.y > VIRTUAL_H + 60:
                self.items.remove(particle)

    def draw(self, surface: pygame.Surface) -> None:
        for particle in self.items:
            ratio = max(0.0, min(1.0, particle.life / particle.max_life))
            if particle.kind == "puff" and particle.sprite:
                scale = particle.size * (1.6 - ratio)
                sprite = assets.scaled_by(particle.sprite, max(0.12, scale))
                ghost = sprite.copy()
                ghost.fill((255, 255, 255, int(190 * ratio)), special_flags=pygame.BLEND_RGBA_MULT)
                surface.blit(ghost, (particle.x - sprite.get_width() / 2,
                                     particle.y - sprite.get_height() / 2))
            else:
                size = max(1, int(particle.size * (0.5 + ratio)))
                alpha = int(255 * ratio) if particle.fade else 255
                chunk = pygame.Surface((size, size), pygame.SRCALPHA)
                chunk.fill((*particle.color, alpha))
                surface.blit(chunk, (particle.x - size / 2, particle.y - size / 2))
