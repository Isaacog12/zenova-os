#!/usr/bin/python3
"""Apply the current user's saved Zenova wallpaper without elevated privileges."""
from __future__ import annotations
import os
import shutil
import subprocess
from pathlib import Path

from settings import load_settings


def main() -> int:
    if not shutil.which("swaybg"):
        return 0
    path = Path(load_settings().get("appearance", {}).get("wallpaper", "/usr/share/backgrounds/zenova/01-aurora-flow.svg")).expanduser()
    if not path.is_file():
        path = Path("/usr/share/backgrounds/zenova/01-aurora-flow.svg")
    if not path.is_file():
        return 0
    try:
        subprocess.run(["pkill", "-x", "swaybg"], capture_output=True, check=False)
        subprocess.Popen(
            ["swaybg", "-i", str(path), "-m", "fill"],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, start_new_session=True,
        )
    except OSError:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
