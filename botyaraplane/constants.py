"""Tunable constants: resolution, palette, physics, difficulty, cursor-tile ids."""

from __future__ import annotations

# --------------------------------------------------------------------------------------
# Display
# --------------------------------------------------------------------------------------
GAME_TITLE = "botyaraplane"
VIRTUAL_W = 800
VIRTUAL_H = 480
FPS = 60

# --------------------------------------------------------------------------------------
# Palette (matches the Kenney art: warm yellows, soft sky blues, dark navy ink)
# --------------------------------------------------------------------------------------
INK = (41, 38, 52)
INK_SOFT = (74, 69, 92)
PAPER = (232, 216, 180)
PAPER_DARK = (205, 186, 148)
SKY = (102, 182, 219)
SKY_DEEP = (63, 145, 192)
YELLOW = (247, 200, 59)
YELLOW_DARK = (214, 160, 32)
RED = (217, 87, 78)
GREEN = (120, 190, 90)
WHITE = (255, 255, 255)
SHADOW = (0, 0, 0, 110)
GOLD = (255, 214, 92)
SILVER = (214, 222, 230)
BRONZE = (205, 137, 76)

# --------------------------------------------------------------------------------------
# Plane physics (pixels / seconds)
# --------------------------------------------------------------------------------------
GRAVITY = 1500.0
FLAP_IMPULSE = -430.0
MAX_FALL_SPEED = 760.0
PLANE_X = 190.0
PLANE_START_Y = VIRTUAL_H * 0.42
TILT_UP = -26.0
TILT_DOWN = 72.0
PROP_FPS = 18.0
PLANE_SCALE = 0.78          # the Kenney plane is drawn a little smaller than 1:1

# --------------------------------------------------------------------------------------
# World
# --------------------------------------------------------------------------------------
GROUND_H = 71
THEME_EVERY = 8          # obstacles passed before the biome changes
SPEED_RAMP = 3.4         # base px/s per point; difficulty score_mult scales the ramp
PERFECT_WINDOW = 22      # px from the gap centre that counts as a "perfect" pass

STAR_VALUES = {"bronze": 1, "silver": 3, "gold": 5}
MEDAL_THRESHOLDS = (("gold", 50), ("silver", 25), ("bronze", 10))

POWERUP_DURATION = {"shield": 0.0, "slowmo": 6.0, "magnet": 9.0}
POWERUP_CHANCE = 0.14    # per spawned obstacle
SLOWMO_FACTOR = 0.55
MAGNET_RADIUS = 190.0

DIFFICULTIES = {
    "easy": {
        "gap": 218.0,
        "speed": 195.0,
        "max_speed": 310.0,
        "spacing": 340.0,
        "star_chance": 0.80,
        "score_mult": 1.0,
    },
    "normal": {
        "gap": 182.0,
        "speed": 220.0,
        "max_speed": 375.0,
        "spacing": 312.0,
        "star_chance": 0.65,
        "score_mult": 1.5,
    },
    "hard": {
        "gap": 164.0,
        "speed": 250.0,
        "max_speed": 430.0,
        "spacing": 286.0,
        "star_chance": 0.5,
        "score_mult": 2.0,
    },
}
DIFFICULTY_ORDER = ("easy", "normal", "hard")
GAME_MODES = ("classic", "daily", "purist")

# --------------------------------------------------------------------------------------
# Planes (sprite prefix -> unlock price in stars)
# --------------------------------------------------------------------------------------
PLANE_COLORS = ("Blue", "Green", "Red", "Yellow")
PLANE_PRICES = {"Blue": 0, "Green": 40, "Red": 120, "Yellow": 260}
#: Distinct engine-trail tint per plane (a cosmetic hangar perk).
PLANE_TRAILS = {
    "Blue": (165, 215, 255),
    "Green": (155, 235, 150),
    "Red": (255, 150, 135),
    "Yellow": (255, 225, 120),
}

# --------------------------------------------------------------------------------------
# Cursor-pack tiles used as cursors and UI icons (see assets/kenney_cursor-pixel-pack)
# --------------------------------------------------------------------------------------
CUR_POINTER = 26
CUR_HAND = 134
CUR_GRAB = 139
CUR_BLOCKED = 15

# Glyph indices were picked by eye from the pack contact sheet (tools/tiles.py).
ICON_GEAR = 54            # cog
ICON_AUDIO = 211          # headphones
ICON_POWER = 192          # power button
ICON_RESTART = 209        # circular arrow
ICON_LOCK = 19            # closed padlock
ICON_UNLOCK = 39          # open padlock
ICON_LEFT = 73            # solid arrows
ICON_RIGHT = 72
ICON_UP = 70
ICON_DOWN = 71
ICON_CHEVRON_LEFT = 93    # thin chevrons, used by the option rows
ICON_CHEVRON_RIGHT = 92
ICON_QUESTION = 180
ICON_EXCLAIM = 182
ICON_CLOCK = 190
ICON_SPARKLE = 128        # star with sparkles
ICON_SHIELD = 30          # bubble
ICON_SHIELD_FULL = 31     # heart
ICON_MAGNET = 34          # horseshoe magnet
ICON_HOURGLASS = (10, 11, 12)
ICON_GEM = 149            # diamond
ICON_TROPHY = ICON_GEM    # the cursor pack has no trophy; the gem stands in
ICON_TRASH = 37           # box with a cross
ICON_EYE = 52
ICON_FLAG = ICON_GEM
ICON_CHECK = ICON_SHIELD_FULL
ICON_PLANE_TAG = 165
ICON_HOME = ICON_LEFT
ICON_PLAY = ICON_RIGHT
