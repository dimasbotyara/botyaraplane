"""Hangar — pick a plane, buy the locked ones with collected stars."""

from __future__ import annotations

import math

import pygame

from ..achievements import AWARDS_BY_KEY, evaluate
from ..assets import assets
from ..constants import (
    ICON_CHECK,
    ICON_LOCK,
    INK,
    INK_SOFT,
    PAPER,
    PAPER_DARK,
    PLANE_COLORS,
    PLANE_PRICES,
    VIRTUAL_H,
    VIRTUAL_W,
    WHITE,
    YELLOW,
)
from ..i18n import achievement_text, t
from ..ui import Button, draw_soft_rect
from ..ui.widgets import Widget
from ..world import ParticleSystem
from .common import OverlayScene


class PlaneCard(Widget):
    """Small selectable thumbnail for one plane."""

    def __init__(self, rect: pygame.Rect, color: str, scene: "HangarScene") -> None:
        super().__init__(rect)
        self.color = color
        self.scene = scene

    def on_activate(self, app) -> None:
        self.scene.select(self.color)
        app.audio.play("ui_click", 0.7)

    def draw(self, surface: pygame.Surface, app, focused: bool) -> None:
        selected = self.scene.selected == self.color
        unlocked = app.profile.is_unlocked(self.color)
        bg = (*YELLOW, 255) if selected else (*PAPER_DARK, 160 + int(60 * self.anim))
        draw_soft_rect(surface, self.rect, bg, radius=10, border=3 if selected else 2,
                       border_color=INK if selected else (120, 112, 100))

        sprite = assets.scaled_by(f"Planes/plane{self.color}1.png", 0.62)
        if not unlocked:
            sprite = sprite.copy()
            sprite.fill((90, 90, 100, 255), special_flags=pygame.BLEND_RGBA_MULT)
        surface.blit(sprite, sprite.get_rect(center=(self.rect.centerx, self.rect.centery - 4)))

        if not unlocked:
            surface.blit(assets.tile_inverted(ICON_LOCK), (self.rect.right - 20, self.rect.y + 4))
            star = assets.scaled_by("starGold.png", 0.34)
            price = str(PLANE_PRICES[self.color])
            width = star.get_width() + 4 + app.fonts.measure(price, "tiny", True)[0]
            x = self.rect.centerx - width // 2
            surface.blit(star, (x, self.rect.bottom - 20))
            app.fonts.draw(surface, price, (x + star.get_width() + 4, self.rect.bottom - 18),
                           "tiny", INK, bold=True)
        elif app.settings.plane == self.color:
            badge = pygame.Rect(0, 0, 24, 24)
            badge.topright = (self.rect.right - 5, self.rect.y + 5)
            draw_soft_rect(surface, badge, (*INK, 235), radius=12)
            glyph = assets.tile(ICON_CHECK)
            surface.blit(glyph, glyph.get_rect(center=badge.center))


class HangarScene(OverlayScene):
    title_key = "hangar.title"
    panel = pygame.Rect(46, 44, VIRTUAL_W - 92, VIRTUAL_H - 92)

    def __init__(self, app) -> None:
        self.selected = app.settings.plane
        self.particles = ParticleSystem(0.8)
        self.frame_time = 0.0
        self.bought_flash = 0.0
        super().__init__(app)

    # ------------------------------------------------------------------ build
    def build(self) -> None:
        card_w, card_h = 120, 86
        total = card_w * len(PLANE_COLORS) + 12 * (len(PLANE_COLORS) - 1)
        x = self.panel.centerx - total // 2
        for color in PLANE_COLORS:
            self.widgets.add(PlaneCard(pygame.Rect(x, self.panel.bottom - 148, card_w, card_h), color, self))
            x += card_w + 12

        self.action = Button(
            pygame.Rect(self.panel.right - 250, self.panel.bottom - 56, 228, 44),
            self._action_label,
            lambda a: self._activate(),
        )
        self.widgets.add(self.action)

    def select(self, color: str) -> None:
        self.selected = color

    def _action_label(self) -> str:
        if self.profile.is_unlocked(self.selected):
            if self.settings.plane == self.selected:
                return t("hangar.equipped")
            return t("hangar.equip")
        price = PLANE_PRICES[self.selected]
        if self.profile.stars >= price:
            return f"{t('hangar.buy')}  {price}"
        return t("hangar.need_stars", n=price - self.profile.stars)

    def _activate(self) -> None:
        color = self.selected
        if self.profile.is_unlocked(color):
            if self.settings.plane != color:
                self.settings.plane = color
                self.settings.touch()
                self.settings.save()
                self.audio.play("ui_toggle", 0.9)
                self.particles.ring(self.panel.x + 190, self.panel.y + 170, (255, 230, 150), 18, 180)
            return
        if self.profile.buy(color):
            self.settings.plane = color
            self.settings.touch()
            self.settings.save()
            self.audio.play("unlock", 1.0)
            self.bought_flash = 1.6
            self.particles.ring(self.panel.x + 190, self.panel.y + 170, (255, 230, 150), 24, 240)
            self.app.toast(t("hangar.bought"), t(f"hangar.plane.{color.lower()}"), icon=ICON_CHECK)
            if "all_planes" in evaluate({}, self.profile):
                self.profile.grant(["all_planes"])
                self.profile.save()
                award = AWARDS_BY_KEY["all_planes"]
                self.app.toast(achievement_text(award.key, "name"), achievement_text(award.key, "desc"),
                               icon=award.icon)
                self.audio.play("award", 0.7)
        else:
            self.audio.play("deny", 0.8)

    # ------------------------------------------------------------------ frame
    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_LEFT, pygame.K_RIGHT,
                                                          pygame.K_a, pygame.K_d):
            step = -1 if event.key in (pygame.K_LEFT, pygame.K_a) else 1
            index = (PLANE_COLORS.index(self.selected) + step) % len(PLANE_COLORS)
            self.select(PLANE_COLORS[index])
            self.audio.play("ui_move", 0.5)
            return True
        return super().handle_event(event)

    def update(self, dt: float) -> None:
        super().update(dt)
        self.frame_time += dt
        self.bought_flash = max(0.0, self.bought_flash - dt)
        if int(self.frame_time * 18) % 3 == 0:
            self.particles.puff(self.panel.x + 120, self.panel.y + 190, 1, speed=30)
        self.particles.update(dt, 40.0)

    # ------------------------------------------------------------------ draw
    def draw_content(self, surface: pygame.Surface) -> None:
        panel = self.panel
        stage = pygame.Rect(panel.x + 26, panel.y + 66, 300, 180)
        draw_soft_rect(surface, stage, (*PAPER_DARK, 120), radius=12, border=2, border_color=(150, 140, 124))
        self.particles.draw(surface)

        frame = int(self.frame_time * 18) % 3
        plane = assets.scaled_by(f"Planes/plane{self.selected}{frame + 1}.png", 1.45)
        bob = math.sin(self.frame_time * 2.4) * 7
        tilt = math.sin(self.frame_time * 2.4 + 0.8) * 5
        rotated = pygame.transform.rotate(plane, tilt)
        surface.blit(rotated, rotated.get_rect(center=(stage.centerx, int(stage.centery + bob))))

        unlocked = self.profile.is_unlocked(self.selected)
        if not unlocked:
            lock = assets.tile(ICON_LOCK, 3)
            surface.blit(lock, lock.get_rect(center=(stage.centerx, stage.centery + 56)))

        # info column
        info_x = panel.x + 352
        key = self.selected.lower()
        self.fonts.draw(surface, t(f"hangar.plane.{key}"), (info_x, panel.y + 74), "heading", INK,
                        bold=True, scale=self.fonts.fit_scale(t(f"hangar.plane.{key}"), "heading",
                                                              panel.right - info_x - 26, bold=True))
        y = panel.y + 118
        for line in self.fonts.wrap(t(f"hangar.desc.{key}"), "tiny", panel.right - info_x - 30):
            self.fonts.draw(surface, line, (info_x, y), "tiny", INK_SOFT)
            y += 16

        status_rect = pygame.Rect(info_x, panel.y + 170, panel.right - info_x - 26, 40)
        if unlocked:
            flying = self.settings.plane == self.selected
            label = t("hangar.owned")
            chip = pygame.Rect(info_x, panel.y + 174, 0, 32)
            chip.w = self.fonts.measure(label, "tiny", True)[0] + 54
            draw_soft_rect(surface, chip, (*INK, 215), radius=16, border=2,
                           border_color=YELLOW if flying else (120, 112, 100))
            glyph = assets.tile(ICON_CHECK)
            surface.blit(glyph, glyph.get_rect(center=(chip.x + 20, chip.centery)))
            self.fonts.draw(surface, label, (chip.x + 36, chip.centery), "tiny",
                            YELLOW if flying else PAPER, valign="center", bold=True)
        else:
            draw_soft_rect(surface, status_rect, (*INK, 200), radius=10)
            star = assets.scaled_by("starGold.png", 0.5)
            text = f"{PLANE_PRICES[self.selected]}"
            self.fonts.draw(surface, t("common.locked"), (status_rect.x + 14, status_rect.centery),
                            "body", PAPER, valign="center", bold=True)
            surface.blit(star, (status_rect.right - 70, status_rect.centery - 10))
            self.fonts.draw(surface, text, (status_rect.right - 14, status_rect.centery), "body",
                            YELLOW, align="right", valign="center", bold=True)

        # star balance
        balance = pygame.Rect(panel.right - 190, panel.y + 18, 164, 36)
        draw_soft_rect(surface, balance, (*INK, 200), radius=10, border=2, border_color=PAPER)
        star = assets.scaled_by("starGold.png", 0.5)
        surface.blit(star, (balance.x + 10, balance.centery - 10))
        self.fonts.draw(surface, str(self.profile.stars), (balance.right - 14, balance.centery),
                        "body", YELLOW, align="right", valign="center", bold=True)
        self.fonts.draw(surface, t("common.stars"), (balance.x + 40, balance.centery), "tiny",
                        PAPER, valign="center")

        if self.bought_flash > 0:
            alpha = min(1.0, self.bought_flash)
            self.fonts.draw(surface, t("hangar.bought"), (stage.centerx, stage.y + 16), "heading",
                            (255, int(200 + 40 * alpha), 90), align="center", bold=True,
                            outline=INK, outline_width=2)
