"""Biomes — each one swaps the ground strip, the rock sprites and the sky tint."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Theme:
    key: str
    ground: str
    rock: str
    rock_down: str
    tint: tuple[int, int, int]          # multiplied over the sky bitmap
    accent: tuple[int, int, int]        # used by HUD flourishes
    star: str = "starGold.png"


THEMES: tuple[Theme, ...] = (
    Theme("grass", "groundGrass.png", "rockGrass.png", "rockGrassDown.png",
          (255, 255, 255), (120, 190, 90)),
    Theme("dirt", "groundDirt.png", "rock.png", "rockDown.png",
          (255, 226, 186), (198, 148, 96), star="starBronze.png"),
    Theme("snow", "groundSnow.png", "rockSnow.png", "rockSnowDown.png",
          (226, 240, 255), (214, 226, 240), star="starSilver.png"),
    Theme("ice", "groundIce.png", "rockIce.png", "rockIceDown.png",
          (198, 232, 255), (150, 210, 240), star="starSilver.png"),
    Theme("rock", "groundRock.png", "rock.png", "rockDown.png",
          (214, 214, 226), (150, 150, 165)),
)

THEME_BY_KEY = {theme.key: theme for theme in THEMES}


def theme_at(index: int) -> Theme:
    """Biomes cycle forever."""
    return THEMES[index % len(THEMES)]
