"""Rock pairs, their stars and power-ups, plus the spawner that keeps them coming."""

from __future__ import annotations

import math
import random

import pygame

from ..assets import assets
from ..constants import (
    GROUND_H,
    PERFECT_WINDOW,
    PLANE_START_Y,
    POWERUP_CHANCE,
    VIRTUAL_H,
    VIRTUAL_W,
)
from .pickups import PowerUp, Star
from .themes import Theme, THEMES

ROCK_W = 108
ROCK_H = 239
CEILING_MARGIN = 44
GROUND_MARGIN = 30
MAX_GAP_STEP = 118     # how far the gap centre may wander between two rocks
FIRST_PAIR_X = VIRTUAL_W + 230


class RockPair:
    __slots__ = ("x", "gap_top", "gap_h", "theme", "index", "scored", "perfect", "shattered")

    def __init__(self, x: float, gap_top: float, gap_h: float, theme: Theme, index: int) -> None:
        self.x = x
        self.gap_top = gap_top
        self.gap_h = gap_h
        self.theme = theme
        self.index = index
        self.scored = False
        self.perfect = False
        self.shattered = False

    # ------------------------------------------------------------------ geometry
    @property
    def gap_center(self) -> float:
        return self.gap_top + self.gap_h / 2

    @property
    def top_rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x), int(self.gap_top - ROCK_H), ROCK_W, ROCK_H)

    @property
    def bottom_rect(self) -> pygame.Rect:
        return pygame.Rect(int(self.x), int(self.gap_top + self.gap_h), ROCK_W, ROCK_H)

    # ------------------------------------------------------------------ frame
    def update(self, dt: float, scroll: float) -> None:
        self.x -= scroll * dt

    def draw(self, surface: pygame.Surface) -> None:
        if self.shattered:
            return
        top = assets.image(self.theme.rock_down)
        bottom = assets.image(self.theme.rock)
        surface.blit(top, self.top_rect.topleft)
        surface.blit(bottom, self.bottom_rect.topleft)

    def collides(self, rect: pygame.Rect, mask: pygame.mask.Mask) -> bool:
        if self.shattered:
            return False
        for sprite_name, sprite_rect in (
            (self.theme.rock_down, self.top_rect),
            (self.theme.rock, self.bottom_rect),
        ):
            if not sprite_rect.colliderect(rect):
                continue
            rock_mask = assets.mask(assets.image(sprite_name))
            offset = (sprite_rect.x - rect.x, sprite_rect.y - rect.y)
            if mask.overlap(rock_mask, offset):
                return True
        return False


class ObstacleField:
    """Spawns rock pairs at a steady spacing and keeps pickups in sync."""

    def __init__(self, config: dict, theme: Theme = THEMES[0], rng: random.Random | None = None) -> None:
        self.config = config
        self.theme = theme
        # Seed once from the global RNG (so tools can seed a run), then keep
        # obstacle rolls independent of particles, sound and other cosmetics.
        self.random = rng if rng is not None else random.Random(random.getrandbits(64))
        # A supplied RNG is used by daily/seeded runs. Pickups must use the same
        # determinism too: their phase affects both bobbing and collision rects.
        self._deterministic = rng is not None
        self.pairs: list[RockPair] = []
        self.stars: list[Star] = []
        self.powerups: list[PowerUp] = []
        self.spawned = 0
        self.last_gap_center = PLANE_START_Y
        self.enabled = True
        self.powerups_enabled = True

    # ------------------------------------------------------------------ setup
    def reset(self, theme: Theme | None = None) -> None:
        self.pairs.clear()
        self.stars.clear()
        self.powerups.clear()
        self.spawned = 0
        self.last_gap_center = PLANE_START_Y
        if theme is not None:
            self.theme = theme

    def set_theme(self, theme: Theme) -> None:
        self.theme = theme

    # ------------------------------------------------------------------ spawning
    def _pick_gap_top(self, gap_h: float) -> float:
        floor_y = VIRTUAL_H - GROUND_H
        low = CEILING_MARGIN
        high = min(ROCK_H, floor_y - GROUND_MARGIN - gap_h)
        high = max(low + 4, high)
        if self.spawned == 0:
            # the very first gap sits right in front of the plane
            return max(low, min(high, PLANE_START_Y - gap_h / 2))
        # keep consecutive gaps reachable, and nudge away from the edges
        step = self.random.uniform(-MAX_GAP_STEP, MAX_GAP_STEP)
        target = self.last_gap_center + step
        middle = (low + high + gap_h) / 2
        target += (middle - target) * 0.18
        return max(low, min(high, target - gap_h / 2))

    def spawn(self, x: float, difficulty_bonus: float = 0.0) -> RockPair:
        gap_h = max(120.0, self.config["gap"] - difficulty_bonus)
        gap_top = self._pick_gap_top(gap_h)
        pair = RockPair(x, gap_top, gap_h, self.theme, self.spawned)
        self.pairs.append(pair)
        self.spawned += 1
        self.last_gap_center = pair.gap_center

        if self.random.random() < self.config["star_chance"]:
            self._spawn_stars(pair)
        powerup_roll = self.random.random()
        if powerup_roll < POWERUP_CHANCE and self.spawned > 2:
            # Keep drawing the kind even in purist mode: disabling a reward must
            # not shift the RNG stream and change later rocks or star clusters.
            kind = self.random.choice(("shield", "slowmo", "magnet"))
            if self.powerups_enabled:
                phase = (self.spawned * 1.37) % math.tau if self._deterministic else None
                self.powerups.append(PowerUp(x + ROCK_W / 2 + 150, pair.gap_center, kind, phase=phase))
        return pair

    def _spawn_stars(self, pair: RockPair) -> None:
        roll = self.random.random()
        kind = "gold" if roll > 0.93 else "silver" if roll > 0.72 else "bronze"
        count = 1 if roll > 0.72 else self.random.choice((1, 2, 3))
        base_x = pair.x + ROCK_W / 2
        spread = min(70.0, pair.gap_h * 0.3)
        # Rare gold/silver clusters sit near a lip of the gap: a larger reward
        # for taking a risk, while ordinary clusters remain in the safe centre.
        risky = roll > 0.86
        if risky:
            center_y = (pair.gap_top + 18.0 if self.random.random() < 0.5
                        else pair.gap_top + pair.gap_h - 18.0)
        else:
            center_y = pair.gap_center
        for i in range(count):
            offset = (i - (count - 1) / 2) * (spread / max(1, count - 1) if count > 1 else 0)
            y = max(pair.gap_top + 12.0,
                    min(pair.gap_top + pair.gap_h - 12.0, center_y + offset))
            phase = (pair.index * 1.71 + i * 2.13) % math.tau if self._deterministic else None
            self.stars.append(Star(base_x, y, kind, phase=phase))

    def ensure_ahead(self, difficulty_bonus: float = 0.0) -> None:
        if not self.enabled:
            return
        spacing = self.config["spacing"]
        while not self.pairs or self.pairs[-1].x < VIRTUAL_W + 40:
            next_x = (self.pairs[-1].x + spacing) if self.pairs else FIRST_PAIR_X
            self.spawn(next_x, difficulty_bonus)

    # ------------------------------------------------------------------ frame
    def update(
        self,
        dt: float,
        scroll: float,
        magnet_target: tuple[float, float] | None = None,
        magnet_radius: float = 0.0,
        difficulty_bonus: float = 0.0,
    ) -> None:
        for pair in self.pairs:
            pair.update(dt, scroll)
        self.pairs = [p for p in self.pairs if p.x + ROCK_W > -20]

        for star in self.stars:
            star.update(dt, scroll, magnet_target, magnet_radius)
        self.stars = [s for s in self.stars if not s.dead and s.x > -40]

        for power in self.powerups:
            power.update(dt, scroll)
        self.powerups = [p for p in self.powerups if not p.dead and p.x > -40]

        self.ensure_ahead(difficulty_bonus)

    # ------------------------------------------------------------------ queries
    def check_pass(self, plane_x: float, plane_y: float) -> list[tuple[str, RockPair]]:
        """Score pairs the plane has just flown past."""
        events: list[tuple[str, RockPair]] = []
        for pair in self.pairs:
            if not pair.scored and pair.x + ROCK_W < plane_x:
                pair.scored = True
                events.append(("score", pair))
                if not pair.shattered and abs(plane_y - pair.gap_center) <= PERFECT_WINDOW:
                    pair.perfect = True
                    events.append(("perfect", pair))
        return events

    def collides(self, rect: pygame.Rect, mask: pygame.mask.Mask) -> RockPair | None:
        for pair in self.pairs:
            if pair.collides(rect, mask):
                return pair
        return None

    def collect(self, rect: pygame.Rect) -> tuple[list[Star], list[PowerUp]]:
        stars = [s for s in self.stars if not s.dead and s.rect.colliderect(rect)]
        powers = [p for p in self.powerups if not p.dead and p.rect.colliderect(rect)]
        for item in (*stars, *powers):
            item.dead = True
        return stars, powers

    # ------------------------------------------------------------------ draw
    def draw(self, surface: pygame.Surface) -> None:
        for pair in self.pairs:
            pair.draw(surface)
        for star in self.stars:
            star.draw(surface)
        for power in self.powerups:
            power.draw(surface)
