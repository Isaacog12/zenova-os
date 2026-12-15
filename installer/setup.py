"""First-install setup validation and read-only system inventory.

This module deliberately prepares a setup plan only. It never creates users,
changes passwords, changes the clock, connects networks, or writes to disks.
Those actions belong in the reviewed installation transaction executor.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any


USERNAME_RE = re.compile(r"^[a-z_][a-z0-9_-]{0,31}$")
PASSWORD_MIN_LENGTH = 10


class SetupError(ValueError):
    """Invalid or unavailable first-install setup data."""


@dataclass(frozen=True)
class Account:
    full_name: str
    username: str


def validate_account(full_name: str, username: str, password: str, confirmation: str) -> Account:
    full_name = full_name.strip()
    username = username.strip().lower()
    if not full_name or len(full_name) > 80 or any(ord(c) < 32 for c in full_name):
        raise SetupError("Enter a valid full name (1–80 characters).")
    if not USERNAME_RE.fullmatch(username):
        raise SetupError("Username must start with a letter or underscore and contain only lowercase letters, numbers, _ or - (maximum 32 characters).")
    if len(password) < PASSWORD_MIN_LENGTH:
        raise SetupError(f"Password must be at least {PASSWORD_MIN_LENGTH} characters.")
    if password != confirmation:
        raise SetupError("The passwords do not match.")
    if "\x00" in password or "\n" in password or "\r" in password:
        raise SetupError("Password contains an unsupported control character.")
    return Account(full_name=full_name, username=username)


def available_timezones() -> list[str]:
    """Return installed IANA zones, preferring timedatectl's canonical list."""
    if shutil.which("timedatectl"):
        try:
            result = subprocess.run(
                ["timedatectl", "list-timezones"], check=True, capture_output=True,
                text=True, timeout=10,
            )
            zones = sorted({line.strip() for line in result.stdout.splitlines() if line.strip()})
            if zones:
                return zones
        except (OSError, subprocess.SubprocessError):
            pass
    zone_root = Path("/usr/share/zoneinfo")
    zones = []
    if zone_root.is_dir():
        for path in zone_root.rglob("*"):
            if path.is_file() and not path.is_symlink():
                relative = path.relative_to(zone_root).as_posix()
                if "/" in relative and relative not in {"posixrules", "zone.tab", "zone1970.tab", "iso3166.tab"}:
                    zones.append(relative)
    return sorted(set(zones))


def _run(command: list[str], timeout: int = 8) -> str:
    try:
        result = subprocess.run(command, check=True, capture_output=True, text=True, timeout=timeout)
        return result.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def detect_network() -> dict[str, Any]:
    devices = []
    if shutil.which("nmcli"):
        raw = _run(["nmcli", "-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "device", "status"])
        for line in raw.splitlines():
            fields = line.split(":")
            if len(fields) >= 3:
                devices.append({
                    "device": fields[0], "type": fields[1], "state": fields[2],
                    "connection": fields[3] if len(fields) > 3 else "",
                })
    connected = any(item["state"] == "connected" for item in devices)
    return {
        "manager": "NetworkManager" if shutil.which("nmcli") else "not-detected",
        "connected": connected,
        "devices": devices,
        "setup_available": bool(shutil.which("nmcli")),
        "note": "Network credentials are never included in the setup summary.",
    }


def detect_hardware() -> dict[str, Any]:
    cpu = _run(["lscpu"])
    memory = ""
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("MemTotal:"):
                memory = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    graphics = _run(["sh", "-c", "lspci 2>/dev/null | grep -Ei 'VGA|3D|Display'"]) if shutil.which("lspci") else ""
    disks = _run(["lsblk", "-dn", "-o", "NAME,SIZE,MODEL"])
    interfaces = _run(["ip", "-brief", "link"])
    return {
        "cpu": cpu,
        "memory": memory,
        "graphics": graphics,
        "disks": disks,
        "network_interfaces": interfaces,
        "tools": {name: bool(shutil.which(name)) for name in ("lscpu", "lspci", "lsblk", "ip", "nmcli")},
    }


def build_setup_summary(
    *, full_name: str, username: str, password: str, confirmation: str,
    timezone: str, network: dict[str, Any] | None = None,
    hardware: dict[str, Any] | None = None,
) -> dict[str, Any]:
    account = validate_account(full_name, username, password, confirmation)
    if not timezone or not re.fullmatch(r"[A-Za-z0-9_+.-]+(?:/[A-Za-z0-9_+.-]+)*", timezone):
        raise SetupError("Choose a valid IANA time zone.")
    zone_path = Path("/usr/share/zoneinfo") / timezone
    if Path("/usr/share/zoneinfo").exists() and not zone_path.exists():
        raise SetupError("The selected time zone is not installed on this system.")
    return {
        "schema": "zenova.first-install.v1",
        "account": asdict(account),
        "timezone": timezone,
        "network": network if network is not None else detect_network(),
        "hardware": hardware if hardware is not None else detect_hardware(),
        "password": {"provided": True, "stored_in_summary": False},
        "execution_status": "PREVIEW_ONLY",
        "pending_actions": [
            "Create the user account on the installed target system.",
            "Set the password using a secure password hash through the system account tools.",
            "Apply the selected time zone to the installed target system.",
            "Connect to the selected network only after explicit user confirmation.",
            "Install or enable hardware drivers only after compatibility checks.",
        ],
    }
