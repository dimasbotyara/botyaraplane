"""The flight itself: get-ready, flying, crashing and the game-over card."""

from __future__ import annotations

import math
import random

import pygame

from ..achievements import AWARDS_BY_KEY, evaluate
from .. import paths
from ..assets import assets
from ..constants import (
    DIFFICULTIES,
    ICON_HOURGLASS,
    ICON_RESTART,
    ICON_SHIELD_FULL,
    ICON_MAGNET,
    ICON_SPARKLE,
    INK,
    INK_SOFT,
    MAGNET_RADIUS,
    MEDAL_THRESHOLDS,
    PAPER,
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
from ..ui import Button, WidgetList, draw_dim, draw_panel, draw_soft_rect
from ..world import Background, Foliage, Ground, ObstacleField, ParticleSystem, Plane, theme_at
from .base import Scene
from .common import draw_word

POWER_ICONS = {
    "shield": (ICON_SHIELD_FULL,),
    "slowmo": ICON_HOURGLASS,
    "magnet": (ICON_MAGNET,),
}
POWER_COLORS = {
    "shield": (120, 200, 255),
    "slowmo": (190, 160, 255),
    "magnet": (255, 190, 90),
}

# Scores are drawn with the Kenney fish-pack HUD digits (hud_number_X.png),
# sourced from the 128px Double set so they stay crisp when scaled.
HUD_NUMBER_SCALE = 0.56    # ~44 px glyph: the big centred score while flying
OVER_NUMBER_SCALE = 0.43   # ~34 px glyph: score / best rows on the game-over card

COMBO_WINDOW = 3.0         # seconds a perfect-pass chain stays alive
COMBO_REWARDS = {3: 1, 5: 2, 8: 3, 12: 5}   # combo level -> bonus stars
COMBO_COLOR = (255, 120, 190)   # pink counter that pops next to the accolade
EMOTE_SIZE = 40            # px — emotes read better a touch smaller than 48


class FloatingText:
    __slots__ = ("text", "x", "y", "life", "color", "role")

    def __init__(self, text: str, x: float, y: float, color=WHITE, role: str = "body") -> None:
        self.text = text
        self.x = x
        self.y = y
        self.life = 1.1
        self.color = color
        self.role = role


class ActiveEmote:
    """A brief decorative reaction that rides along with the plane."""

    __slots__ = ("name", "dx", "dy", "rise", "life", "duration", "style")

    def __init__(self, name: str, dx: float, dy: float, style: int) -> None:
        self.name = name
        self.dx = dx            # offset from the plane, captured at spawn
        self.dy = dy
        self.rise = 0.0         # gentle float-up accumulated over the lifetime
        self.life = 3.0
        self.duration = 3.0
        self.style = style


class PlayScene(Scene):
    opaque = True
    music = "game"

    def __init__(self, app) -> None:
        super().__init__(app)
        # Changing settings while paused applies to the next flight, not this run.
        self.difficulty = app.settings.difficulty
        self.config = DIFFICULTIES[self.difficulty]
        self.theme_index = 0
        self.obstacles_passed = 0
        theme = theme_at(0)
        self.field = ObstacleField(self.config, theme)

        self.music = random.choice(("game", "game_alt"))
        # Cosmetic surprises use a private RNG so they never change obstacle rolls.
        self.reaction_rng = random.Random()
        self.background = Background(theme)
        self.ground = Ground(theme)
        self.foliage = Foliage(theme, self.ground)
        self.particles = ParticleSystem(app.settings.particle_scale)
        self.plane = Plane(app.settings.plane)
        self.world_surface = pygame.Surface((VIRTUAL_W, VIRTUAL_H)).convert()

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
    def on_enter(self) -> None:
        self.audio.play("ready", 0.7)

    def on_resume(self) -> None:
        """Coming back from pause / settings."""
        self.plane.set_color(self.settings.plane)
        self.particles.budget = self.settings.particle_scale

    # ------------------------------------------------------------------ input
    def handle_event(self, event: pygame.event.Event) -> bool:
        if self.state == "over":
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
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
            if event.key in (pygame.K_ESCAPE, pygame.K_p):
                self._pause()
                return True
            if event.key in (pygame.K_SPACE, pygame.K_w, pygame.K_UP):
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
                self.field.ensure_ahead()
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

    def _update_playing(self, dt: float) -> None:
        speed = self.speed
        self.run_time += dt
        self.distance += speed * dt / 10.0

        self.background.update(dt, speed)
        self.foliage.update(dt, speed)
        self.ground.update(dt, speed)
        magnet = (self.plane.x, self.plane.y) if "magnet" in self.powers else None
        self.field.update(dt, speed, magnet, MAGNET_RADIUS)
        self.plane.update(dt, self.particles)
        self.particles.update(dt, speed * 0.25)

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
                self.score += 1
                self.audio.play("perfect", 0.7)
                self.particles.ring(pair.x + 54, pair.gap_center, (255, 230, 140), 12, 120)
                self._show_accolade()
                if self.reaction_rng.random() < 0.05:
                    self._show_emote(self.reaction_rng.choice(("emote_star", "emote_stars", "emote_faceHappy", "emote_laugh")))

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
        self.plane.update(dt, None)
        self.particles.update(dt, 0.0)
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
            "plane": self.plane.color,
            "biomes": len(self.biomes_seen),
            "shield_saves": self.shield_saves,
            "crashed": True,
        }
        self.medal = next((name for name, need in MEDAL_THRESHOLDS if self.score >= need), None)
        self.is_record = self.profile.register_run(run)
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
        self.particles.draw(world)
        self.plane.draw(world)
        self.ground.draw(world)

        offset = (0, 0)
        if self.shake > 0.01 and self.settings.screen_shake:
            power = self.shake * 9
            offset = (random.uniform(-power, power), random.uniform(-power, power))
        surface.blit(world, offset)

        if self.flash > 0.01:
            veil = pygame.Surface((VIRTUAL_W, VIRTUAL_H), pygame.SRCALPHA)
            veil.fill((255, 255, 255, int(120 * self.flash)))
            surface.blit(veil, (0, 0))

        self._draw_floaters(surface)
        self._draw_emotes(surface)
        if self.state == "ready":
            self._draw_ready(surface)
        self._draw_hud(surface)
        if self.state == "over":
            self._draw_over(surface)

    # -- HUD ---------------------------------------------------------------
    def _draw_number(self, surface: pygame.Surface, value: int, center: tuple[int, int], scale: float) -> None:
        """Lay out Kenney fish-pack HUD digits with the game's soft drop shadow."""
        text = str(value)
        digits = [assets.hud_digit(char, scale) for char in text]
        if not digits:
            return
        gap = assets.hud_digit_gap(digits[0])
        total = sum(d.get_width() for d in digits) + gap * (len(digits) - 1)
        x = center[0] - total // 2
        baseline = center[1] + max(d.get_height() for d in digits) // 2
        for digit in digits:
            y = baseline - digit.get_height()
            ghost = digit.copy()
            ghost.fill((0, 0, 0, 110), special_flags=pygame.BLEND_RGBA_MULT)
            surface.blit(ghost, (x + 3, y + 4))
            surface.blit(digit, (x, y))
            x += digit.get_width() + gap

    def _draw_hud(self, surface: pygame.Surface) -> None:
        if self.state in ("playing", "dying", "ready"):
            self._draw_number(surface, self.score, (VIRTUAL_W // 2, 54), HUD_NUMBER_SCALE)

        # stars + power-ups (top left)
        star = assets.scaled_by("starGold.png", 0.55)
        count = str(self.stars)
        chip = pygame.Rect(8, 8, 34 + self.fonts.measure(count, "body", True)[0] + 14, 32)
        draw_soft_rect(surface, chip, (*INK, 120), radius=9)
        surface.blit(star, (chip.x + 6, chip.centery - star.get_height() // 2))
        self.fonts.draw(surface, count, (chip.x + 36, chip.centery), "body", WHITE, bold=True,
                        valign="center")

        y = 48
        for kind, remaining in self.powers.items():
            self._draw_power_chip(surface, kind, (14, y), remaining / POWERUP_DURATION[kind])
            y += 30
        if self.plane.shield:
            self._draw_power_chip(surface, "shield", (14, y), 1.0)

        # biome + best (top right)
        theme = theme_at(self.theme_index)
        biome = t(f"biome.{theme.key}")
        best = max(self.profile.best_for(self.difficulty), self.score)
        best_text = f"{t('common.best')} {best}"
        width = max(self.fonts.measure(biome, "tiny")[0],
                    self.fonts.measure(best_text, "tiny")[0]) + 20
        chip = pygame.Rect(VIRTUAL_W - 8 - width, 8, width, 38)
        draw_soft_rect(surface, chip, (*INK, 120), radius=9)
        self.fonts.draw(surface, biome, (chip.right - 10, chip.y + 6), "tiny", theme.accent,
                        align="right")
        self.fonts.draw(surface, best_text, (chip.right - 10, chip.y + 21), "tiny", YELLOW,
                        align="right")

        if self.settings.show_fps:
            label = f"{self.app.fps_value:.0f} FPS"
            chip = pygame.Rect(8, VIRTUAL_H - 28, self.fonts.measure(label, "tiny")[0] + 16, 20)
            draw_soft_rect(surface, chip, (*INK, 120), radius=7)
            self.fonts.draw(surface, label, chip.center, "tiny", WHITE, align="center",
                            valign="center")

    def _draw_power_chip(self, surface: pygame.Surface, kind: str, pos: tuple[int, int], ratio: float) -> None:
        color = POWER_COLORS.get(kind, WHITE)
        rect = pygame.Rect(pos[0], pos[1], 96, 24)
        draw_soft_rect(surface, rect, (*INK, 180), radius=8, border=2, border_color=color)
        icons = POWER_ICONS.get(kind, (ICON_SPARKLE,))
        icon = assets.tile(icons[int(self.hint_phase * 3) % len(icons)]).copy()
        icon.fill((*color, 255), special_flags=pygame.BLEND_RGBA_MULT)
        surface.blit(icon, (rect.x + 4, rect.y + 4))
        bar = pygame.Rect(rect.x + 24, rect.centery - 4, 64, 8)
        draw_soft_rect(surface, bar, (60, 60, 75), radius=4)
        fill = pygame.Rect(bar.x, bar.y, int(bar.w * max(0.0, min(1.0, ratio))), bar.h)
        if fill.w > 1:
            draw_soft_rect(surface, fill, color, radius=4)

    def _draw_floaters(self, surface: pygame.Surface) -> None:
        for floater in self.floaters:
            alpha = max(0.0, min(1.0, floater.life / 1.1))
            text = self.fonts.render(
                floater.text, floater.role, floater.color, outline=INK, outline_width=2, bold=True
            )
            ghost = text.copy()
            ghost.fill((255, 255, 255, int(255 * alpha)), special_flags=pygame.BLEND_RGBA_MULT)
            surface.blit(ghost, ghost.get_rect(center=(int(floater.x), int(floater.y))))

    def _emote_center(self, emote: ActiveEmote) -> tuple[int, int]:
        """Emotes ride the plane: spawn offset plus the gentle float-up."""
        return (
            int(self.plane.x + emote.dx),
            int(self.plane.y + emote.dy - emote.rise),
        )

    def _draw_emotes(self, surface: pygame.Surface) -> None:
        for emote in self.emotes:
            key = (emote.style, emote.name)
            sprite = self._emote_cache.get(key)
            if sprite is None:
                source = assets.image(paths.EMOTES / f"Style {emote.style}" / f"{emote.name}.png")
                # Nearest-neighbour scaling keeps the pack's pixel art sharp.
                sprite = pygame.transform.scale(source, (EMOTE_SIZE, EMOTE_SIZE))
                self._emote_cache[key] = sprite
            age = emote.duration - emote.life
            fade_in = min(1.0, age / 0.3)
            fade_out = min(1.0, emote.life / 0.45)
            alpha = max(0, min(255, int(255 * min(fade_in, fade_out))))
            faded = sprite.copy()
            # Bake the fade into the per-pixel alpha: surface-level set_alpha
            # shows up as a dark box on some pygame builds.
            faded.fill((255, 255, 255, alpha), special_flags=pygame.BLEND_RGBA_MULT)
            surface.blit(faded, faded.get_rect(center=self._emote_center(emote)))

    def _draw_ready(self, surface: pygame.Surface) -> None:
        banner = assets.scaled_by("UI/textGetReady.png", 0.8)
        bob = math.sin(self.hint_phase * 3.0) * 4
        surface.blit(banner, banner.get_rect(center=(VIRTUAL_W // 2, 150 + bob)))

        hand = assets.image("UI/tap.png") if int(self.hint_phase * 3) % 2 else assets.image("UI/tapTick.png")
        surface.blit(hand, hand.get_rect(center=(int(self.plane.x + 70), int(self.plane.y + 60))))
        self.fonts.draw(
            surface, t("play.tap"), (VIRTUAL_W // 2, VIRTUAL_H - 110), "body", WHITE,
            align="center", outline=INK, outline_width=2,
        )

    # -- game over ---------------------------------------------------------
    def _draw_over(self, surface: pygame.Surface) -> None:
        ease = 1.0 - (1.0 - self.over_anim) ** 3
        draw_dim(surface, int(150 * ease))

        title = assets.scaled_by("UI/textGameOver.png", 0.72)
        surface.blit(title, title.get_rect(center=(VIRTUAL_W // 2, int(60 + 40 * (1 - ease)))))

        panel = pygame.Rect(0, 0, 438, 214)
        panel.center = (VIRTUAL_W // 2, int(236 + 60 * (1 - ease)))
        draw_panel(surface, panel)

        # medal on the left
        medal_center = (panel.x + 78, panel.y + 88)
        if self.medal:
            medal = assets.scaled_by(f"UI/medal{self.medal.capitalize()}.png", 0.74)
            surface.blit(medal, medal.get_rect(center=medal_center))
            caption = t("play.medal")
        else:
            circle = pygame.Rect(0, 0, 84, 84)
            circle.center = medal_center
            draw_soft_rect(surface, circle, (0, 0, 0, 40), radius=42)
            caption = t("play.no_medal")
        self.fonts.draw(surface, caption, (medal_center[0], panel.y + 140), "tiny", INK_SOFT,
                        align="center", scale=self.fonts.fit_scale(caption, "tiny", 132))

        # a thin rule splits the medal from the numbers
        rule = pygame.Rect(panel.x + 150, panel.y + 26, 2, panel.h - 74)
        draw_soft_rect(surface, rule, (0, 0, 0, 40), radius=1)

        # numbers on the right
        left = panel.x + 172
        right_edge = panel.right - 24
        self.fonts.draw(surface, t("common.score"), (left, panel.y + 30), "tiny", INK_SOFT)
        score_w = assets.hud_number_width(self.score, OVER_NUMBER_SCALE)
        self._draw_number(surface, self.score, (right_edge - score_w // 2, panel.y + 56),
                          OVER_NUMBER_SCALE)
        self.fonts.draw(surface, t("common.best"), (left, panel.y + 92), "tiny", INK_SOFT)
        best = self.profile.best_for(self.difficulty)
        best_w = assets.hud_number_width(best, OVER_NUMBER_SCALE)
        self._draw_number(surface, best, (right_edge - best_w // 2, panel.y + 96),
                          OVER_NUMBER_SCALE)

        star = assets.scaled_by("starGold.png", 0.5)
        surface.blit(star, (left, panel.y + 126))
        self.fonts.draw(surface, f"+{self.stars}", (left + 30, panel.y + 128), "body", INK,
                        bold=True)

        # footer: the small print for this run
        strip = pygame.Rect(panel.x + 18, panel.bottom - 56, panel.w - 36, 38)
        draw_soft_rect(surface, strip, (0, 0, 0, 28), radius=9)
        minutes, seconds = divmod(int(self.run_time), 60)
        cells = (
            (t("play.f_distance"), f"{int(self.distance)} M"),
            (t("play.f_perfect"), str(self.perfects)),
            (t("play.f_time"), f"{minutes}:{seconds:02d}"),
            (t("play.f_biomes"), f"{len(self.biomes_seen)}/5"),
        )
        cell_w = strip.w // len(cells)
        for index, (label, value) in enumerate(cells):
            cx = strip.x + cell_w // 2 + index * cell_w
            if index:
                pygame.draw.rect(surface, (0, 0, 0, 40),
                                 pygame.Rect(strip.x + index * cell_w, strip.y + 7, 1, strip.h - 14))
            self.fonts.draw(surface, label, (cx, strip.y + 5), "tiny", INK_SOFT, align="center",
                            scale=self.fonts.fit_scale(label, "tiny", cell_w - 10))
            self.fonts.draw(surface, value, (cx, strip.y + 19), "tiny", INK, align="center",
                            bold=True, scale=self.fonts.fit_scale(value, "tiny", cell_w - 10, True))

        if self.is_record and self.score > 0:
            pulse = 0.5 + 0.5 * math.sin(self.hint_phase * 6)
            ribbon = pygame.Rect(0, 0, 236, 34)
            ribbon.center = (panel.centerx, panel.bottom - 2)
            draw_soft_rect(surface, ribbon, (*INK, 235), radius=10, border=3, border_color=PAPER)
            label = t("play.new_best")
            self.fonts.draw(
                surface, label, (ribbon.centerx, ribbon.centery), "body",
                (255, int(190 + 50 * pulse), 70), align="center", valign="center", bold=True,
                scale=self.fonts.fit_scale(label, "body", ribbon.w - 26, bold=True),
            )

        self.widgets.draw(surface, self.app)
