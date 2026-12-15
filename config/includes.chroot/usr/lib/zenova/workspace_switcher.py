#!/usr/bin/python3
"""Compact visual switcher for Zenova labwc workspaces."""
from __future__ import annotations
import shutil
import subprocess
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

WORKSPACES = [("Home", "1"), ("Work", "2"), ("Play", "3"), ("Focus", "4")]

class WorkspaceSwitcher(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="name.zenova.WorkspaceSwitcher")

    def do_activate(self):
        window = Gtk.ApplicationWindow(application=self, title="Zenova Spaces")
        window.set_default_size(520, 180)
        window.set_resizable(False)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        for prop in ("margin_top", "margin_bottom", "margin_start", "margin_end"):
            getattr(box, "set_" + prop)(18)
        heading = Gtk.Label(label="Your Workspaces")
        heading.add_css_class("title-2")
        box.append(heading)
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        for name, number in WORKSPACES:
            button = Gtk.Button(label="▦  " + name)
            button.set_hexpand(True)
            button.set_size_request(100, 72)
            button.connect("clicked", self.switch_to, number, window)
            row.append(button)
        box.append(row)
        hint = Gtk.Label(label="Choose a space · Super + 1–4 also switches instantly")
        hint.add_css_class("dim-label")
        box.append(hint)
        window.set_child(box)
        window.present()

    def switch_to(self, _button, number, window):
        if not shutil.which("wtype"):
            return
        try:
            subprocess.run(["wtype", "-M", "logo", "-P", number, "-p", number, "-m", "logo"],
                           check=False, timeout=2, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except (OSError, subprocess.TimeoutExpired):
            pass
        window.close()

if __name__ == "__main__":
    raise SystemExit(WorkspaceSwitcher().run())
