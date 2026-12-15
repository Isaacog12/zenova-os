#!/usr/bin/python3
"""Versioned, per-user Zenova preferences with safe atomic persistence."""
from __future__ import annotations

import copy
import json
import os
import tempfile
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 1
SYSTEM_DEFAULTS = Path("/etc/zenova/defaults.json")
USER_SETTINGS = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "zenova" / "settings.json"

DEFAULTS: dict[str, Any] = {
    "schema_version": SCHEMA_VERSION,
    "dock": {
        "position": "bottom",
        "icon_size": 42,
        "magnification": True,
        "auto_hide": False
    },
    "appearance": {
        "theme": "dark",
        "accent": "violet",
        "reduced_motion": False
    }
}


def _valid_settings(value: Any) -> bool:
    if not isinstance(value, dict) or value.get("schema_version") != SCHEMA_VERSION:
        return False
    dock = value.get("dock")
    appearance = value.get("appearance")
    if not isinstance(dock, dict) or not isinstance(appearance, dict):
        return False
    if dock.get("position") not in {"bottom", "left", "right"}:
        return False
    if type(dock.get("icon_size")) is not int or not 32 <= dock["icon_size"] <= 56:
        return False
    if type(dock.get("magnification")) is not bool or type(dock.get("auto_hide")) is not bool:
        return False
    if appearance.get("theme") not in {"dark", "light", "system"}:
        return False
    if appearance.get("accent") not in {"violet", "blue", "teal"}:
        return False
    return type(appearance.get("reduced_motion")) is bool


def _merge(base: dict, override: dict) -> dict:
    result = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _merge(result[key], value)
        else:
            result[key] = value
    return result


def load_settings() -> dict[str, Any]:
    defaults = copy.deepcopy(DEFAULTS)
    try:
        system_data = json.loads(SYSTEM_DEFAULTS.read_text(encoding="utf-8"))
        if _valid_settings(system_data):
            defaults = _merge(defaults, system_data)
    except (OSError, ValueError, TypeError):
        pass

    try:
        user_data = json.loads(USER_SETTINGS.read_text(encoding="utf-8"))
        if _valid_settings(user_data):
            return _merge(defaults, user_data)
    except (OSError, ValueError, TypeError):
        pass
    return defaults


def save_settings(changes: dict[str, Any]) -> dict[str, Any]:
    """Update only known preference keys and atomically persist the result."""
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
