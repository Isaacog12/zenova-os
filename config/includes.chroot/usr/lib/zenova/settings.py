#!/usr/bin/python3
"""Versioned, per-user Zenova preferences with safe atomic persistence."""
from __future__ import annotations

import copy
import json
import os
import tempfile
import subprocess
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 4
SYSTEM_DEFAULTS = Path("/etc/zenova/defaults.json")
USER_SETTINGS = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "zenova" / "settings.json"

DEFAULTS: dict[str, Any] = {
    "schema_version": SCHEMA_VERSION,
    "dock": {"position": "bottom", "icon_size": 42, "magnification": True, "auto_hide": False, "edge_reveal": True},
    "appearance": {"theme": "dark", "accent": "violet", "reduced_motion": False, "high_contrast": False, "text_scale": 100, "wallpaper": "/usr/share/backgrounds/zenova/01-aurora-flow.svg", "lock_wallpaper": "/usr/share/backgrounds/zenova/lock/01-starry-dunes.svg"},
    "launcher": {"favorites": [], "recent": []},
}

ALLOWED_THEMES = {"dark", "light", "system"}
ALLOWED_ACCENTS = {"violet", "blue", "teal", "rose", "amber"}
ALLOWED_CATEGORIES = {"Internet", "Office", "Graphics", "AudioVideo", "Game", "Utility", "System", "Development"}
ACCENT_COLORS = {"violet": "#8b7cff", "blue": "#4d9dff", "teal": "#35c7b0", "rose": "#f078a8", "amber": "#e9ad4f"}


def resolve_theme(theme: str) -> str:
    if theme != "system":
        return theme
    try:
        result = subprocess.run(
            ["gsettings", "get", "org.gnome.desktop.interface", "color-scheme"],
            capture_output=True, text=True, timeout=2, check=False,
        )
        return "light" if "prefer-light" in result.stdout else "dark"
    except (OSError, subprocess.TimeoutExpired):
        return "dark"


def theme_css(preferences: dict[str, Any] | None = None) -> bytes:
    preferences = preferences or load_settings()
    appearance = preferences.get("appearance", {})
    theme = resolve_theme(appearance.get("theme", "dark"))
    high_contrast = appearance.get("high_contrast", False)
    text_scale = appearance.get("text_scale", 100)
    accent = ACCENT_COLORS.get(appearance.get("accent", "violet"), ACCENT_COLORS["violet"])
    if theme == "light":
        background, foreground, surface = "#f4f6fc", "#172033", "#ffffff"
    else:
        background, foreground, surface = "#101629", "#eef0ff", "#17213a"
    if high_contrast:
        if theme == "light":
            background, foreground, surface = "#ffffff", "#000000", "#ffffff"
        else:
            background, foreground, surface = "#000000", "#ffffff", "#101010"
    return f"""
    window {{ background: {background}; color: {foreground}; font-size: {13 * text_scale / 100:.1f}pt; }}
    .zenova-surface, .panel, .navigation, .app-tile {{ background: {surface}; color: {foreground}; border-color: {accent}55; }}
    .nav-title, .brand, .star, #custom-zenova {{ color: {accent}; }}
    .nav-button {{ color: {foreground}; }}
    .nav-button:checked, button.suggested-action, .action, .zenova-accent {{ background: {accent}; color: #ffffff; }}
    .page-title, .metric, .app-name {{ color: {foreground}; }}
    .muted, .subtitle {{ color: {foreground}; opacity: 0.72; }}
    .dock {{ background: {surface}; border-color: {accent}; }}
    selection {{ background: {accent}; color: #ffffff; }}
    """.encode("utf-8")


def apply_gtk_preferences(preferences: dict[str, Any] | None = None) -> None:
    """Apply the selected color scheme to GTK applications in this user session."""
    preferences = preferences or load_settings()
    try:
        import gi
        gi.require_version("Gtk", "4.0")
        from gi.repository import Gtk
        gtk_settings = Gtk.Settings.get_default()
        if gtk_settings:
            gtk_settings.set_property(
                "gtk-application-prefer-dark-theme",
                resolve_theme(preferences.get("appearance", {}).get("theme", "dark")) == "dark",
            )
    except (ImportError, ValueError, AttributeError):
        pass


def _merge(base: dict, override: dict) -> dict:
    result = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _merge(result[key], value)
        else:
            result[key] = value
    return result


def migrate_settings(value: Any) -> dict[str, Any]:
    """Upgrade supported older preference schemas without discarding user choices."""
    if not isinstance(value, dict):
        return copy.deepcopy(DEFAULTS)
    version = value.get("schema_version", 1)
    if version == 1:
        migrated = _merge(DEFAULTS, value)
        migrated["schema_version"] = SCHEMA_VERSION
        return migrated
    if version in {2, 3, SCHEMA_VERSION}:
        migrated = _merge(DEFAULTS, value)
        migrated["schema_version"] = SCHEMA_VERSION
        return migrated
    return copy.deepcopy(DEFAULTS)


def _valid_settings(value: Any) -> bool:
    if not isinstance(value, dict) or value.get("schema_version") != SCHEMA_VERSION:
        return False
    dock = value.get("dock")
    appearance = value.get("appearance")
    launcher = value.get("launcher")
    if not all(isinstance(item, dict) for item in (dock, appearance, launcher)):
        return False
    if dock.get("position") not in {"bottom", "left", "right"}:
        return False
    if type(dock.get("icon_size")) is not int or not 32 <= dock["icon_size"] <= 56:
        return False
    if type(dock.get("magnification")) is not bool or type(dock.get("auto_hide")) is not bool:
        return False
    if type(dock.get("edge_reveal")) is not bool:
        return False
    if appearance.get("theme") not in ALLOWED_THEMES or appearance.get("accent") not in ALLOWED_ACCENTS:
        return False
    if type(appearance.get("reduced_motion")) is not bool or type(appearance.get("high_contrast")) is not bool:
        return False
    if type(appearance.get("text_scale")) is not int or not 80 <= appearance["text_scale"] <= 150:
        return False
    for key in ("wallpaper", "lock_wallpaper"):
        image_path = appearance.get(key)
        if not isinstance(image_path, str) or len(image_path) > 4096 or "\\x00" in image_path:
            return False
    for key in ("favorites", "recent"):
        entries = launcher.get(key)
        if not isinstance(entries, list) or len(entries) > 100:
            return False
        if any(not isinstance(item, str) or not item or len(item) > 256 for item in entries):
            return False
    return True


def load_settings() -> dict[str, Any]:
    defaults = copy.deepcopy(DEFAULTS)
    try:
        system_data = json.loads(SYSTEM_DEFAULTS.read_text(encoding="utf-8"))
        if isinstance(system_data, dict):
            candidate = migrate_settings(system_data)
            if _valid_settings(candidate):
                defaults = _merge(defaults, candidate)
    except (OSError, ValueError, TypeError):
        pass
    try:
        user_data = json.loads(USER_SETTINGS.read_text(encoding="utf-8"))
        candidate = migrate_settings(user_data)
        if _valid_settings(candidate):
            return _merge(defaults, candidate)
    except (OSError, ValueError, TypeError):
        pass
    return defaults


def save_settings(changes: dict[str, Any]) -> dict[str, Any]:
    """Update known preferences and atomically persist the result with owner-only permissions."""
    current = load_settings()
    updated = _merge(current, changes)
    updated["schema_version"] = SCHEMA_VERSION
    if not _valid_settings(updated):
        raise ValueError("Invalid Zenova preference value")
    USER_SETTINGS.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=".settings-", suffix=".tmp", dir=USER_SETTINGS.parent)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(updated, handle, indent=2, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, USER_SETTINGS)
        try:
            directory_fd = os.open(USER_SETTINGS.parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
        except OSError:
            pass
    except Exception:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise
    return updated


if __name__ == "__main__":
    print(json.dumps(load_settings(), indent=2))
