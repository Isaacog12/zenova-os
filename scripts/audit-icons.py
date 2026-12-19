#!/usr/bin/env python3
"""Audit every .desktop entry against WhiteSur and its Adwaita fallback."""
import configparser, os
from pathlib import Path

ICON_ROOT = Path(os.environ.get("ZENOVA_ICON_ROOT", "/usr/share/icons"))
APP_ROOT = Path(os.environ.get("ZENOVA_APP_ROOT", "/usr/share/applications"))
EXTRA_APP_ROOTS = [Path(p) for p in os.environ.get("ZENOVA_EXTRA_APP_ROOTS", "").split(os.pathsep) if p]
APP_ROOTS = [APP_ROOT] + EXTRA_APP_ROOTS
PRIMARY = [ICON_ROOT / "WhiteSur-dark", ICON_ROOT / "WhiteSur"]
SECONDARY = [ICON_ROOT / "Adwaita", ICON_ROOT / "hicolor"]
EXTS = (".svg", ".png", ".xpm")
MANDATORY_NAMES = ("files", "browser", "firefox", "terminal", "settings", "software", "launchpad", "install zenova", "control centre", "control center")
GENERIC_GLYPH_NAMES = {"application-x-executable", "application-default-icon", "image-missing", "unknown", "text-x-generic", "text-plain"}
REQUIRED = ("zenova-files","zenova-browser","zenova-terminal","zenova-settings",
            "zenova-software","zenova-launchpad","zenova-control-center","zenova-installer",
            "zenova-trash-empty","zenova-trash-full")
REQUIRED_PLACES = ("user-trash.svg", "user-trash-full.svg", "folder.svg")
REQUIRED_STATUS = ("network-wireless-signal-excellent-symbolic", "battery-level-100-symbolic",
                   "audio-volume-high-symbolic", "audio-volume-muted-symbolic",
                   "settings-symbolic", "bluetooth-active-symbolic",
                   "airplane-mode-symbolic", "night-light-symbolic")

def has_icon(roots, name):
    if not name: return False
    if Path(name).is_absolute():
        absolute = Path(name)
        if not absolute.is_file():
            return False
        if any(root in absolute.parents for root in roots):
            return True
        # Some upstream launchers use an absolute pixmap path. Accept it only
        # when the same named artwork is also installed in an allowed theme.
        return any(
            root.is_dir() and next(root.rglob(absolute.name), None) is not None
            for root in roots
        )
    for root in roots:
        if not root.is_dir(): continue
        for ext in EXTS:
            if (root / "apps" / "scalable" / (name + ext)).is_file(): return True
            if next(root.rglob(name + ext), None) is not None: return True
    return False

def parse(path):
    cfg = configparser.ConfigParser(interpolation=None, strict=False)
    cfg.optionxform = str
    try:
        cfg.read(path, encoding="utf-8")
        sec = cfg["Desktop Entry"]
        return (
            sec.get("Icon", "").strip(),
            sec.get("Name", path.stem),
            sec.getboolean("NoDisplay", fallback=False),
            sec.getboolean("Hidden", fallback=False),
        )
    except (KeyError, configparser.Error, OSError, ValueError):
        return "", path.stem, False, False

def main():
    failures, fallback, themed, hidden = [], [], [], []
    checked = 0
    for icon in REQUIRED:
        if not has_icon(PRIMARY, icon): failures.append("Missing required Zenova artwork: " + icon)
    for icon in REQUIRED_PLACES:
        if not any((root / "places" / "scalable" / icon).is_file() for root in PRIMARY):
            failures.append("Missing themed file-manager place icon: " + icon)
    if not (ICON_ROOT / "WhiteSur-cursors" / "cursors").is_dir():
        failures.append("WhiteSur cursor theme is missing or incomplete")
    for icon in REQUIRED_STATUS:
        if not any((root / "status" / "symbolic" / (icon + ".svg")).is_file() for root in PRIMARY):
            failures.append("Missing themed system indicator/control-centre icon: " + icon)
    for root in PRIMARY:
        index = root / "index.theme"
        if index.exists() and "Inherits=Adwaita,hicolor" not in index.read_text(errors="replace"):
            failures.append(root.name + " must inherit only Adwaita,hicolor")
    desktop_files = sorted({desktop for root in APP_ROOTS if root.is_dir() for desktop in root.rglob("*.desktop")})
    for desktop in desktop_files:
        checked += 1
        icon, name, no_display, is_hidden = parse(desktop)
        if no_display or is_hidden:
            hidden.append((desktop.as_posix(), name))
            continue
        if not icon:
            failures.append(desktop.name + ": missing Icon= entry")
        elif icon.lower().endswith((".ttf", ".otf", ".woff", ".woff2")):
            failures.append(f"{desktop.name}: font/glyph icon fallback is forbidden ({icon})")
        elif icon.lower() in GENERIC_GLYPH_NAMES:
            failures.append(desktop.name + ": generic fallback glyph is forbidden (" + icon + ")")
        elif has_icon(PRIMARY, icon):
            themed.append((desktop.as_posix(), name, icon))
        elif has_icon(SECONDARY, icon):
            if any(label in name.lower() for label in MANDATORY_NAMES):
                failures.append(desktop.name + ": core Zenova app is using secondary fallback instead of WhiteSur/custom artwork")
            else:
                fallback.append((desktop.as_posix(), name, icon))
        else:
            failures.append(f"{desktop.name}: '{icon}' missing from WhiteSur and Adwaita")
    report = ["Zenova icon audit", f"Desktop entries checked: {checked}",
              f"WhiteSur: {len(themed)}", f"Adwaita fallbacks: {len(fallback)}",
              f"Hidden/internal entries skipped: {len(hidden)}", "",
              "[WHITE SUR]"] + ["\t".join(x) for x in themed] + ["", "[ADWAITA FALLBACK - THIRD-PARTY REVIEW]"] + ["\t".join(x) for x in fallback] + ["", "[HIDDEN OR INTERNAL ENTRIES - ICON NOT REQUIRED]"] + ["\t".join(x) for x in hidden] + ["", "[FAILURES]"] + failures
    out = Path(os.environ.get("ZENOVA_ICON_REPORT", "artifacts/icon-audit.txt"))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(report) + "\n", encoding="utf-8")
    print("\n".join(report))
    return 1 if failures else 0

if __name__ == "__main__":
    raise SystemExit(main())
