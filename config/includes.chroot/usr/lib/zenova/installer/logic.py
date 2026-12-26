"""Interface-independent pieces of the Zenova installer (unit-tested, no GTK)."""
from __future__ import annotations

import re
from pathlib import Path

RESERVED = {"root", "daemon", "bin", "sys", "sync", "games", "man", "lp", "mail", "news", "uucp", "proxy",
            "www-data", "backup", "list", "irc", "nobody", "sudo", "admin", "zenova", "gdm"}
USERNAME_RE = re.compile(r"[a-z_][a-z0-9_-]{0,31}")
FRIENDLY = (
    ("is in use", "A partition on this drive is in use. Close any open files from it and try again."),
    ("started from", "That is the USB drive Zenova started from. Choose a drive in your computer."),
    ("no efi partition", "No EFI partition was found, so Zenova can't make your computer start into it."),
    ("no longer exists", "The list changed while you were choosing. Go back and pick again."),
    ("copying the system failed", "Copying files failed. The USB drive may be damaged or the disk may be failing."),
    ("squashfs not found", "The installer could not find the Zenova files on the USB. Restart from the USB and try again."),
    ("grub", "Zenova was copied, but the startup loader could not be installed."),
    ("password must", "That password is too short."),
)


def validate_username(name: str) -> str | None:
    if not name:
        return "Enter a username."
    if not USERNAME_RE.fullmatch(name):
        return "Use lowercase letters, numbers, - and _. Start with a letter."
    if name in RESERVED:
        return "That name is reserved. Choose another."
    return None


def validate_password(pw: str) -> str | None:
    if len(pw) < 8:
        return "Use at least 8 characters."
    if pw.lower() in {"password", "12345678", "qwertyui", "zenova123"}:
        return "That password is too easy to guess."
    return None


def hostname_for(user: str) -> str:
    base = re.sub(r"[^a-z0-9-]", "-", user.lower()).strip("-")
    return (f"{base}-zenova" if base else "zenova")[:63].strip("-") or "zenova"


def default_timezone() -> str:
    try:
        tz = Path("/etc/timezone").read_text().strip()
        if tz and Path("/usr/share/zoneinfo", tz).exists():
            return tz
    except OSError:
        pass
    return "UTC"


def parse_progress(line: str) -> tuple[int, str] | None:
    m = re.match(r"@@PROGRESS (\d{1,3}) (.*)", line.strip())
    return (min(int(m.group(1)), 100), m.group(2)) if m else None


def friendly_error(log_text: str) -> str:
    low = log_text.lower()
    for needle, msg in FRIENDLY:
        if needle in low:
            return msg
    return "The installation could not be completed."


def human(n: int | None) -> str:
    if n is None:
        return "—"
    for unit, div in (("TB", 1000**4), ("GB", 1000**3), ("MB", 1000**2)):
        if n >= div:
            v = n / div
            return f"{v:.1f} {unit}" if v < 100 else f"{v:.0f} {unit}"
    return f"{n // 1000} KB"


ROLE_TEXT = {"esp": "System (EFI)", "reserved": "Reserved", "recovery": "Recovery", "swap": "Swap",
             "container": "Extended"}
FS_TEXT = {"ntfs": "NTFS", "vfat": "FAT32", "exfat": "exFAT", "ext4": "Linux (ext4)", "ext3": "Linux (ext3)",
           "ext2": "Linux (ext2)", "btrfs": "Linux (btrfs)", "xfs": "Linux (xfs)", "crypto_LUKS": "Encrypted (LUKS)",
           "BitLocker": "Encrypted (BitLocker)", "swap": "Swap"}


def drive_title(drive: dict) -> str:
    extra = "  ·  USB drive Zenova started from" if drive["live_usb"] else ("  ·  Removable" if drive["removable"] else "")
    return f"Drive {drive['index']}  —  {drive['model']}  ({human(drive['size'])}){extra}"


def item_columns(item: dict) -> tuple[str, str, str, str]:
    """(name, total size, free space, type) exactly as the list shows them."""
    if item["kind"] == "free":
        return ("Unallocated space", human(item["size"]), human(item["size"]), "Unallocated")
    name = f"Partition {item['number']}"
    label = item.get("label") or ""
    if item.get("windows"):
        label = label or "Windows"
    if label:
        name += f": {label}"
    kind = ROLE_TEXT.get(item["role"]) or FS_TEXT.get(item["fstype"]) or (item["fstype"].upper() if item["fstype"] else "Unknown")
    if item.get("windows") and item["fstype"] == "ntfs":
        kind = "NTFS · Windows"
    return (name, human(item["size"]), human(item.get("free")), kind)


def selection_summary(drive: dict, item: dict) -> str:
    name = item_columns(item)[0]
    where = f"Drive {drive['index']}"
    if item["kind"] == "free":
        return f"Zenova will be installed in the unallocated space on {where}. Nothing else is changed."
    return (f"Zenova will be installed on {where} {name.split(':')[0]}. This partition will be formatted: "
            "everything on it will be deleted. Your other partitions are not touched.")


def engine_args(item: dict, user: str, password_file: str, phrase: str, timezone: str, report: str | None = None) -> list[str]:
    where = ["--partition", item["node"]] if item["kind"] == "partition" else \
        ["--free", f"{item['disk']}:{item['start']}:{item['sectors']}"]
    args = ["install", *where, "--user", user, "--password-file", password_file, "--hostname", hostname_for(user),
            "--timezone", timezone, "--confirm", phrase, "--progress"]
    return args + (["--report", report] if report else [])
