#!/usr/bin/python3
"""Zenova live recovery centre. It only mounts data filesystems read-only."""
from __future__ import annotations
import subprocess
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk
from recovery import iter_partitions, is_live_media_partition, mountpoints, read_only_mount_options

class RecoveryCenter(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="name.zenova.RecoveryCenter")
        self.rows = None
        self.status = None

    def do_activate(self):
        window = Gtk.ApplicationWindow(application=self, title="Zenova Recovery Center")
        window.set_default_size(820, 600)
        window.set_resizable(True)
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        outer.set_margin_top(20); outer.set_margin_bottom(20)
        outer.set_margin_start(22); outer.set_margin_end(22)
        heading = Gtk.Label(label="Zenova Recovery Center")
        heading.add_css_class("title-1"); heading.set_xalign(0)
        outer.append(heading)
        intro = Gtk.Label(label="Browse files on an existing disk without writing to it. Partitions are mounted read-only; this tool does not repair filesystems, change bootloaders or install an operating system.")
        intro.set_wrap(True); intro.set_xalign(0)
        outer.append(intro)
        refresh = Gtk.Button(label="Refresh disks"); refresh.set_halign(Gtk.Align.START)
        refresh.connect("clicked", self.refresh_partitions)
        outer.append(refresh)
        self.rows = Gtk.ListBox()
        self.rows.set_selection_mode(Gtk.SelectionMode.NONE)
        scroll = Gtk.ScrolledWindow(); scroll.set_vexpand(True); scroll.set_child(self.rows)
        outer.append(scroll)
        self.status = Gtk.Label(label="Select a data partition to mount it read-only.")
        self.status.set_xalign(0); self.status.set_wrap(True)
        outer.append(self.status)
        warning = Gtk.Label(label="Important: back up valuable files before attempting repairs. Windows hibernation, BitLocker and encrypted Linux volumes require separate handling.")
        warning.set_wrap(True); warning.set_xalign(0); warning.add_css_class("warning")
        outer.append(warning)
        window.set_child(outer); window.present()
        self.refresh_partitions()

    def run_command(self, command, timeout=45):
        return subprocess.run(command, capture_output=True, text=True, timeout=timeout, check=False)

    def refresh_partitions(self, *_):
        child = self.rows.get_first_child()
        while child:
            next_child = child.get_next_sibling()
            self.rows.remove(child)
            child = next_child
        try:
            result = self.run_command(["lsblk", "--json", "--bytes", "--output", "NAME,PATH,TYPE,SIZE,FSTYPE,LABEL,UUID,RO,MOUNTPOINTS"])
            if result.returncode != 0:
                raise RuntimeError(result.stderr.strip() or "lsblk failed")
            import json
            devices = json.loads(result.stdout).get("blockdevices", [])
            parts = [part for part in iter_partitions(devices) if not is_live_media_partition(part)]
        except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
            self.status.set_text(f"Could not inspect disks: {error}")
            return
        if not parts:
            self.status.set_text("No eligible data partitions were detected. The live USB is intentionally excluded.")
            return
        for part in parts:
            self.add_partition_row(part)
        self.status.set_text(f"Found {len(parts)} partition(s). The live installation media is excluded.")

    def add_partition_row(self, part):
        path = str(part["path"])
        fs = str(part.get("fstype") or "")
        label = str(part.get("label") or fs or "Unknown filesystem")
        size = int(part.get("size") or 0) / 1024**3
        row = Gtk.ListBoxRow()
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        box.set_margin_top(8); box.set_margin_bottom(8)
        box.set_margin_start(8); box.set_margin_end(8)
        details = Gtk.Label(label=f"{path} · {label} · {size:.1f} GiB")
        details.set_xalign(0); details.set_hexpand(True)
        box.append(details)
        points = mountpoints(part)
        if points:
            read_only = self.is_mounted_read_only(path)
            if read_only:
                open_button = Gtk.Button(label="Open read-only folder")
                open_button.connect("clicked", self.open_folder, path)
                box.append(open_button)
            else:
                details.set_text(f"{path} · {label} · mounted read-write; unmount before recovery")
            unmount = Gtk.Button(label="Unmount")
            unmount.connect("clicked", self.unmount_partition, path)
            box.append(unmount)
        else:
            mount = Gtk.Button(label="Mount read-only")
            try:
                read_only_mount_options(fs)
                mount.set_sensitive(True)
            except ValueError:
                mount.set_sensitive(False)
                details.set_text(f"{path} · {label} · unsupported or encrypted filesystem")
            mount.connect("clicked", self.mount_partition, path, fs)
            box.append(mount)
        row.set_child(box); self.rows.append(row)

    def is_mounted_read_only(self, device):
        try:
            with open("/proc/mounts", encoding="utf-8") as handle:
                for line in handle:
                    fields = line.split()
                    if len(fields) >= 4 and fields[0] == device:
                        return "ro" in fields[3].split(",")
        except OSError:
            pass
        return False

    def mount_partition(self, _button, device, filesystem):
        try:
            options = read_only_mount_options(filesystem)
            result = self.run_command(["udisksctl", "mount", "--block-device", device, "--options", options])
            if result.returncode != 0:
                raise RuntimeError(result.stderr.strip() or "Read-only mount failed")
            self.status.set_text(result.stdout.strip() or f"{device} mounted read-only.")
            self.refresh_partitions()
        except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as error:
            self.status.set_text(f"Could not mount {device} read-only: {error}")

    def open_folder(self, _button, device):
        try:
            result = self.run_command(["lsblk", "--noheadings", "--output", "MOUNTPOINTS", device])
            points = [line.strip() for line in result.stdout.splitlines() if line.strip()]
            if not points:
                raise RuntimeError("No mount point is available.")
            subprocess.Popen(["thunar", points[0]], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
            self.status.set_text(f"Could not open the mounted folder: {error}")

    def unmount_partition(self, _button, device):
        try:
            result = self.run_command(["udisksctl", "unmount", "--block-device", device])
            if result.returncode != 0:
                raise RuntimeError(result.stderr.strip() or "Unmount failed")
            self.status.set_text(result.stdout.strip() or f"{device} unmounted.")
            self.refresh_partitions()
        except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
            self.status.set_text(f"Could not unmount {device}: {error}")

if __name__ == "__main__":
    raise SystemExit(RecoveryCenter().run())
