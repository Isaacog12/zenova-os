#!/usr/bin/env python3
"""Zenova guided disk picker. Runs as the live user; privileged writes use pkexec."""
from __future__ import annotations

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gio, GLib
import subprocess
import sys

sys.path.insert(0, "/usr/local/lib/zenova")
from zenova_storage import StorageError, inspect_disks, MIN_ROOT_BYTES


def gib(value):
    return f"{value / 1024**3:.1f} GB"


class DiskPicker(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="name.zenova.Installer")
        self.disks = []
        self.selected = None

    def do_activate(self):
        self.window = Gtk.ApplicationWindow(application=self, title="Install Zenova")
        self.window.set_default_size(920, 680)
        self.window.set_resizable(True)
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        outer.set_margin_top(28); outer.set_margin_bottom(24)
        outer.set_margin_start(30); outer.set_margin_end(30)
        self.window.set_child(outer)

        heading = Gtk.Label(label="Choose where Zenova should be installed")
        heading.add_css_class("title-1")
        heading.set_xalign(0)
        outer.append(heading)
        intro = Gtk.Label(label="Select a disk, then tap one Free space area. Zenova will create and format a new system partition only in that area. Existing partitions and your EFI boot files will be preserved.")
        intro.set_wrap(True); intro.set_xalign(0); intro.add_css_class("dim-label")
        outer.append(intro)

        scroller = Gtk.ScrolledWindow()
        scroller.set_vexpand(True)
        self.disk_list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        scroller.set_child(self.disk_list)
        outer.append(scroller)

        self.selection_label = Gtk.Label(label="No free-space area selected")
        self.selection_label.set_xalign(0)
        self.selection_label.set_wrap(True)
        outer.append(self.selection_label)

        buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        buttons.set_halign(Gtk.Align.END)
        outer.append(buttons)
        advanced = Gtk.Button(label="Advanced partitioning")
        advanced.add_css_class("flat")
        advanced.connect("clicked", self.open_advanced)
        buttons.append(advanced)
        refresh = Gtk.Button(label="Refresh disks")
        refresh.connect("clicked", lambda *_: self.refresh())
        buttons.append(refresh)
        self.install_button = Gtk.Button(label="Continue")
        self.install_button.add_css_class("suggested-action")
        self.install_button.set_sensitive(False)
        self.install_button.connect("clicked", self.confirm)
        buttons.append(self.install_button)

        self.refresh()
        self.window.present()

    def refresh(self):
        self.selected = None
        self.install_button.set_sensitive(False)
        self.selection_label.set_text("No free-space area selected")
        while child := self.disk_list.get_first_child():
            self.disk_list.remove(child)
        try:
            self.disks = inspect_disks()
        except (StorageError, OSError) as exc:
            self.message("Unable to inspect disks", str(exc))
            return
        if not self.disks:
            self.disk_list.append(Gtk.Label(label="No installable disks were detected."))
            return
        for disk in self.disks:
            self.add_disk(disk)

    def add_disk(self, disk):
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        card.add_css_class("card")
        title = Gtk.Label(label=f"{disk['name']} — {disk['model'] or 'Disk'} — {gib(disk['size_bytes'])}")
        title.set_xalign(0); title.add_css_class("heading")
        card.append(title)

        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
        bar.set_size_request(-1, 42)
        card.append(bar)
        segments = [(p["start"], p["start"] + max(1, p["size"] // disk["sector_size"]) - 1, p, False)
                    for p in disk["partitions"]]
        segments += [(f["start"], f["end"], f, True) for f in disk["free"]]
        segments.sort(key=lambda x: x[0])
        for start, end, item, is_free in segments:
            size = max(1, end - start + 1) * 512
            fraction = size / max(1, disk["size_bytes"])
            width = max(34, int(700 * fraction))
            if is_free:
                button = Gtk.Button(label=f"Free space\n{gib(item['size_bytes'])}")
                button.set_size_request(width, 42)
                button.set_tooltip_text("Select this unallocated area")
                button.connect("clicked", self.select_extent, disk, item)
                button.add_css_class("suggested-action")
                unsupported = (disk["read_only"] or disk["table"].lower() != "gpt"
                               or not disk["efi"] or disk.get("efi_count") != 1
                               or any(p["mountpoints"] for p in disk["partitions"]))
                if unsupported:
                    button.set_sensitive(False)
                    button.set_tooltip_text("Use Advanced or choose a different disk")
                elif item["size_bytes"] < MIN_ROOT_BYTES:
                    button.set_sensitive(False)
                    button.set_tooltip_text("At least 20 GB is required")
                bar.append(button)
            else:
                label = item.get("fstype") or "Partition"
                if item.get("parttype") == "c12a7328-f81f-11d2-ba4b-00a0c93ec93b":
                    label = "EFI (preserved)"
                part = Gtk.Label(label=f"{label}\n{gib(item['size'])}")
                part.set_size_request(width, 42)
                part.add_css_class("card")
                bar.append(part)
        if disk["read_only"]:
            warning = Gtk.Label(label="This disk is read-only.")
            warning.add_css_class("error")
            card.append(warning)
        elif disk["table"].lower() != "gpt" or not disk["efi"]:
            warning = Gtk.Label(label="Automatic install needs GPT and an existing FAT EFI System Partition. Use Advanced.")
            warning.set_wrap(True); warning.add_css_class("warning")
            card.append(warning)
        elif any(p["mountpoints"] for p in disk["partitions"]):
            warning = Gtk.Label(label="This disk has mounted partitions. Choose another disk or unmount it first.")
            warning.set_wrap(True); warning.add_css_class("warning")
            card.append(warning)
        self.disk_list.append(card)

    def select_extent(self, button, disk, extent):
        if disk["read_only"] or disk["table"].lower() != "gpt" or not disk["efi"]:
            self.message("Automatic installation unavailable",
                         "This disk needs GPT and an existing FAT EFI System Partition. Use Advanced partitioning.")
            return
        if any(p["mountpoints"] for p in disk["partitions"]):
            self.message("Disk is in use", "One or more partitions on this disk are mounted. Choose another disk.")
            return
        self.selected = (disk, extent)
        self.selection_label.set_text(
            f"Selected: {disk['path']} — {gib(extent['size_bytes'])} of unallocated space. "
            f"Existing EFI partition {disk['efi']['path']} will be mounted at /boot/efi and will NOT be formatted."
        )
        self.install_button.set_sensitive(True)

    def confirm(self, *_):
        if not self.selected:
            return
        disk, extent = self.selected
        esp = disk["efi"]
        dialog = Gtk.MessageDialog(
            transient_for=self.window, modal=True, message_type=Gtk.MessageType.WARNING,
            buttons=Gtk.ButtonsType.CANCEL,
            text="Confirm Zenova installation",
        )
        dialog.set_secondary_text(
            f"Zenova will create one new ext4 system partition in {gib(extent['size_bytes'])} "
            f"of currently unallocated space on {disk['path']}.\n\n"
            f"Existing EFI partition {esp['path']} will only be mounted at /boot/efi. "
            "It will NOT be formatted, resized or replaced. Existing partitions will not be modified.\n\n"
            "Continue with this disk?"
        )
        dialog.add_button("Create Zenova partition", Gtk.ResponseType.ACCEPT)
        dialog.connect("response", self.prepare, disk, extent)
        dialog.present()

    def prepare(self, dialog, response, disk, extent):
        dialog.destroy()
        if response != Gtk.ResponseType.ACCEPT:
            return
        self.install_button.set_sensitive(False)
        try:
            result = subprocess.run(
                ["pkexec", "/usr/local/sbin/zenova-partition-prepare",
                 disk["path"], str(extent["start"]), str(extent["end"])],
                check=False, text=True, capture_output=True, timeout=240,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            self.message("Disk preparation failed", str(exc))
            self.install_button.set_sensitive(True)
            return
        if result.returncode != 0:
            self.message("Disk preparation stopped safely",
                         (result.stderr or result.stdout or "No details were returned.").strip())
            self.install_button.set_sensitive(True)
            self.refresh()
            return
        self.message("Disk prepared",
                     "The new Zenova system partition was created in the selected free space. "
                     "The existing EFI partition was preserved. Calamares will now configure your installation.")
        subprocess.Popen(["pkexec", "/usr/bin/calamares"])

    def open_advanced(self, *_):
        subprocess.Popen(["pkexec", "/usr/bin/calamares", "-c", "/etc/calamares-advanced"])

    def message(self, title, detail):
        dialog = Gtk.MessageDialog(transient_for=self.window, modal=True,
                                   message_type=Gtk.MessageType.INFO,
                                   buttons=Gtk.ButtonsType.OK, text=title)
        dialog.set_secondary_text(detail)
        dialog.connect("response", lambda d, _r: d.destroy())
        dialog.present()


if __name__ == "__main__":
    app = DiskPicker()
    raise SystemExit(app.run(None))
