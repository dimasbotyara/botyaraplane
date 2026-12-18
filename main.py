#!/usr/bin/env python3
"""BOTYARA PLANE — entry point.

    python main.py

Controls: SPACE / W / UP / left click to flap, ESC or P to pause,
F11 fullscreen, M mute.
"""

from __future__ import annotations

import sys

from botyaraplane.app import main

if __name__ == "__main__":
    sys.exit(main())
