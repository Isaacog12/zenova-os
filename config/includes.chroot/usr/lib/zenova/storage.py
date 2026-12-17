"""Read-only disk discovery and guarded installation plan generation.

This module intentionally contains no partitioning, formatting, mounting-for-write,
or bootloader-writing functions. The next installer milestone must implement those
operations behind a separately reviewed transaction executor.
"""
from __future__ import annotations
from dataclasses import asdict, dataclass
import json
import subprocess
from typing import Any


class StorageError(RuntimeError):
    pass


@dataclass(frozen=True)
class Disk:
    path: str
    name: str
    size_bytes: int
    model: str
    serial: str
    wwn: str
    transport: str
    removable: bool
    read_only: bool
    partitions: tuple[dict[str, Any], ...]

    def stable_id(self) -> str:
        if self.wwn.strip():
            return f"wwn:{self.wwn.strip()}"
        if self.serial.strip():
            return f"serial:{self.serial.strip()}"
        return f"fallback:{self.model.strip()}:{self.size_bytes}:{self.path}"

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["stable_id"] = self.stable_id()
        result["partitions"] = list(self.partitions)
        return result


def _flatten_children(children: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    flattened: list[dict[str, Any]] = []
    for child in children or []:
        flattened.append(child)
        flattened.extend(_flatten_children(child.get("children")))
    return flattened


def inspect_disks() -> list[Disk]:
    command = [
        "lsblk", "--json", "--bytes",
        "--output", "NAME,PATH,TYPE,SIZE,MODEL,SERIAL,WWN,TRAN,RM,RO,FSTYPE,LABEL,UUID,PARTUUID,MOUNTPOINTS",
    ]
    try:
        result = subprocess.run(command, check=True, capture_output=True, text=True, timeout=15)
        payload = json.loads(result.stdout)
    except FileNotFoundError as exc:
        raise StorageError("lsblk is required for disk discovery.") from exc
    except subprocess.CalledProcessError as exc:
        raise StorageError(f"lsblk failed: {exc.stderr.strip()}") from exc
    except (json.JSONDecodeError, subprocess.TimeoutExpired) as exc:
        raise StorageError("Disk discovery returned invalid data or timed out.") from exc

    disks: list[Disk] = []
    for item in payload.get("blockdevices", []):
        if item.get("type") != "disk" or not item.get("path"):
            continue
        parts = tuple(_flatten_children(item.get("children")))
        disks.append(Disk(
            path=str(item["path"]),
            name=str(item.get("name") or ""),
            size_bytes=int(item.get("size") or 0),
            model=str(item.get("model") or "").strip(),
            serial=str(item.get("serial") or "").strip(),
            wwn=str(item.get("wwn") or "").strip(),
            transport=str(item.get("tran") or "").strip(),
            removable=bool(item.get("rm")),
            read_only=bool(item.get("ro")),
            partitions=parts,
        ))
    return disks


def make_plan(disk: Disk, mode: str, *, confirm_erase: bool = False) -> dict[str, Any]:
    if mode not in {"alongside", "erase", "manual"}:
        raise StorageError("Unsupported installation mode.")
    if disk.read_only:
        raise StorageError("The selected disk is read-only.")
    if disk.size_bytes < 20 * 1024**3:
        raise StorageError("The selected disk is smaller than the 20 GiB development minimum.")
    mounted = []
    for part in disk.partitions:
        mountpoints = part.get("mountpoints")
        if isinstance(mountpoints, list):
            active_mounts = [mount for mount in mountpoints if mount]
        else:
            active_mounts = []
        if part.get("mountpoint"):
            active_mounts.append(part["mountpoint"])
        if active_mounts:
            mounted.append(str(part.get("path") or part.get("name")))
    if mounted:
        raise StorageError("The selected disk has mounted partitions; refusing to plan against an in-use disk: " + ", ".join(mounted))
    if mode == "erase" and not confirm_erase:
        raise StorageError("Erase mode requires --confirm-erase even for a preview.")
    return {
        "schema": "zenova.storage-plan.v1",
        "disk": disk.to_dict(),
        "mode": mode,
        "operations": [],
        "requires_manual_partition_review": mode in {"alongside", "manual"},
        "destructive": mode == "erase",
        "execution_status": "NOT_IMPLEMENTED",
        "safety": [
            "This plan is informational and performs no disk writes.",
            "The disk must be rediscovered and its stable identity revalidated before any future write.",
            "Every destructive operation requires a separate explicit confirmation.",
            "Existing EFI System Partitions must be preserved unless the user explicitly selects otherwise.",
        ],
    }
