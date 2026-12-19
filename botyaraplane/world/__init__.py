"""Everything that lives inside the flight: scenery, plane, rocks, pickups, particles."""

from .background import Background
from .ground import Ground
from .foliage import Foliage
from .obstacles import ObstacleField, RockPair
from .particles import ParticleSystem
from .pickups import PowerUp, Star
from .plane import Plane
from .themes import THEMES, Theme, theme_at

__all__ = [
    "Background",
    "Ground",
    "Foliage",
    "ObstacleField",
    "ParticleSystem",
    "Plane",
    "PowerUp",
    "RockPair",
    "Star",
    "THEMES",
    "Theme",
    "theme_at",
]
