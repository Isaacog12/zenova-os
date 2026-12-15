#!/usr/bin/python3
"""Lock the Zenova Wayland session with the user's chosen lock-screen artwork."""
from __future__ import annotations

import os
import shutil
from pathlib import Path

from settings import load_settings


def main() -> int:
    swaylock = shutil.which("swaylock")
    if not swaylock:
        return 1
    appearance = load_settings().get("appearance", {})
    image = Path(appearance.get(
        "lock_wallpaper",
        "/usr/share/backgrounds/zenova/lock/01-starry-dunes.svg",
    )).expanduser()
    if not image.is_file():
        image = Path("/usr/share/backgrounds/zenova/lock/01-starry-dunes.svg")
    if not image.is_file():
        return 1
    os.execv(swaylock, [
        swaylock,
        "--image", str(image),
        "--scaling", "fill",
        "--clock",
        "--indicator",
        "--font", "Sans",
        "--timestr", "%H:%M",
        "--datestr", "%A, %d %B",
    ])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
