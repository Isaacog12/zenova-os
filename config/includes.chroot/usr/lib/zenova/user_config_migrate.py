#!/usr/bin/python3
"""Apply additive, backed-up Zenova desktop config migrations for existing users."""
from __future__ import annotations

import json
import os
import shutil
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

VERSION = 1
HOME = Path.home()
MARKER = HOME / ".config" / "zenova" / "migrations.json"


def _backup(path: Path) -> None:
    backup = path.with_name(path.name + f".zenova-backup-v{VERSION}")
    if not backup.exists():
        shutil.copy2(path, backup)


def _atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = path.stat().st_mode & 0o777 if path.exists() else 0o600
    handle = tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent,
        prefix=f".{path.name}.", suffix=".tmp", delete=False
    )
    temporary = Path(handle.name)
    try:
        with handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        temporary.chmod(mode)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def migrate_waybar(path: Path) -> bool:
    if not path.is_file():
        return False
    config = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(config, dict):
        return False
    modules = config.setdefault("modules-right", [])
    if not isinstance(modules, list):
        return False
    changed = False
    if "custom/power" not in modules:
        modules.append("custom/power")
        changed = True
    power = {
        "format": "⏻",
        "tooltip": "Power options · shutdown · restart · sleep · lock",
        "on-click": "wlogout --layout /usr/lib/zenova/wlogout-layout --css /usr/lib/zenova/wlogout-style.css",
    }
    if "custom/power" not in config:
        config["custom/power"] = power
        changed = True
    if changed:
        _backup(path)
        _atomic_write(path, json.dumps(config, indent=2, ensure_ascii=False) + "\n")
    return changed


def migrate_waybar_style(path: Path) -> bool:
    if not path.is_file():
        return False
    current = path.read_text(encoding="utf-8")
    if "#custom-power" in current:
        return False
    addition = """
/* Zenova v1 additive power-menu migration */
#custom-power {
  color: #ffb4bd;
  font-size: 17px;
  font-weight: 700;
  padding: 0 14px 0 8px;
}
"""
    _backup(path)
    _atomic_write(path, current.rstrip() + "\n" + addition)
    return True


def migrate_labwc_menu(path: Path) -> bool:
    if not path.is_file():
        return False
    tree = ET.parse(path)
    root = tree.getroot()
    menu = root.find(".//menu[@id='root-menu']")
    if menu is None:
        return False
    changed = False
    entries = {
        "Lock screen": "python3 /usr/lib/zenova/lock_screen.py",
        "Power options": "wlogout --layout /usr/lib/zenova/wlogout-layout --css /usr/lib/zenova/wlogout-style.css",
    }
    for label, command in entries.items():
        if any(item.get("label") == label for item in menu.findall("item")):
            continue
        item = ET.SubElement(menu, "item", {"label": label})
        ET.SubElement(item, "action", {"name": "Execute", "command": command})
        changed = True
    if changed:
        _backup(path)
        ET.indent(tree, space="  ")
        _atomic_write(path, ET.tostring(root, encoding="unicode") + "\n")
    return changed


def migrate_labwc_keys(path: Path) -> bool:
    if not path.is_file():
        return False
    tree = ET.parse(path)
    root = tree.getroot()
    keyboard = root.find("keyboard")
    if keyboard is None:
        return False
    changed = False
    power_command = "wlogout --layout /usr/lib/zenova/wlogout-layout --css /usr/lib/zenova/wlogout-style.css"
    escape = keyboard.find("./keybind[@key='W-Escape']")
    if escape is not None:
        action = escape.find("./action[@name='Execute']")
        if action is not None and action.get("command") == "wlogout":
            action.set("command", power_command)
            changed = True
    if keyboard.find("./keybind[@key='XF86PowerOff']") is None:
        keybind = ET.SubElement(keyboard, "keybind", {"key": "XF86PowerOff"})
        ET.SubElement(keybind, "action", {"name": "Execute", "command": power_command})
        changed = True
    if changed:
        _backup(path)
        ET.indent(tree, space="  ")
        _atomic_write(path, ET.tostring(root, encoding="unicode") + "\n")
    return changed

def run_migrations(home: Path | None = None) -> list[str]:
    global HOME, MARKER
    if home is not None:
        HOME = home
        MARKER = HOME / ".config" / "zenova" / "migrations.json"
    try:
        state = json.loads(MARKER.read_text(encoding="utf-8")) if MARKER.exists() else {}
    except (OSError, json.JSONDecodeError):
        state = {}
    if not isinstance(state, dict):
        state = {}
    if state.get("version", 0) >= VERSION:
        return []

    tasks = [
        (HOME / ".config/waybar/config", migrate_waybar),
        (HOME / ".config/waybar/style.css", migrate_waybar_style),
        (HOME / ".config/labwc/menu.xml", migrate_labwc_menu),
        (HOME / ".config/labwc/rc.xml", migrate_labwc_keys),
    ]
    changed = []
    for path, migration in tasks:
        try:
            if migration(path):
                changed.append(str(path.relative_to(HOME)))
        except (OSError, ValueError, ET.ParseError) as error:
            raise RuntimeError(f"Could not safely migrate {path}: {error}") from error

    MARKER.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    _atomic_write(MARKER, json.dumps({"version": VERSION, "changed": changed}, indent=2) + "\n")
    return changed


if __name__ == "__main__":
    try:
        changed = run_migrations()
        if changed:
            print("Zenova desktop configuration updated: " + ", ".join(changed))
    except RuntimeError as error:
        raise SystemExit(str(error))
