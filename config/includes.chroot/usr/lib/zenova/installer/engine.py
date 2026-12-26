#!/usr/bin/env python3
"""Zenova installer engine (runs as root; the wizard calls it through sudo).

  engine.py inventory                       JSON list of drives, partitions and unallocated space
  engine.py install --partition /dev/sda3 ...   format that partition and install Zenova on it
  engine.py install --free /dev/sda:START:SECTORS ...   create a partition in unallocated space
  engine.py rollback DISK --confirm "DELETE INCOMPLETE DISK"

Rules the engine enforces (not just the interface):
  * only the chosen partition is formatted; every other partition is left exactly as it was
  * the EFI System Partition is never formatted; Zenova only adds EFI/Zenova to it
  * refuses the USB/ISO it booted from, mounted partitions, EFI/reserved partitions, tiny partitions
  * the exact confirmation phrase must be passed
  * afterwards it checks that every other partition entry and every pre-existing EFI file is unchanged
"""
from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ESP_GUID = "C12A7328-F81F-11D2-BA4B-00A0C93EC93B"
MSR_GUID = "E3C9E316-0B5C-4DB8-817D-F92DF00215AE"
BASIC_GUID = "EBD0A0A2-B9E5-4433-87C0-68B6B72699C7"
RECOVERY_GUID = "DE94BBA4-06D1-4D40-A16A-BFD50179D6AC"
LINUX_GUID = "0FC63DAF-8483-4772-8E79-3D69D8477DE4"
SWAP_GUID = "0657FD6D-A4AB-43C4-84E5-0933C84B4F4F"
INCOMPLETE = "ZENOVA-INCOMPLETE"
MIN_GIB = 20
MIN_ESP_FREE = 32 * 1024 * 1024
GROUPS = ("sudo", "audio", "video", "netdev", "plugdev", "bluetooth")
SQUASHFS = ("/run/live/medium/live/filesystem.squashfs", "/lib/live/mount/medium/live/filesystem.squashfs",
            "/usr/lib/live/mount/medium/live/filesystem.squashfs")
LOG_PATH = "/var/log/zenova-install.log"
PROGRESS = False


class InstallError(Exception):
    pass


def step(pct: int, text: str) -> None:
    if PROGRESS:
        print(f"@@PROGRESS {pct} {text}", flush=True)


_log_fh = None


def log(msg: str) -> None:
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    global _log_fh
    try:
        if _log_fh is None:
            _log_fh = open(LOG_PATH, "a", encoding="utf-8")
        _log_fh.write(line + "\n")
        _log_fh.flush()
    except OSError:
        pass


def run(cmd, *, input=None, check=True, quiet=False, timeout=None) -> subprocess.CompletedProcess:
    if not quiet:
        log("$ " + " ".join(map(str, cmd)))
    data = input.encode() if isinstance(input, str) else input
    try:
        p = subprocess.run(list(map(str, cmd)), input=data, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise InstallError(f"command timed out: {' '.join(map(str, cmd))}")
    out, err = p.stdout.decode(errors="replace"), p.stderr.decode(errors="replace")
    if not quiet and (out.strip() or err.strip()):
        for ln in (out + err).strip().splitlines()[-8:]:
            log("  " + ln)
    if check and p.returncode != 0:
        raise InstallError(f"command failed ({p.returncode}): {' '.join(map(str, cmd))}\n{err.strip()[-400:]}")
    p.out = out  # type: ignore[attr-defined]
    return p


# ------------------------------------------------------------------ partition tables
@dataclasses.dataclass(frozen=True)
class Part:
    node: str
    start: int
    size: int
    type: str
    name: str = ""
    uuid: str = ""

    @property
    def end(self) -> int:
        return self.start + self.size

    @property
    def number(self) -> int:
        m = re.search(r"(\d+)$", self.node)
        return int(m.group(1)) if m else 0


@dataclasses.dataclass(frozen=True)
class Table:
    device: str
    label: str
    sector: int
    first: int
    last: int
    parts: tuple

    @property
    def align(self) -> int:
        return (1 << 20) // self.sector


def parse_table(text: str, disk_sectors: int | None = None) -> Table:
    t = json.loads(text)["partitiontable"]
    last = int(t["lastlba"]) if "lastlba" in t else (disk_sectors or 0) - 1
    parts = tuple(Part(p["node"], int(p["start"]), int(p["size"]), str(p.get("type", "")).upper(),
                       p.get("name", ""), str(p.get("uuid", "")).upper()) for p in t.get("partitions", []))
    return Table(t["device"], t["label"], int(t.get("sectorsize", 512)), int(t.get("firstlba", 2048)), last, parts)


def free_regions(table: Table, min_sectors: int = 1) -> list[tuple[int, int]]:
    a = table.align
    up = lambda v: -(-v // a) * a    # noqa: E731
    down = lambda v: v // a * a      # noqa: E731
    cursor, out = up(table.first), []
    for p in sorted(table.parts, key=lambda p: p.start):
        if down(p.start) - cursor >= min_sectors:
            out.append((cursor, down(p.start) - cursor))
        cursor = max(cursor, up(p.end))
    end = down(table.last + 1)
    if end - cursor >= min_sectors:
        out.append((cursor, end - cursor))
    return out


def part_role(p: Part, fstype: str) -> str:
    t = p.type.upper()
    if t in (ESP_GUID, "EF"):
        return "esp"
    if t == MSR_GUID:
        return "reserved"
    if t == RECOVERY_GUID:
        return "recovery"
    if t in (SWAP_GUID, "82") or fstype == "swap":
        return "swap"
    if t in ("5", "F", "85"):
        return "container"
    return "data"


# ------------------------------------------------------------------ eligibility (pure, unit-tested)
def partition_eligibility(*, role: str, size_bytes: int, mounted_other: bool, on_live_disk: bool,
                          uefi: bool, esp_ok: bool, esp_reason: str, table_label: str, fstype: str) -> tuple[bool, str]:
    if on_live_disk:
        return False, "This is the USB drive Zenova started from."
    if role == "esp":
        return False, "EFI system partition. Zenova adds its boot files here, but you can't install on it."
    if role == "reserved":
        return False, "Reserved by the system."
    if role == "swap":
        return False, "Swap space. Pick a different partition."
    if role == "container":
        return False, "Extended partition container."
    if size_bytes < MIN_GIB * 1024**3:
        return False, f"Too small. Zenova needs at least {MIN_GIB} GB."
    if fstype in ("crypto_LUKS", "BitLocker"):
        pass  # allowed: the user may knowingly replace an encrypted volume
    if uefi and not esp_ok:
        return False, esp_reason
    if not uefi and table_label == "gpt":
        return False, "Legacy (BIOS) boot needs a BIOS boot partition on this GPT disk."
    return True, ""


def free_eligibility(*, size_bytes: int, uefi: bool, esp_ok: bool, esp_reason: str, table_label: str,
                     primaries: int) -> tuple[bool, str]:
    if size_bytes < MIN_GIB * 1024**3:
        return False, f"Not enough space. Zenova needs at least {MIN_GIB} GB."
    if uefi and not esp_ok:
        return False, esp_reason
    if table_label == "gpt" and not uefi:
        return False, "Legacy (BIOS) boot needs a BIOS boot partition on this GPT disk."
    if table_label == "dos" and uefi:
        return False, "This disk uses the old MBR layout, which can't boot in UEFI mode."
    if table_label == "dos" and primaries >= 4:
        return False, "This disk already has four primary partitions."
    return True, ""


# ------------------------------------------------------------------ system probing
def lsblk() -> list[dict]:
    out = run(["lsblk", "-J", "-b", "-p", "-o", "NAME,TYPE,SIZE,RM,MODEL,PKNAME,MOUNTPOINTS,FSTYPE,LABEL"],
              quiet=True).out
    return json.loads(out)["blockdevices"]


def disk_sectors(dev: str) -> int:
    return int(run(["blockdev", "--getsz", dev], quiet=True).out.strip())


def read_table(dev: str) -> Table | None:
    p = run(["sfdisk", "-J", dev], check=False, quiet=True)
    if p.returncode != 0 or not p.out.strip():
        return None
    return parse_table(p.out, disk_sectors(dev))


def live_medium_disk() -> str | None:
    src = run(["findmnt", "-n", "-o", "SOURCE", "/run/live/medium"], check=False, quiet=True).out.strip()
    if not src:
        return None
    pk = run(["lsblk", "-no", "PKNAME", src], check=False, quiet=True).out.strip().splitlines()
    return "/dev/" + pk[0] if pk and pk[0] else src


def mountpoints(d: dict) -> list[str]:
    return [m for m in (d.get("mountpoints") or []) if m]


def usage_of(node: str, fstype: str, mps: list[str]) -> dict | None:
    """Total/free bytes and 'windows' flag for a partition, without leaving it mounted."""
    def stat(path):
        s = os.statvfs(path)
        return {"total": s.f_blocks * s.f_frsize, "free": s.f_bavail * s.f_frsize,
                "windows": os.path.isdir(os.path.join(path, "Windows", "System32"))}
    if mps:
        try:
            return stat(mps[0])
        except OSError:
            return None
    kind = {"ntfs": "ntfs-3g", "vfat": "vfat", "exfat": "exfat", "ext4": "ext4", "ext3": "ext3", "ext2": "ext2",
            "btrfs": "btrfs", "xfs": "xfs"}.get(fstype)
    if not kind:
        return None
    mp = tempfile.mkdtemp(prefix="zenova-probe-")
    try:
        opts = "ro,noexec,nosuid,nodev" + (",norecovery" if kind == "xfs" else "")
        if run(["mount", "-t", kind, "-o", opts, node, mp], check=False, quiet=True, timeout=20).returncode != 0:
            return None
        try:
            return stat(mp)
        finally:
            run(["umount", mp], check=False, quiet=True, timeout=20)
    except InstallError:
        return None
    finally:
        try:
            os.rmdir(mp)
        except OSError:
            pass


def esp_info(node: str, mps: list[str]) -> tuple[bool, str]:
    u = usage_of(node, "vfat", mps)
    if u is not None and u["free"] < MIN_ESP_FREE:
        return False, "The EFI partition is almost full (needs 32 MB free for Zenova's boot files)."
    return True, ""


def inventory(uefi: bool | None = None) -> dict:
    uefi = Path("/sys/firmware/efi").exists() if uefi is None else uefi
    live = live_medium_disk()
    devs = [d for d in lsblk() if d["type"] == "disk" and not re.match(r"/dev/(zram|loop|sr|ram|fd)", d["name"])]
    infos = []
    for d in devs:
        table = read_table(d["name"])
        infos.append((d, table))
    # ESP candidates across all drives
    esps: dict[str, tuple[str, bool, str]] = {}
    for d, table in infos:
        if table is None:
            continue
        kids = {c["name"]: c for c in d.get("children") or []}
        for p in table.parts:
            if part_role(p, (kids.get(p.node) or {}).get("fstype") or "") == "esp" and d["name"] != live:
                ok, why = esp_info(p.node, mountpoints(kids.get(p.node) or {}))
                esps.setdefault(d["name"], (p.node, ok, why))
    drives = []
    for idx, (d, table) in enumerate(infos):
        path = d["name"]
        on_live = path == live
        kids = {c["name"]: c for c in d.get("children") or []}
        sector = table.sector if table else 512
        items = []
        esp_node, esp_ok, esp_why = esps.get(path) or (next(iter(esps.values())) if esps else (None, False, ""))
        esp_reason = esp_why if esp_node else "No EFI partition was found. Zenova needs one to start your computer."
        if table is None:
            items.append({"kind": "free", "disk": path, "start": 2048, "sectors": disk_sectors(path) - 4096,
                          "size": int(d["size"]), "eligible": False, "sector": sector,
                          "reason": "This drive has no partition table. Use a disk tool to initialise it first."})
        else:
            seq = []
            for p in table.parts:
                c = kids.get(p.node) or {}
                seq.append((p.start, "part", p, c))
            for start, size in free_regions(table, (1 << 30) // sector):
                seq.append((start, "free", (start, size), None))
            for _, kind, obj, c in sorted(seq, key=lambda x: x[0]):
                if kind == "part":
                    p, fs, mps = obj, (c.get("fstype") or ""), mountpoints(c)
                    role = part_role(p, fs)
                    u = usage_of(p.node, fs, mps) if role not in ("reserved", "container", "swap") and fs not in ("crypto_LUKS", "BitLocker") else None
                    ok, why = partition_eligibility(
                        role=role, size_bytes=p.size * sector, mounted_other=bool(mps), on_live_disk=on_live,
                        uefi=uefi, esp_ok=bool(esp_node) and esp_ok, esp_reason=esp_reason,
                        table_label=table.label, fstype=fs)
                    items.append({"kind": "partition", "node": p.node, "number": p.number, "role": role,
                                  "size": p.size * sector, "fstype": fs, "label": c.get("label") or p.name or "",
                                  "total": (u or {}).get("total"), "free": (u or {}).get("free"),
                                  "windows": bool((u or {}).get("windows")), "mounted": mps,
                                  "eligible": ok, "reason": why, "start": p.start, "sector": sector})
                else:
                    start, size = obj
                    primaries = sum(1 for p in table.parts if part_role(p, "") != "container" and p.number <= 4)
                    ok, why = free_eligibility(size_bytes=size * sector, uefi=uefi, esp_ok=bool(esp_node) and esp_ok,
                                               esp_reason=esp_reason, table_label=table.label, primaries=primaries)
                    if on_live:
                        ok, why = False, "This is the USB drive Zenova started from."
                    items.append({"kind": "free", "disk": path, "start": start, "sectors": size, "size": size * sector,
                                  "eligible": ok, "reason": why, "sector": sector})
        drives.append({"index": idx, "path": path, "model": (d.get("model") or "Drive").strip(),
                       "size": int(d["size"]), "table": table.label if table else "none",
                       "removable": bool(d.get("rm")), "live_usb": on_live, "items": items})
    ram = 0
    try:
        ram = int(re.search(r"MemTotal:\s+(\d+)", Path("/proc/meminfo").read_text()).group(1)) * 1024
    except (OSError, AttributeError):
        pass
    return {"uefi": uefi, "ram": ram, "drives": drives}


def find_item(inv: dict, *, partition: str | None = None, free: str | None = None) -> tuple[dict, dict]:
    for d in inv["drives"]:
        for it in d["items"]:
            if partition and it["kind"] == "partition" and it["node"] == partition:
                return d, it
            if free and it["kind"] == "free":
                disk, start, sectors = free.split(":")
                if it["disk"] == disk and it["start"] == int(start) and it["sectors"] == int(sectors):
                    return d, it
    raise InstallError("The chosen partition or free space no longer exists. Refresh the list and choose again.")


def choose_esp(inv: dict, drive: dict, override: str | None) -> str | None:
    if not inv["uefi"]:
        return None
    if override:
        return override
    cands = []
    for d in inv["drives"]:
        if d["live_usb"]:
            continue
        for it in d["items"]:
            if it["kind"] == "partition" and it["role"] == "esp":
                cands.append((d["path"] != drive["path"], it["node"]))
    return sorted(cands)[0][1] if cands else None


def phrase_for(kind: str, ident: str) -> str:
    return f"FORMAT {ident}" if kind == "partition" else f"CREATE ON {ident}"


# ------------------------------------------------------------------ helpers for the install
def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(4 << 20), b""):
            h.update(b)
    return h.hexdigest()


def snapshot_tree(root: str) -> dict[str, str]:
    snap = {}
    for dp, _d, files in os.walk(root):
        for fn in files:
            p = os.path.join(dp, fn)
            if not os.path.islink(p):
                snap[os.path.relpath(p, root)] = sha256_file(p)
    return snap


class Mount:
    def __init__(self, src, dst, *opts):
        self.src, self.dst, self.opts = src, dst, opts

    def __enter__(self):
        Path(self.dst).mkdir(parents=True, exist_ok=True)
        run(["mount", *self.opts, self.src, self.dst], quiet=True)
        return self

    def __exit__(self, *exc):
        run(["umount", "-R", self.dst], check=False, quiet=True)


def rsync_with_progress(cmd: list) -> None:
    log("$ " + " ".join(map(str, cmd)))
    p = subprocess.Popen(list(map(str, cmd)), stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    last, tail = -1, b""
    assert p.stdout is not None
    while True:
        chunk = p.stdout.read(512)
        if not chunk:
            break
        tail = (tail + chunk)[-2000:]
        m = re.findall(rb"(\d{1,3})%", chunk)
        if m:
            pct = min(int(m[-1]), 100)
            if pct > last:
                last = pct
                step(18 + int(pct * 0.62), "Copying Zenova to your disk")
    if p.wait() != 0:
        raise InstallError("copying the system failed: " + tail.decode(errors="replace")[-300:])


def efi_state() -> tuple[str, list[str]] | None:
    if not Path("/sys/firmware/efi").exists() or not shutil.which("efibootmgr"):
        return None
    p = run(["efibootmgr"], check=False, quiet=True)
    if p.returncode != 0:
        return None
    order = re.search(r"BootOrder:\s*(\S+)", p.out)
    return (order.group(1) if order else "",
            [f"{n} {lbl.strip()}" for n, lbl in re.findall(r"^Boot([0-9A-Fa-f]{4})\*?\s+(.*)$", p.out, re.M)])


def release_automounts(disk: str) -> None:
    p = run(["lsblk", "-nrpo", "PATH,MOUNTPOINT", disk], check=False, quiet=True)
    for line in p.out.splitlines():
        parts = line.split(None, 1)
        if len(parts) == 2:
            run(["umount", parts[0]], check=False, quiet=True)
            if mountpoints_of(parts[0]):
                raise InstallError(f"{parts[0]} is in use ({parts[1]}). Close anything using it and try again.")


def mountpoints_of(node: str) -> list[str]:
    return [m for m in run(["findmnt", "-rn", "-o", "TARGET", "-S", node], check=False, quiet=True).out.split() if m]


# ------------------------------------------------------------------ the installer
class Installer:
    def __init__(self, a, inv, drive, item):
        self.a, self.inv, self.drive, self.item = a, inv, drive, item
        self.target = Path("/target")
        self.uefi = inv["uefi"]
        self.disk = drive["path"]
        self.esp = choose_esp(inv, drive, a.esp)
        self.node = item.get("node")
        self.created = False
        self.efi_before = efi_state()
        self.report: dict = {"disk": self.disk}
        self.pre: dict = {}

    # --- before touching anything
    def preflight(self):
        it = self.item
        if not it["eligible"]:
            raise InstallError(it["reason"] or "That location can't be used.")
        if self.uefi and not self.esp:
            raise InstallError("No EFI partition was found. Zenova needs one to start your computer.")
        if self.drive["live_usb"]:
            raise InstallError("That is the USB drive Zenova started from.")
        release_automounts(self.disk)
        if it["kind"] == "partition":
            for mp in mountpoints_of(self.node):
                raise InstallError(f"{self.node} is in use ({mp}).")
        # remember what must not change
        table = read_table(self.disk)
        self.pre["table"] = {p.node: (p.start, p.size, p.type, p.uuid) for p in (table.parts if table else ())
                             if p.node != self.node}
        if self.esp:
            with Mount(self.esp, "/mnt/zenova-esp", "-o", "ro"):
                self.pre["esp"] = snapshot_tree("/mnt/zenova-esp")

    # --- disk work
    def make_partition(self):
        it, disk = self.item, self.disk
        before = {p.node for p in read_table(disk).parts}
        t = read_table(disk)
        ptype = LINUX_GUID if t.label == "gpt" else "83"
        line = f'start={it["start"]}, size={it["sectors"]}, type={ptype}' + (f', name="{INCOMPLETE}-root"' if t.label == "gpt" else "")
        run(["sfdisk", "--append", "--wipe", "always", "--wipe-partitions", "always", disk], input=line + "\n")
        run(["udevadm", "settle"], check=False, quiet=True)
        run(["partprobe", disk], check=False, quiet=True)
        run(["udevadm", "settle"], check=False, quiet=True)
        new = [p for p in read_table(disk).parts if p.node not in before]
        if len(new) != 1:
            raise InstallError("could not create the new partition")
        self.node, self.created = new[0].node, True
        for _ in range(50):
            if os.path.exists(self.node):
                break
            time.sleep(0.2)

    def format_target(self):
        node, disk = self.node, self.disk
        t = read_table(disk)
        num = re.search(r"(\d+)$", node).group(1)
        run(["wipefs", "-a", node])
        run(["mkfs.ext4", "-F", "-L", "Zenova", node])
        # mark it as a Linux partition (only this one entry changes)
        run(["sfdisk", "--part-type", disk, num, LINUX_GUID if t.label == "gpt" else "83"], check=False, quiet=True)
        if t.label == "gpt":
            run(["sfdisk", "--part-label", disk, num, INCOMPLETE + "-root"], check=False, quiet=True)
        run(["udevadm", "settle"], check=False, quiet=True)

    def uuid(self, dev):
        return run(["blkid", "-s", "UUID", "-o", "value", dev], quiet=True).out.strip()

    def mount_target(self):
        t = self.target
        t.mkdir(parents=True, exist_ok=True)
        run(["mount", self.node, t])
        if self.uefi:
            (t / "boot/efi").mkdir(parents=True, exist_ok=True)
            run(["mount", self.esp, t / "boot/efi"])

    def copy_system(self):
        src = self.a.source or next((p for p in SQUASHFS if os.path.exists(p)), None)
        if not src:
            raise InstallError("live filesystem.squashfs not found (start from the Zenova USB).")
        with Mount(src, "/mnt/zenova-src", "-t", "squashfs", "-o", "ro,loop"):
            rsync_with_progress(["rsync", "-aHAXx", "--numeric-ids", "--no-inc-recursive", "--info=progress2",
                                 "/mnt/zenova-src/", f"{self.target}/"])

    def chroot(self, *cmd, input=None, check=True):
        return run(["chroot", self.target, *cmd], input=input, check=check)

    def bind(self):
        for src, dst in (("/dev", "dev"), ("/proc", "proc"), ("/sys", "sys"), ("/run", "run")):
            run(["mount", "--rbind", src, self.target / dst], quiet=True)
            run(["mount", "--make-rslave", self.target / dst], quiet=True)

    def unbind(self):
        for d in ("run", "sys", "proc", "dev"):
            run(["umount", "-R", "-l", self.target / d], check=False, quiet=True)

    def configure(self):
        t, a = self.target, self.a
        fstab = ["# /etc/fstab: generated by the Zenova installer",
                 f"UUID={self.uuid(self.node)} / ext4 defaults,noatime 0 1"]
        if self.uefi:
            fstab.append(f"UUID={self.uuid(self.esp)} /boot/efi vfat umask=0077 0 2")
        (t / "etc/fstab").write_text("\n".join(fstab) + "\n")
        (t / "etc/hostname").write_text(a.hostname + "\n")
        (t / "etc/hosts").write_text(f"127.0.0.1 localhost\n127.0.1.1 {a.hostname}\n::1 localhost ip6-localhost\n")
        zone = t / "usr/share/zoneinfo" / a.timezone
        if zone.exists():
            lt = t / "etc/localtime"
            lt.unlink(missing_ok=True)
            lt.symlink_to(f"/usr/share/zoneinfo/{a.timezone}")
            (t / "etc/timezone").write_text(a.timezone + "\n")
        (t / "etc/default/locale").write_text("LANG=en_US.UTF-8\n")
        (t / "etc/machine-id").write_text("")
        dm = t / "var/lib/dbus/machine-id"
        dm.parent.mkdir(parents=True, exist_ok=True)
        dm.unlink(missing_ok=True)
        dm.symlink_to("/etc/machine-id")
        groups = [g for g in GROUPS if self.chroot("getent", "group", g, check=False).returncode == 0]
        self.chroot("useradd", "-m", "-s", "/bin/bash", "-G", ",".join(groups), a.user)
        self.chroot("chpasswd", input=f"{a.user}:{a.password}\n")
        self.chroot("passwd", "-l", "root", check=False)
        if a.kernel_args:
            gd = t / "etc/default/grub.d"
            gd.mkdir(parents=True, exist_ok=True)
            (gd / "20-zenova-install.cfg").write_text(f'GRUB_CMDLINE_LINUX_DEFAULT="quiet splash {a.kernel_args}"\n')

    def bootloader(self):
        t = self.target
        self.chroot("update-initramfs", "-u", "-k", "all")
        if self.uefi:
            owner = t / "boot/efi/EFI/Zenova/.zenova-owner"
            if (t / "boot/efi/EFI/Zenova").exists() and owner.exists():
                shutil.rmtree(t / "boot/efi/EFI/Zenova")  # a previous Zenova install of ours
            self.chroot("/usr/local/sbin/zenova-grub-install", "--target=x86_64-efi", "--efi-directory=/boot/efi",
                        "--bootloader-id=Zenova", "--recheck")
            owner.parent.mkdir(parents=True, exist_ok=True)
            owner.write_text("zenova\n")
        else:
            self.chroot("grub-install", "--target=i386-pc", "--recheck", self.disk)
        self.chroot("update-grub")
        if not (t / "boot/grub/grub.cfg").exists():
            raise InstallError("grub.cfg was not generated")

    def cleanup_target(self):
        """Same clean-up the old installer did, plus removing the installer itself."""
        t = self.target
        gdm = t / "etc/gdm3/daemon.conf"
        if gdm.exists():
            txt = "\n".join(l for l in gdm.read_text().splitlines()
                            if l.strip() not in ("AutomaticLoginEnable=True", "AutomaticLogin=zenova"))
            gdm.write_text(txt + "\n")
        for rel in ("etc/xdg/autostart/zenova-installer.desktop", "usr/share/applications/zenova-installer.desktop",
                    "usr/local/bin/zenova-install", "usr/local/sbin/zenova-grub-install"):
            (t / rel).unlink(missing_ok=True)
        shutil.rmtree(t / "usr/lib/zenova/installer", ignore_errors=True)

    def finish_labels(self):
        t = read_table(self.disk)
        if t and t.label == "gpt":
            num = re.search(r"(\d+)$", self.node).group(1)
            run(["sfdisk", "--part-label", self.disk, num, "Zenova"], check=False, quiet=True)

    def cleanup_mounts(self):
        self.unbind()
        run(["umount", "-R", "-l", self.target], check=False, quiet=True)

    def restore_efi(self):
        if self.efi_before is None:
            return
        now = efi_state()
        if now is None:
            return
        before_ids = {e.split()[0] for e in self.efi_before[1]}
        for e in now[1]:
            if e.split()[0] not in before_ids and "Zenova" in e:
                run(["efibootmgr", "-b", e.split()[0], "-B"], check=False)
        if self.efi_before[0]:
            run(["efibootmgr", "-o", self.efi_before[0]], check=False)

    def rollback_partial(self):
        log("install failed: restoring the boot order and removing what this run added")
        self.cleanup_mounts()
        self.restore_efi()
        if self.esp:
            with Mount(self.esp, "/mnt/zenova-esp"):
                owner = Path("/mnt/zenova-esp/EFI/Zenova/.zenova-owner")
                if owner.exists() or self.created:
                    shutil.rmtree("/mnt/zenova-esp/EFI/Zenova", ignore_errors=True)
        if self.created and self.node:
            run(["sfdisk", "--delete", self.disk, re.search(r"(\d+)$", self.node).group(1)], check=False)

    def verify(self):
        t = read_table(self.disk)
        now = {p.node: (p.start, p.size, p.type, p.uuid) for p in (t.parts if t else ())}
        res = {"other_partitions_unchanged": all(now.get(n) == v for n, v in self.pre["table"].items())}
        if self.esp and "esp" in self.pre:
            with Mount(self.esp, "/mnt/zenova-esp", "-o", "ro"):
                after = snapshot_tree("/mnt/zenova-esp")
            res["efi_files_preserved"] = all(after.get(k) == v for k, v in self.pre["esp"].items())
            res["zenova_loader_present"] = any(k.startswith("EFI/Zenova/") for k in after)
        res["ok"] = all(v for v in res.values())
        self.report["checks"] = res
        if not res["ok"]:
            raise InstallError("verification FAILED: " + json.dumps(res))

    def run(self):
        step(2, "Checking your drives")
        self.preflight()
        step(6, "Preparing the partition")
        if self.item["kind"] == "free":
            self.make_partition()
        self.format_target()
        step(14, "Creating the file system")
        self.mount_target()
        step(18, "Copying Zenova to your disk")
        self.copy_system()
        self.bind()
        try:
            step(82, "Setting up your account")
            self.configure()
            step(88, "Installing the bootloader")
            self.bootloader()
            self.cleanup_target()
        finally:
            self.unbind()
        step(96, "Finishing up")
        self.finish_labels()
        self.cleanup_mounts()
        self.verify()
        step(100, "Done")


# ------------------------------------------------------------------ commands
def cmd_inventory(a) -> int:
    print(json.dumps(inventory(), indent=None if a.compact else 2))
    return 0


def cmd_install(a) -> int:
    global PROGRESS
    PROGRESS = a.progress
    if not a.partition and not a.free:
        raise InstallError("choose --partition or --free")
    pw = Path(a.password_file).read_text().rstrip("\n") if a.password_file else ""
    if len(pw) < 8:
        raise InstallError("password must be at least 8 characters")
    a.password = pw
    if not re.fullmatch(r"[a-z_][a-z0-9_-]{0,31}", a.user or "") or a.user == "root":
        raise InstallError("invalid username")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,62}", a.hostname):
        raise InstallError("invalid computer name")
    inv = inventory()
    drive, item = find_item(inv, partition=a.partition, free=a.free)
    ident = item["node"] if item["kind"] == "partition" else item["disk"]
    want = phrase_for(item["kind"], ident)
    if a.confirm != want:
        raise InstallError("confirmation phrase did not match; nothing was changed")
    inst = Installer(a, inv, drive, item)
    try:
        inst.run()
    except Exception:
        if not a.keep_on_failure:
            inst.rollback_partial()
        raise
    inst.report["result"] = "installed"
    if a.report:
        Path(a.report).write_text(json.dumps(inst.report, indent=2))
    log("Installation complete.")
    return 0


def cmd_rollback(a) -> int:
    t = read_table(a.disk)
    stale = [p for p in (t.parts if t else ()) if p.name.startswith(INCOMPLETE)]
    if not stale:
        print("No incomplete Zenova install found on", a.disk)
        return 0
    if a.confirm != f"DELETE INCOMPLETE {a.disk}":
        raise InstallError("confirmation phrase did not match; nothing was changed")
    for p in reversed(stale):
        run(["sfdisk", "--delete", a.disk, str(p.number)])
    print("Removed the unfinished Zenova partitions.")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="zenova-installer-engine")
    sub = ap.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("inventory")
    i.add_argument("--compact", action="store_true")
    n = sub.add_parser("install")
    n.add_argument("--partition")
    n.add_argument("--free", help="DISK:START_SECTOR:SECTORS")
    n.add_argument("--esp")
    n.add_argument("--user")
    n.add_argument("--password-file")
    n.add_argument("--hostname", default="zenova")
    n.add_argument("--timezone", default="UTC")
    n.add_argument("--source")
    n.add_argument("--confirm", default="")
    n.add_argument("--progress", action="store_true")
    n.add_argument("--report")
    n.add_argument("--kernel-args", default="")
    n.add_argument("--keep-on-failure", action="store_true")
    r = sub.add_parser("rollback")
    r.add_argument("disk")
    r.add_argument("--confirm", default="")
    a = ap.parse_args(argv)
    if os.geteuid() != 0:
        print("The installer engine must run as root.", file=sys.stderr)
        return 2
    try:
        return {"inventory": cmd_inventory, "install": cmd_install, "rollback": cmd_rollback}[a.cmd](a)
    except InstallError as e:
        log(f"ERROR: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
