#!/usr/bin/python3
"""Zenova Backup and Recovery launcher for personal backups and live recovery."""
import shutil
import subprocess
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

class BackupRecovery(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="name.zenova.BackupRecovery")
        self.window = None
        self.status = None

    def do_activate(self):
        if self.window:
            self.window.present()
            return
        self.window = Gtk.ApplicationWindow(application=self, title="Zenova Backup and Recovery")
        self.window.set_default_size(620, 460)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        box.set_margin_top(28); box.set_margin_bottom(26)
        box.set_margin_start(28); box.set_margin_end(28)
        title = Gtk.Label(label="Backup and Recovery")
        title.add_css_class("title-1"); title.set_xalign(0)
        box.append(title)
        intro = Gtk.Label(label="Protect your personal files with scheduled, encrypted backups. The recovery centre can browse supported data partitions read-only from a live session.")
        intro.set_wrap(True); intro.set_xalign(0)
        box.append(intro)
        backup = Gtk.Button(label="Open Backup")
        backup.add_css_class("suggested-action"); backup.set_halign(Gtk.Align.START)
        backup.connect("clicked", self.open_backup)
        box.append(backup)
        recovery = Gtk.Button(label="Open Recovery Center")
        recovery.set_halign(Gtk.Align.START)
        recovery.connect("clicked", self.open_recovery)
        box.append(recovery)
        warning = Gtk.Label(label="Backups must be stored on a separate disk or trusted remote destination. A backup is not verified until a restore test succeeds. Recovery Center currently mounts supported data filesystems read-only; it does not repair disks or restore a complete system image.")
        warning.set_wrap(True); warning.set_xalign(0)
        warning.add_css_class("warning")
        box.append(warning)
        self.status = Gtk.Label(label="Keep your recovery key and backup credentials somewhere safe.")
        self.status.set_wrap(True); self.status.set_xalign(0)
        box.append(self.status)
        self.window.set_child(box)
        self.window.present()

    def open_backup(self, *_):
        if shutil.which("deja-dup"):
            subprocess.Popen(["deja-dup"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        else:
            self.status.set_text("The backup application is not installed in this image.")

    def open_recovery(self, *_):
        subprocess.Popen(["python3", "/usr/lib/zenova/recovery_center.py"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)

if __name__ == "__main__":
    raise SystemExit(BackupRecovery().run())
