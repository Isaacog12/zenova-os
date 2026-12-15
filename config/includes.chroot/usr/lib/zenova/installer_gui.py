#!/usr/bin/python3
"""Zenova graphical installer preview. This build performs no disk writes."""
import json
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk
from storage import StorageError, inspect_disks, make_plan


class InstallerPreview(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="name.zenova.Installer")
        self.disks = []
        self.disk_select = None
        self.mode_select = None
        self.output = None
        self.status = None

    def do_activate(self):
        window = Gtk.ApplicationWindow(application=self, title="Zenova Storage Plan Preview")
        window.set_default_size(780, 620)
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        root.set_margin_top(22); root.set_margin_bottom(22)
        root.set_margin_start(24); root.set_margin_end(24)
        title = Gtk.Label(label="Storage Plan Preview")
        title.add_css_class("title-1"); title.set_xalign(0)
        root.append(title)
        intro = Gtk.Label(label="Inspect detected disks and preview a plan without making any changes. Use Install Zenova for the guided installer.")
        intro.set_wrap(True); intro.set_xalign(0)
        root.append(intro)

        root.append(Gtk.Label(label="Target disk", xalign=0))
        self.disk_select = Gtk.DropDown.new_from_strings(["Refresh disks to begin"])
        root.append(self.disk_select)
        refresh = Gtk.Button(label="Refresh disks")
        refresh.set_halign(Gtk.Align.START)
        refresh.connect("clicked", self.refresh_disks)
        root.append(refresh)

        root.append(Gtk.Label(label="Installation mode", xalign=0))
        self.mode_select = Gtk.DropDown.new_from_strings([
            "Dual boot / alongside (preview only)",
            "Erase disk (preview only)",
            "Manual partitioning (preview only)",
        ])
        root.append(self.mode_select)

        preview = Gtk.Button(label="Preview installation plan")
        preview.add_css_class("suggested-action")
        preview.set_halign(Gtk.Align.START)
        preview.connect("clicked", self.preview_plan)
        root.append(preview)

        self.status = Gtk.Label(label="No disk has been selected.")
        self.status.set_xalign(0); self.status.set_wrap(True)
        root.append(self.status)

        self.output = Gtk.TextView(editable=False, monospace=True, wrap_mode=Gtk.WrapMode.WORD_CHAR)
        self.output.set_vexpand(True)
        scroller = Gtk.ScrolledWindow()
        scroller.set_vexpand(True); scroller.set_child(self.output)
        root.append(scroller)

        warning = Gtk.Label(label="INSTALLATION IS DISABLED IN THIS BUILD. No partitioning, formatting, encryption or bootloader changes will be performed.")
        warning.set_wrap(True); warning.set_xalign(0)
        warning.add_css_class("error")
        root.append(warning)
        window.set_child(root)
        window.present()
        self.refresh_disks()

    def set_output(self, value):
        self.output.get_buffer().set_text(value)

    def refresh_disks(self, *_):
        try:
            self.disks = inspect_disks()
            names = [f"{d.path} — {d.model or 'Unknown model'} — {d.size_bytes / 1024**3:.1f} GiB" for d in self.disks]
            self.disk_select.set_model(Gtk.StringList.new(names or ["No disks detected"]))
            self.status.set_text(f"Detected {len(self.disks)} whole disk(s). Verify model and capacity before previewing.")
            self.set_output("")
        except (StorageError, OSError) as exc:
            self.disks = []
            self.disk_select.set_model(Gtk.StringList.new(["Disk discovery failed"]))
            self.status.set_text(str(exc))

    def preview_plan(self, *_):
        index = self.disk_select.get_selected()
        if index >= len(self.disks):
            self.status.set_text("Select a detected disk first.")
            return
        selected_mode = self.mode_select.get_selected()
        mode = ["alongside", "erase", "manual"][selected_mode]
        try:
            plan = make_plan(self.disks[index], mode, confirm_erase=(mode == "erase"))
            self.set_output(json.dumps(plan, indent=2))
            self.status.set_text("Preview generated. This plan is NOT executable; no disk changes were made.")
        except (StorageError, ValueError) as exc:
            self.status.set_text(str(exc))
            self.set_output("")


if __name__ == "__main__":
    raise SystemExit(InstallerPreview().run())
