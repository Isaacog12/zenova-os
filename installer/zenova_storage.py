"""Guarded free-space-only storage preparation for the Zenova live installer.

The only write path is: create one new GPT Linux partition wholly inside a
freshly revalidated free extent, then format that new partition as ext4.
Existing partitions are snapshotted and compared before any filesystem write.
"""
from __future__ import annotations

import fcntl
import json
import os
from contextlib import contextmanager
from pathlib import Path
import re
import stat
import subprocess
import tempfile
import shutil
import time

ESP_GUID = "c12a7328-f81f-11d2-ba4b-00a0c93ec93b"
MIN_ROOT_BYTES = 20 * 1024**3
PLAN_PATH = Path("/run/zenova/partition-plan.json")


class StorageError(RuntimeError):
    pass


def command(args: list[str], timeout: int = 30) -> str:
    try:
        result = subprocess.run(args, check=True, text=True, capture_output=True, timeout=timeout)
    except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        detail = getattr(exc, "stderr", "") or str(exc)
        raise StorageError(f"{' '.join(args[:3])} failed: {detail.strip()}") from exc
    return result.stdout


def _flatten(items):
    result = []
    for item in items or []:
        result.append(item)
        result.extend(_flatten(item.get("children")))
    return result


def _lsblk():
    raw = command([
        "lsblk", "--json", "--bytes", "--paths",
        "--output", "NAME,PATH,TYPE,SIZE,MODEL,SERIAL,WWN,RO,RM,FSTYPE,UUID,PARTUUID,PARTTYPE,START,MOUNTPOINTS,PTTYPE",
    ])
    try:
        return json.loads(raw).get("blockdevices", [])
    except json.JSONDecodeError as exc:
        raise StorageError("Disk discovery returned invalid JSON.") from exc


def _parted_layout(disk: str):
    raw = command(["parted", "--machine", "--script", disk, "unit", "s", "print", "free"])
    lines = [line.strip().rstrip(";") for line in raw.splitlines() if line.strip() and line.strip() != "BYT;"]
    if not lines:
        raise StorageError(f"Could not read partition layout for {disk}.")
    header = lines[0].split(":")
    if len(header) < 6:
        raise StorageError(f"Unrecognised partition table response for {disk}.")
    sector_size = int(header[3])
    table = header[5]
    records = []
    for line in lines[1:]:
        fields = line.split(":")
        if len(fields) < 5:
            continue
        number, start, end, size, kind = fields[:5]
        if kind == "free":
            start_sector = int(start.rstrip("s"))
            end_sector = int(end.rstrip("s"))
            if end_sector >= start_sector:
                records.append({
                    "start": start_sector, "end": end_sector,
                    "start_bytes": start_sector * sector_size,
                    "end_bytes": (end_sector + 1) * sector_size - 1,
                    "size_bytes": (end_sector - start_sector + 1) * sector_size,
                    "kind": "free",
                })
    return table, records, sector_size


def _snapshot(disk_node: dict):
    parts = []
    for item in _flatten(disk_node.get("children")):
        if item.get("type") != "part":
            continue
        mounts = [m for m in (item.get("mountpoints") or []) if m]
        parts.append({
            "path": item.get("path"),
            "start": int(item.get("start") or 0),
            "size": int(item.get("size") or 0),
            "partuuid": (item.get("partuuid") or "").lower(),
            "parttype": (item.get("parttype") or "").lower(),
            "fstype": (item.get("fstype") or "").lower(),
            "uuid": (item.get("uuid") or "").lower(),
            "mountpoints": sorted(mounts),
        })
    return sorted(parts, key=lambda p: (p["start"], p["path"] or ""))


def inspect_disks():
    result = []
    for node in _lsblk():
        if node.get("type") != "disk" or not node.get("path"):
            continue
        path = node["path"]
        try:
            table, free, sector_size = _parted_layout(path)
        except StorageError:
            # Keep uninitialised or unsupported disks visible so Advanced remains available.
            table, free, sector_size = "unknown", [], 512
        parts = _snapshot(node)
        esps = [p for p in parts if p["parttype"] == ESP_GUID and p["fstype"] in ("vfat", "fat", "fat32")]
        esp = esps[0] if len(esps) == 1 else None
        result.append({
            "path": path,
            "name": node.get("name") or path,
            "model": (node.get("model") or "").strip(),
            "size_bytes": int(node.get("size") or 0),
            "read_only": bool(node.get("ro")),
            "removable": bool(node.get("rm")),
            "table": table,
            "sector_size": sector_size,
            "stable_id": "wwn:" + str(node.get("wwn") or "").strip()
                if node.get("wwn") else "serial:" + str(node.get("serial") or "").strip()
                if node.get("serial") else f"fallback:{node.get('model')}:{node.get('size')}:{path}",
            "partitions": parts,
            "free": free,
            "efi": esp,
            "efi_count": len(esps),
        })
    return result


def _get_disk(path: str):
    node = next((n for n in _lsblk() if n.get("type") == "disk" and n.get("path") == path), None)
    if node is None:
        raise StorageError("The selected disk is no longer present. Refresh and select it again.")
    return node


def _assert_safe_disk(node: dict, disk: str):
    if node.get("ro"):
        raise StorageError("This disk is read-only.")
    table, free, sector_size = _parted_layout(disk)
    if table.lower() != "gpt":
        raise StorageError("Automatic installation currently requires a GPT disk with an existing EFI System Partition. Use Advanced for other layouts.")
    parts = _snapshot(node)
    if any(p["mountpoints"] for p in parts):
        mounted = ", ".join(p["path"] for p in parts if p["mountpoints"])
        raise StorageError(f"This disk has mounted partitions ({mounted}). Unmount them or choose another disk.")
    esps = [p for p in parts if p["parttype"] == ESP_GUID and p["fstype"] in ("vfat", "fat", "fat32")]
    if len(esps) != 1:
        raise StorageError("Automatic installation requires exactly one existing FAT EFI System Partition on the selected disk. Use Advanced.")
    esp = esps[0]
    if not esp["uuid"] or not esp["partuuid"]:
        raise StorageError("The existing EFI partition has no readable filesystem UUID or partition UUID; refusing automatic installation.")
    return table, parts, free, esp, sector_size


MIN_ESP_FREE_BYTES = 32 * 1024**2


def _esp_free_bytes(device: str) -> int:
    """Measure free FAT space without writing to or modifying the ESP."""
    mountpoint = Path(tempfile.mkdtemp(prefix="zenova-esp-check-"))
    mounted = False
    try:
        command(["mount", "-t", "vfat", "-o", "ro,nosuid,nodev,noexec", device, str(mountpoint)])
        mounted = True
        stats = os.statvfs(mountpoint)
        return int(stats.f_bavail * stats.f_frsize)
    except OSError as exc:
        raise StorageError(f"Could not safely inspect free space on the existing EFI partition ({device}): {exc}") from exc
    finally:
        if mounted:
            try:
                command(["umount", str(mountpoint)])
            except StorageError as exc:
                raise StorageError(f"Could not unmount the read-only EFI space check: {exc}") from exc
        shutil.rmtree(mountpoint, ignore_errors=True)


def _require_esp_capacity(device: str) -> int:
    free_bytes = _esp_free_bytes(device)
    if free_bytes < MIN_ESP_FREE_BYTES:
        free_mib = free_bytes / 1024**2
        required_mib = MIN_ESP_FREE_BYTES / 1024**2
        raise StorageError(
            f"The existing EFI System Partition has only {free_mib:.1f} MiB free. "
            f"Zenova needs at least {required_mib:.0f} MiB free for its signed boot files. "
            "Free space on the EFI partition and restart. No partition has been created and no EFI files were changed."
        )
    return free_bytes



@contextmanager
def _device_lock(disk: str):
    """Hold an exclusive advisory lock on the selected block-device inode.

    Every Zenova disk-writing entry point must use this lock. The descriptor
    also pins the opened device; callers re-check that the pathname still
    resolves to that exact block device immediately before each write.
    """
    fd = None
    try:
        fd = os.open(disk, os.O_RDONLY | os.O_CLOEXEC)
        opened = os.fstat(fd)
        current = os.stat(disk)
        if not stat.S_ISBLK(opened.st_mode) or not stat.S_ISBLK(current.st_mode):
            raise StorageError("The selected path is no longer a block device.")
        if opened.st_rdev != current.st_rdev or opened.st_ino != current.st_ino:
            raise StorageError("The selected device path changed while it was being opened.")
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise StorageError("This disk is already locked by another installer operation. Close the other installer and retry.") from exc
        yield fd
    except OSError as exc:
        raise StorageError(f"Could not lock the selected disk safely: {exc}") from exc
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass


def _assert_locked_path(disk: str, locked_fd: int) -> None:
    """Reject device-node replacement/hot-unplug after the lock was acquired."""
    try:
        opened = os.fstat(locked_fd)
        current = os.stat(disk)
    except OSError as exc:
        raise StorageError("The selected disk disappeared while locked. No further writes will be attempted.") from exc
    if (not stat.S_ISBLK(opened.st_mode) or not stat.S_ISBLK(current.st_mode)
            or opened.st_rdev != current.st_rdev or opened.st_ino != current.st_ino):
        raise StorageError("The selected disk path no longer identifies the locked device. No further writes will be attempted.")



def prepare_free_space(disk: str, start: int, end: int):
    """Lock, revalidate, then create and format one new partition in free space."""
    if not re.fullmatch(r"/dev/[A-Za-z0-9._/-]+", disk) or ".." in Path(disk).parts:
        raise StorageError("Invalid disk path.")
    if start < 1 or end <= start:
        raise StorageError("The selected free-space range is invalid.")
    with _device_lock(disk) as locked_fd:
        return _prepare_free_space_locked(disk, start, end, locked_fd)


def _prepare_free_space_locked(disk: str, start: int, end: int, locked_fd: int):
    node = _get_disk(disk)
    table, before, free, esp, sector_size = _assert_safe_disk(node, disk)
    if start * sector_size < 1024 * 1024:
        raise StorageError("The selected free-space range is not safely aligned beyond the first MiB.")
    disk_id = "wwn:" + str(node.get("wwn") or "").strip() if node.get("wwn") else "serial:" + str(node.get("serial") or "").strip() if node.get("serial") else f"fallback:{node.get('model')}:{node.get('size')}:{disk}"
    extent = next((f for f in free if f["start"] == start and f["end"] == end), None)
    if not extent:
        raise StorageError("That free-space area changed. Nothing was written; refresh the disk list.")
    if extent["size_bytes"] < MIN_ROOT_BYTES:
        raise StorageError("Select at least 20 GiB of free space for Zenova.")
    # Check ESP capacity before the first partition-table write. This mounts it read-only.
    esp_free_bytes = _require_esp_capacity(esp["path"])
    for part in before:
        part_start_bytes = part["start"] * 512
        part_end_bytes = part_start_bytes + part["size"] - 1
        selected_start_bytes = start * sector_size
        selected_end_bytes = (end + 1) * sector_size - 1
        if not (selected_end_bytes < part_start_bytes or selected_start_bytes > part_end_bytes):
            raise StorageError(f"Safety stop: selected space overlaps existing partition {part['path']}.")

    # Capture the disk identity and existing partition records again immediately
    # before the one permitted partition-table operation.
    fresh_node = _get_disk(disk)
    fresh_table, fresh_before, fresh_free, fresh_esp, fresh_sector_size = _assert_safe_disk(fresh_node, disk)
    if fresh_sector_size != sector_size:
        raise StorageError("Disk logical sector size changed during confirmation. No partition was created.")
    fresh_id = "wwn:" + str(fresh_node.get("wwn") or "").strip() if fresh_node.get("wwn") else "serial:" + str(fresh_node.get("serial") or "").strip() if fresh_node.get("serial") else f"fallback:{fresh_node.get('model')}:{fresh_node.get('size')}:{disk}"
    if fresh_id != disk_id:
        raise StorageError("The selected disk identity changed during confirmation. No partition was created.")
    if fresh_table != table or fresh_before != before or fresh_esp != esp:
        raise StorageError("Disk layout changed during confirmation. No partition was created.")
    if not any(f["start"] == start and f["end"] == end for f in fresh_free):
        raise StorageError("The selected free extent is no longer free. No partition was created.")

    # This operation creates a new partition in free space; it never formats,
    # deletes, resizes, or moves an existing partition.
    _assert_locked_path(disk, locked_fd)
    command(["parted", "--script", disk, "unit", "s", "mkpart", "ZenovaRoot", "ext4", f"{start}s", f"{end}s"])
    command(["partprobe", disk])
    command(["udevadm", "settle"], timeout=30)
    time.sleep(1)

    after_node = _get_disk(disk)
    after = _snapshot(after_node)
    new_parts = [p for p in after if p["path"] not in {old["path"] for old in before}]
    old_after = [p for p in after if p["path"] in {old["path"] for old in before}]
    if old_after != before or len(new_parts) != 1:
        raise StorageError("SAFETY ABORT: existing partition metadata changed or the new partition could not be uniquely identified. No filesystem formatting was attempted.")
    root = new_parts[0]
    expected_sectors = end - start + 1
    if root["start"] * 512 != start * sector_size or root["size"] != expected_sectors * sector_size:
        raise StorageError("SAFETY ABORT: the new partition does not exactly match the selected free-space extent. No filesystem formatting was attempted.")
    if root["parttype"] == ESP_GUID or root["path"] == esp["path"]:
        raise StorageError("SAFETY ABORT: refusing to format an EFI System Partition.")

    # Re-check all old partitions immediately before formatting the new device.
    _assert_locked_path(disk, locked_fd)
    verify_node = _get_disk(disk)
    verify_table, _verify_free, verify_sector_size = _parted_layout(disk)
    verify_parts = _snapshot(verify_node)
    verify_id = "wwn:" + str(verify_node.get("wwn") or "").strip() if verify_node.get("wwn") else "serial:" + str(verify_node.get("serial") or "").strip() if verify_node.get("serial") else f"fallback:{verify_node.get('model')}:{verify_node.get('size')}:{disk}"
    if verify_id != disk_id or verify_table.lower() != "gpt" or verify_sector_size != sector_size:
        raise StorageError("SAFETY ABORT: disk identity, partition table, or sector size changed before formatting.")
    verify_old = [p for p in verify_parts if p["path"] in {old["path"] for old in before}]
    if verify_old != before:
        raise StorageError("SAFETY ABORT: existing partition metadata changed before formatting.")
    _assert_locked_path(disk, locked_fd)
    command(["mkfs.ext4", "-F", "-L", "ZenovaRoot", root["path"]], timeout=180)
    command(["udevadm", "settle"], timeout=30)

    final_node = _get_disk(disk)
    final_parts = _snapshot(final_node)
    final_old = [p for p in final_parts if p["path"] in {old["path"] for old in before}]
    if final_old != before:
        raise StorageError("SAFETY ABORT: existing partition metadata changed during root formatting.")
    root_final = next((p for p in final_parts if p["path"] == root["path"]), None)
    if not root_final or root_final["fstype"] != "ext4" or not root_final["uuid"]:
        raise StorageError("New Zenova root partition did not pass filesystem verification.")
    esp_final = next((p for p in final_parts if p["path"] == esp["path"]), None)
    if esp_final != esp:
        raise StorageError("SAFETY ABORT: the existing EFI partition changed.")

    plan = {
        "schema": "zenova.install-plan.v1",
        "disk": disk,
        "disk_stable_id": disk_id,
        "root": {"device": root_final["path"], "uuid": root_final["uuid"], "start": start, "end": end},
        "efi": {"device": esp_final["path"], "uuid": esp_final["uuid"], "mountPoint": "/boot/efi", "free_bytes_at_preflight": esp_free_bytes},
        "existing_partitions": before,
        "safety": "Only the new root partition in the selected free extent was formatted. Existing partitions and the EFI filesystem were verified unchanged.",
    }
    PLAN_PATH.parent.mkdir(parents=True, exist_ok=True)
    temporary = PLAN_PATH.with_suffix(".tmp")
    temporary.write_text(json.dumps(plan, indent=2), encoding="utf-8")
    os.chmod(temporary, 0o600)
    temporary.replace(PLAN_PATH)
    return plan


def load_verified_plan(plan_path: Path = PLAN_PATH):
    path = Path(plan_path)
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise StorageError(
            f"Zenova partition plan not found at {path}. "
            "Start the installation using 'Install Zenova' (zenova-disk-picker) "
            "and complete disk selection before launching Calamares."
        ) from exc
    except OSError as exc:
        raise StorageError(f"Could not read Zenova partition plan at {path}: {exc}") from exc
    try:
        plan = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise StorageError("No valid Zenova disk selection was found. Restart the installer.") from exc
    if plan.get("schema") != "zenova.install-plan.v1":
        raise StorageError("Unsupported Zenova installation plan.")
    node = _get_disk(plan["disk"])
    table, current, _free, esp, _sector_size = _assert_safe_disk(node, plan["disk"])
    _require_esp_capacity(esp["path"])
    expected_old = plan.get("existing_partitions")
    all_parts = _snapshot(node)
    existing_now = [p for p in all_parts if p["path"] != plan["root"]["device"]]
    if existing_now != expected_old:
        raise StorageError("SAFETY ABORT: an existing partition changed after disk selection.")
    stable_id = "wwn:" + str(node.get("wwn") or "").strip() if node.get("wwn") else "serial:" + str(node.get("serial") or "").strip() if node.get("serial") else f"fallback:{node.get('model')}:{node.get('size')}:{plan['disk']}"
    if stable_id != plan.get("disk_stable_id"):
        raise StorageError("The selected disk identity changed. Restart the installer.")
    root = next((p for p in all_parts if p["path"] == plan["root"]["device"]), None)
    if not root or root["fstype"] != "ext4" or root["uuid"] != plan["root"]["uuid"] or root["start"] * 512 != plan["root"]["start"] * _sector_size or root["start"] * 512 + root["size"] - 1 != (plan["root"]["end"] + 1) * _sector_size - 1:
        raise StorageError("The new Zenova root partition failed its final verification.")
    esp_now = next((p for p in all_parts if p["path"] == plan["efi"]["device"]), None)
    if not esp_now or esp_now["uuid"] != plan["efi"]["uuid"] or esp_now["fstype"] not in ("vfat", "fat", "fat32"):
        raise StorageError("The existing EFI partition changed. Installation has been stopped.")
    return plan
