"""The flight itself: get-ready, flying, crashing and the game-over card."""

from __future__ import annotations

import random
import time

import pygame

from ..achievements import AWARDS_BY_KEY, evaluate
from ..constants import (
    DIFFICULTIES,
    ICON_RESTART,
    MAGNET_RADIUS,
    MEDAL_THRESHOLDS,
    PLANE_START_Y,
    POWERUP_DURATION,
    SLOWMO_FACTOR,
    SPEED_RAMP,
    THEME_EVERY,
    VIRTUAL_H,
    VIRTUAL_W,
    WHITE,
    YELLOW,
)
from ..i18n import achievement_text, t
from ..music import BIOME_TRACKS
from ..ui import Button, WidgetList
from ..world import Background, Foliage, Ground, ObstacleField, ParticleSystem, Plane, theme_at
from .base import Scene
from .play_effects import (
    EMOTE_SIZE,
    POWER_COLORS,
    POWER_ICONS,
    ActiveEmote,
    FloatingText,
    PlayEffectsMixin,
)
from .play_hud import HUD_NUMBER_SCALE, PlayHudMixin
from .play_over import OVER_NUMBER_SCALE, PlayOverMixin

# Keep the old import surface available while the implementation lives in the
# dedicated rendering modules above.
__all__ = [
    "PlayScene", "FloatingText", "ActiveEmote", "POWER_ICONS", "POWER_COLORS",
    "HUD_NUMBER_SCALE", "OVER_NUMBER_SCALE", "EMOTE_SIZE",
]

COMBO_WINDOW = 3.0         # seconds a perfect-pass chain stays alive
COMBO_REWARDS = {3: 1, 5: 2, 8: 3, 12: 5}   # combo level -> bonus stars
COMBO_COLOR = (255, 120, 190)   # pink counter that pops next to the accolade


class PlayScene(PlayHudMixin, PlayOverMixin, PlayEffectsMixin, Scene):
    opaque = True
    music = "game"

    def __init__(self, app) -> None:
        super().__init__(app)
        # Changing settings while paused applies to the next flight, not this run.
        self.difficulty = app.settings.difficulty
        self.mode = app.settings.mode
        self.config = DIFFICULTIES[self.difficulty]
        self.theme_index = 0
        self.obstacles_passed = 0
        self.difficulty_bonus = 0.0
        self.hitstop = 0.0
        self._line_timer = 0.0
        self._veil: pygame.Surface | None = None
        theme = theme_at(0)
        # Daily runs are identical for everyone playing on the same UTC date.
        # Classic runs retain the tools' global-seed behaviour for reproducible
        # autopilot tests.
        field_rng = None
        if self.mode == "daily":
            day = time.strftime("%Y-%m-%d", time.gmtime())
            field_rng = random.Random(f"botyaraplane-daily:{day}:{self.difficulty}")
        self.field = ObstacleField(self.config, theme, rng=field_rng)
        self.field.powerups_enabled = self.mode != "purist"
        self.bonuses_enabled = self.mode != "purist"

        self.music = BIOME_TRACKS[theme.key]
        # Cosmetic surprises use a private RNG so they never change obstacle rolls.
        self.reaction_rng = random.Random()
        self.background = Background(theme)
        self.ground = Ground(theme)
        self.foliage = Foliage(theme, self.ground)
        self.particles = ParticleSystem(app.settings.particle_scale)
        self.plane = Plane(app.settings.plane)
        self.world_surface = pygame.Surface((VIRTUAL_W, VIRTUAL_H)).convert()
        self.ghost_path = (self.profile.ghost_for(self.difficulty, self.mode)
                           if self.mode != "purist" else [])
        self.ghost_plane = Plane(app.settings.plane) if self.ghost_path else None
        if self.ghost_plane is not None:
            self.ghost_plane.state = "flying"
        self.ghost_time = 0.0
        self.ghost_index = 0
        self.ghost_samples: list[list[float]] = []
        self._ghost_sample_timer = 0.0

        self.state = "ready"
        self.score = 0
        self.stars = 0
        self.perfects = 0
        self.run_time = 0.0
        self.distance = 0.0
        self.biomes_seen = {theme.key}
        self.shield_saves = 0
        self.invuln = 0.0
        self.powers: dict[str, float] = {}
        self.slowmo_scale = 1.0
        self.shake = 0.0
        self.flash = 0.0
        self.floaters: list[FloatingText] = []
        self.emotes: list[ActiveEmote] = []
        self._emote_cache: dict[tuple[int, str], pygame.Surface] = {}
        self.combo = 0
        self.combo_timer = 0.0
        self.is_record = False
        self.medal: str | None = None
        self.over_anim = 0.0
        self.death_timer = 0.0
        self.hint_phase = 0.0
        self.widgets = WidgetList()
        self._summary_done = False

        self.plane.reset(y=PLANE_START_Y)

    # ------------------------------------------------------------------ setup
    @property
    def caption_key(self) -> str:
        return "play.game_over" if self.state in ("dying", "over") else "play.flying"

    def on_enter(self) -> None:
        self.audio.play("ready", 0.7)

    def on_resume(self) -> None:
        """Coming back from pause / settings."""
        self.plane.set_color(self.settings.plane)
        self.particles.budget = self.settings.particle_scale

    # ------------------------------------------------------------------ input
    def handle_event(self, event: pygame.event.Event) -> bool:
        repeated = bool(getattr(event, "repeat", False))
        if self.state == "over":
            if event.type == pygame.KEYDOWN:
                if repeated and event.key in (
                    *self.settings.keys_for("pause"), pygame.K_r,
                    pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER,
                ):
                    return True
                if event.key in self.settings.keys_for("pause"):
                    self._to_menu()
                    return True
                if event.key == pygame.K_r:
                    self._restart()
                    return True
                if event.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER):
                    if self.widgets.focused is not None:
                        return self.widgets.handle_event(event, self.app)
                    self._restart()
                    return True
            return self.widgets.handle_event(event, self.app)

        if event.type == pygame.KEYDOWN:
            if repeated:
                return True
            if event.key in self.settings.keys_for("pause"):
                self._pause()
                return True
            if event.key in self.settings.keys_for("flap"):
                self._flap()
                return True
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._flap()
            return True
        return False

    def _flap(self) -> None:
        if self.state in ("ready", "playing"):
            if self.state == "ready":
                self.state = "playing"
                self.field.ensure_ahead(self.difficulty_bonus)
            self.plane.flap(self.particles)
            self.audio.play_any(("flap", "flap_alt"), 0.55)

    def _pause(self) -> None:
        from .pause import PauseScene

        if self.state in ("ready", "playing"):
            self.audio.play("pause", 0.8)
            self.app.push(PauseScene(self.app, self))

    # ------------------------------------------------------------------ flow
    def _restart(self) -> None:
        self.app.replace(PlayScene(self.app))

    def _to_menu(self) -> None:
        from .menu import MenuScene

        self.app.replace(MenuScene(self.app))

    # ------------------------------------------------------------------ update
    @property
    def speed(self) -> float:
        ramp = SPEED_RAMP * self.config.get("score_mult", 1.0)
        base = min(self.config["max_speed"], self.config["speed"] + self.score * ramp)
        return base * self.slowmo_scale

    def update(self, dt: float) -> None:
        self.hint_phase += dt
        self.shake = max(0.0, self.shake - dt * 2.6)
        self.flash = max(0.0, self.flash - dt * 3.0)
        self.invuln = max(0.0, self.invuln - dt)
        for key in list(self.powers):
            self.powers[key] -= dt
            if self.powers[key] <= 0:
                del self.powers[key]
                self.audio.play("ui_toggle", 0.4)
                # A tiny surprise when the world starts speeding back up.
                if key == "slowmo" and self.reaction_rng.random() < 0.05:
                    self._show_emote("emote_exclamation")

        target = SLOWMO_FACTOR if "slowmo" in self.powers else 1.0
        # Restore speed smoothly over roughly one second after the power expires.
        if target < self.slowmo_scale:
            self.slowmo_scale = target
        else:
            self.slowmo_scale = min(target, self.slowmo_scale + (1.0 - SLOWMO_FACTOR) * dt)

        for floater in list(self.floaters):
            floater.life -= dt
            floater.y -= 34 * dt
            if floater.life <= 0:
                self.floaters.remove(floater)
        for emote in list(self.emotes):
            emote.life -= dt
            emote.rise += 12 * dt
            if emote.life <= 0:
                self.emotes.remove(emote)
        if self.combo > 0:
            self.combo_timer -= dt
            if self.combo_timer <= 0.0:
                self.combo = 0

        if self.state == "ready":
            self._update_ready(dt)
        elif self.state == "playing":
            self._update_playing(dt)
        elif self.state == "dying":
            self._update_dying(dt)
        else:
            self._update_over(dt)

    def _update_ready(self, dt: float) -> None:
        speed = self.config["speed"] * 0.6
        self.background.update(dt, speed)
        self.foliage.update(dt, speed)
        self.ground.update(dt, speed)
        self.plane.update(dt, None)
        self.particles.update(dt, speed * 0.4)

    def _sample_ghost(self, dt: float) -> None:
        self._ghost_sample_timer += dt
        if self._ghost_sample_timer < 0.1 or len(self.ghost_samples) >= 2000:
            return
        self._ghost_sample_timer = 0.0
        self.ghost_samples.append([
            round(self.run_time, 3), round(self.plane.x, 2), round(self.plane.y, 2),
            round(self.plane.angle, 2),
        ])

    def _update_ghost(self, dt: float) -> None:
        if self.ghost_plane is None or not self.ghost_path:
            return
        self.ghost_time += dt
        path = self.ghost_path
        while (self.ghost_index + 1 < len(path)
               and path[self.ghost_index + 1][0] <= self.ghost_time):
            self.ghost_index += 1
        if self.ghost_time > path[-1][0]:
            return
        first = path[self.ghost_index]
        second = path[min(self.ghost_index + 1, len(path) - 1)]
        span = second[0] - first[0]
        amount = max(0.0, min(1.0, (self.ghost_time - first[0]) / span)) if span > 0 else 0.0
        self.ghost_plane.x = first[1] + (second[1] - first[1]) * amount
        self.ghost_plane.y = first[2] + (second[2] - first[2]) * amount
        self.ghost_plane.angle = first[3] + (second[3] - first[3]) * amount
        self.ghost_plane.frame_time = self.ghost_time

    def _update_playing(self, dt: float) -> None:
        speed = self.speed
        self.difficulty_bonus = min(18.0, self.obstacles_passed * 0.5)
        if self.hitstop > 0.0 and dt > 0.0:
            # A short impact freeze sells the hit without changing simulation
            # timestep or allowing collisions to be skipped.
            self.hitstop = max(0.0, self.hitstop - dt)
            self.plane.update(dt * 0.12, self.particles)
            self.particles.update(dt * 0.12, speed * 0.1)
            return
        self.run_time += dt
        self.distance += speed * dt / 10.0
        if self.mode != "purist":
            self._sample_ghost(dt)
        self._update_ghost(dt)

        self.background.update(dt, speed)
        self.foliage.update(dt, speed)
        self.ground.update(dt, speed)
        magnet = (self.plane.x, self.plane.y) if "magnet" in self.powers else None
        self.field.update(dt, speed, magnet, MAGNET_RADIUS, self.difficulty_bonus)
        self.plane.update(dt, self.particles)
        self.particles.update(dt, speed * 0.25)
        self._line_timer += dt
        if self._line_timer >= 0.055 and speed > self.config["speed"] * 1.15:
            self._line_timer = 0.0
            self.particles.speed_lines(speed)

        if self.plane.y < 14:
            self.plane.y = 14
            self.plane.vy = max(0.0, self.plane.vy)

        for kind, pair in self.field.check_pass(self.plane.x, self.plane.y):
            if kind == "score":
                self.obstacles_passed += 1
                self.score += 1
                self.audio.play("point", 0.6)
                self._maybe_change_theme()
            else:
                self.perfects += 1
                if self.bonuses_enabled:
                    self.score += 1
                    self.hitstop = max(self.hitstop, 0.045)
                    self.audio.play("perfect", 0.7)
                    self.particles.ring(pair.x + 54, pair.gap_center, (255, 230, 140), 12, 120)
                    self._show_accolade()
                    if self.reaction_rng.random() < 0.05:
                        self._show_emote(self.reaction_rng.choice(("emote_star", "emote_stars", "emote_faceHappy", "emote_laugh")))
                else:
                    self.audio.play("point", 0.45)

        self._collect(dt)
        self._check_collisions()

    def _maybe_change_theme(self) -> None:
        wanted = self.obstacles_passed // THEME_EVERY
        if wanted != self.theme_index:
            self.theme_index = wanted
            theme = theme_at(self.theme_index)
            self.background.set_theme(theme)
            self.foliage.set_theme(theme)
            self.ground.set_theme(theme)
            self.field.set_theme(theme)
            self.music = BIOME_TRACKS[theme.key]
            self.audio.play_music(self.music)
            self.biomes_seen.add(theme.key)
            self.audio.play("whoosh", 0.5)
            self.floaters.append(
                FloatingText(t(f"biome.{theme.key}"), VIRTUAL_W / 2, 120, WHITE, "body")
            )

    def _collect(self, dt: float) -> None:
        stars, powers = self.field.collect(self.plane.hit_rect.inflate(16, 16))
        for star in stars:
            self.stars += star.value
            self.particles.sparkle(star.x, star.y, star.color, 10)
            self.audio.play({"bronze": "star_bronze", "silver": "star_silver", "gold": "star_gold"}[star.kind], 0.6)
            self.floaters.append(FloatingText(f"+{star.value}", star.x, star.y - 10, star.color, "tiny"))
        for power in powers:
            self._apply_power(power.kind, power.x, power.y)

    def _show_emote(self, name: str) -> None:
        style = self.reaction_rng.choice((1, 2, 5))
        # Offsets, not absolutes: the emote re-anchors to the plane every frame.
        self.emotes.append(ActiveEmote(name, 28, -34, style))
        # Avoid a pile-up if two independent surprise events land together.
        self.emotes = self.emotes[-3:]

    def _register_combo(self) -> tuple[int, int]:
        """Count a perfect pass into the running chain.

        Returns ``(combo, bonus_stars)``: the chain continues while the previous
        perfect landed less than ``COMBO_WINDOW`` seconds ago, and the levels in
        ``COMBO_REWARDS`` drop a one-time star bonus (so a long chain pays out a
        bounded total instead of farming stars per pass).
        """
        if not self.bonuses_enabled:
            self.combo = 0
            self.combo_timer = 0.0
            return 0, 0
        self.combo = self.combo + 1 if self.combo_timer > 0.0 else 1
        self.combo_timer = COMBO_WINDOW
        bonus = COMBO_REWARDS.get(self.combo, 0)
        if bonus:
            self.stars += bonus
            self.audio.play("star_bronze", 0.5)
        return self.combo, bonus

    def _show_accolade(self) -> None:
        """Popup the random perfect-pass accolade, combo counter and star bonus."""
        accolade = self.reaction_rng.choice((
            ("play.perfect", YELLOW),
            ("play.excellent", (255, 160, 74)),
            ("play.brilliant", (94, 224, 210)),
        ))
        combo, bonus = self._register_combo()
        text = t(accolade[0])
        width, _ = self.fonts.measure(text, "body", True)
        x, y = self.plane.x + 60, self.plane.y - 30
        self.floaters.append(FloatingText(text, x, y, accolade[1]))
        if combo >= 2:
            # the counter sits right of the accolade and floats up with it
            self.floaters.append(FloatingText(f"x{combo}", x + width + 12, y, COMBO_COLOR))
        if bonus:
            self.floaters.append(FloatingText(f"+{bonus}", x, y + 26, YELLOW, "tiny"))

    def _collision_emote(self) -> None:
        roll = self.reaction_rng.random()
        if roll < 0.10:
            self._show_emote("emote_faceAngry")
        elif roll < 0.40:
            self._show_emote("emote_faceSad")

    def _apply_power(self, kind: str, x: float, y: float) -> None:
        color = POWER_COLORS.get(kind, WHITE)
        self.particles.ring(x, y, color, 16, 170)
        if kind == "slowmo":
            # a violet burst right around the plane to sell the time dilation
            self.particles.ring(self.plane.x, self.plane.y, (166, 124, 255), 14, 130)
            self.particles.sparkle(self.plane.x, self.plane.y, (200, 164, 255), 12)
        self.audio.play(kind if kind in ("shield", "slowmo", "magnet") else "ui_toggle", 0.8)
        if kind == "shield":
            self.plane.shield = True
        else:
            self.powers[kind] = POWERUP_DURATION[kind]
        self.floaters.append(FloatingText(t(f"power.{kind}"), x, y - 24, color, "tiny"))

    def _ground_level(self) -> float:
        rect = self.plane.hit_rect
        # The first solid pixel varies across each tile; use the highest point
        # under the plane so a hill cannot be flown through visually.
        return min(self.ground.top_at(x) for x in (rect.left, rect.centerx, rect.right - 1))

    def _check_collisions(self) -> None:
        rect = self.plane.hit_rect
        if rect.bottom >= self._ground_level() + 4:
            if self.plane.shield:
                self._consume_shield(bounce=True)
            else:
                self._die(ground=True)
            return
        if self.invuln > 0:
            return
        pair = self.field.collides(self.plane.mask_rect, self.plane.mask())
        if pair is not None:
            if self.plane.shield:
                self._consume_shield()
                self._shatter(pair)
            else:
                self._die()

    def _consume_shield(self, bounce: bool = False) -> None:
        self.plane.shield = False
        self.invuln = 1.2
        self.shield_saves += 1
        self.shake = 0.9
        self.flash = 0.6
        self.hitstop = max(self.hitstop, 0.07)
        self.audio.play("shield", 0.9)
        self._collision_emote()
        self.particles.ring(self.plane.x, self.plane.y, (150, 220, 255), 18, 220)
        self.floaters.append(
            FloatingText(t("play.shield_saved"), self.plane.x + 20, self.plane.y - 44, (150, 220, 255), "tiny")
        )
        if bounce:
            self.plane.y = self._ground_level() - 40
            self.plane.vy = -420.0

    def _shatter(self, pair) -> None:
        self.particles.debris(pair.x + 54, pair.gap_center, (150, 120, 90), 22)
        # Keep the pair in the field so it still counts once the plane passes it.
        pair.shattered = True

    def _die(self, ground: bool = False) -> None:
        if self.state != "playing":
            return
        self.state = "dying"
        self.death_timer = 0.0
        self.hitstop = 0.0
        self.plane.kill()
        self.shake = 1.6 if self.settings.screen_shake else 0.0
        self.flash = 1.0
        self.audio.play("crash", 0.9)
        self.audio.play("fall", 0.6)
        self._collision_emote()
        self.particles.debris(self.plane.x, self.plane.y, (210, 90, 70), 18)
        if ground:
            self.plane.y = min(self.plane.y, self._ground_level() - 10)

    def _update_dying(self, dt: float) -> None:
        self.death_timer += dt
        # Death is deliberately slowed down: the fall remains readable while
        # the real-time timer still brings the result card up promptly.
        self.plane.update(dt * 0.45, None, gravity_scale=0.65)
        self.particles.update(dt * 0.45, 0.0)
        level = self._ground_level()
        if self.plane.y > level - 6:
            self.plane.y = level - 6
            if self.death_timer > 0.1 and self.state == "dying":
                self.audio.play("hit_ground", 0.7)
                self.particles.debris(self.plane.x, self.plane.y, (160, 140, 110), 14)
                self._finish()
        elif self.death_timer > 2.4:
            self._finish()

    def _finish(self) -> None:
        self.state = "over"
        self.over_anim = 0.0
        if self.ghost_samples and self.ghost_samples[-1][0] < self.run_time:
            self.ghost_samples.append([
                round(self.run_time, 3), round(self.plane.x, 2), round(self.plane.y, 2),
                round(self.plane.angle, 2),
            ])
        self._summarise()
        self._build_over_buttons()

    def _update_over(self, dt: float) -> None:
        self.over_anim = min(1.0, self.over_anim + dt * 2.6)
        self.particles.update(dt, 0.0)
        self.widgets.update(dt)

    # ------------------------------------------------------------------ summary
    def _summarise(self) -> None:
        if self._summary_done:
            return
        self._summary_done = True
        run = {
            "score": self.score,
            "stars": self.stars,
            "perfects": self.perfects,
            "time": self.run_time,
            "distance": self.distance,
            "difficulty": self.difficulty,
            "mode": self.mode,
            "plane": self.plane.color,
            "biomes": len(self.biomes_seen),
            "shield_saves": self.shield_saves,
            "crashed": True,
        }
        self.medal = next((name for name, need in MEDAL_THRESHOLDS if self.score >= need), None)
        self.is_record = self.profile.register_run(run)
        if (self.mode != "purist" and self.score > 0
                and (self.is_record or not self.ghost_path)):
            self.profile.save_ghost(self.difficulty, self.mode, self.ghost_samples)
        unlocked = evaluate(run, self.profile)
        self.profile.grant(unlocked)
        self.profile.save()

        if self.is_record and self.score > 0:
            self.audio.play("record", 0.9)
        elif self.medal:
            self.audio.play("medal", 0.8)
        for key in unlocked:
            award = AWARDS_BY_KEY.get(key)
            self.app.toast(
                achievement_text(key, "name"),
                achievement_text(key, "desc"),
                icon=award.icon if award else None,
            )
            self.audio.play("award", 0.7)

    def _build_over_buttons(self) -> None:
        self.widgets.clear()
        retry = Button(
            pygame.Rect(0, 0, 176, 50),
            lambda: t("play.retry"),
            lambda a: self._restart(),
            icon=ICON_RESTART,
        )
        retry.rect.center = (VIRTUAL_W // 2 - 96, 408)
        menu = Button(
            pygame.Rect(0, 0, 176, 50),
            lambda: t("play.to_menu"),
            lambda a: self._to_menu(),
        )
        menu.rect.center = (VIRTUAL_W // 2 + 96, 408)
        self.widgets.add(retry)
        self.widgets.add(menu)

    def toast_layout(self) -> tuple[int, int, int] | None:
        # the game-over panel owns the middle of the screen, so the column
        # slides into the free strip on its right instead of covering it.
        if self.state == "over":
            return (VIRTUAL_W - 4, 102, 170)
        return None

    def cursor_kind(self) -> str:
        if self.state == "over":
            return self.widgets.hovered_cursor() or "pointer"
        return "pointer"

    # ------------------------------------------------------------------ draw
    def draw(self, surface: pygame.Surface) -> None:
        world = self.world_surface
        self.background.draw(world)
        self.foliage.draw(world)
        self.field.draw(world)
        self._draw_ghost(world)
        self.particles.draw(world)
        self.plane.draw(world)
        self.ground.draw(world)

        offset = (0, 0)
        if self.shake > 0.01 and self.settings.screen_shake:
            power = self.shake * 9
            offset = (self.reaction_rng.uniform(-power, power),
                      self.reaction_rng.uniform(-power, power))
        surface.blit(world, offset)

        if self.flash > 0.01 and self.settings.screen_flash:
            if self._veil is None:
                self._veil = pygame.Surface((VIRTUAL_W, VIRTUAL_H), pygame.SRCALPHA)
            self._veil.fill((255, 255, 255, int(120 * self.flash)))
            surface.blit(self._veil, (0, 0))

        self._draw_floaters(surface)
        self._draw_emotes(surface)
        if self.state == "ready":
            self._draw_ready(surface)
        self._draw_hud(surface)
        if self.state == "over":
            self._draw_over(surface)
