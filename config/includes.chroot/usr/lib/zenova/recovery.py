"""Read-only recovery helpers for Zenova live media."""
from __future__ import annotations
from typing import Any, Iterable

def iter_partitions(devices: Iterable[dict[str, Any]]):
    for device in devices:
        if device.get("type") == "part" and device.get("path"):
            yield device
        yield from iter_partitions(device.get("children") or [])

def mountpoints(partition: dict[str, Any]) -> list[str]:
    values = partition.get("mountpoints")
    result = [str(value) for value in values if value] if isinstance(values, list) else []
    if partition.get("mountpoint"):
        result.append(str(partition["mountpoint"]))
    return result

def is_live_media_partition(partition: dict[str, Any]) -> bool:
    protected = ("/run/live", "/lib/live/mount", "/cdrom", "/run/archiso")
    return any(any(path == prefix or path.startswith(prefix + "/") for prefix in protected)
               for path in mountpoints(partition))

def read_only_mount_options(filesystem: str) -> str:
    fs = (filesystem or "").lower()
    common = "ro,nosuid,nodev,noexec"
    if fs in {"ext2", "ext3", "ext4"}:
        return "ro,noload,nosuid,nodev,noexec"
    if fs == "xfs":
        return "ro,norecovery,nosuid,nodev,noexec"
    if fs == "btrfs":
        return "ro,nologreplay,nosuid,nodev,noexec"
    if fs in {"ntfs", "ntfs3", "vfat", "fat", "fat32", "exfat", "iso9660"}:
        return common
    raise ValueError(f"Unsupported recovery filesystem: {filesystem or 'unknown'}")
