#!/usr/bin/python3
"""Zenova graphical updater. APT verifies repository signatures before updates."""
from __future__ import annotations
import subprocess
import threading
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk

class ZenovaUpdater(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="name.zenova.Updater")
        self.pending = []
        self.busy = False

    def do_activate(self):
        if getattr(self, "window", None):
            self.window.present()
            return
        self.window = Gtk.ApplicationWindow(application=self, title="Zenova Update Manager")
        self.window.set_default_size(720, 520)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.set_margin_top(24); box.set_margin_bottom(24)
        box.set_margin_start(24); box.set_margin_end(24)
        title = Gtk.Label(label="Zenova Software Updates")
        title.add_css_class("title-1"); title.set_xalign(0)
        box.append(title)
        intro = Gtk.Label(label="Check your configured Debian and Zenova APT repositories. Updates are never installed until you review the package list and approve installation.")
        intro.set_wrap(True); intro.set_xalign(0)
        box.append(intro)
        self.status = Gtk.Label(label="Ready to check for updates.")
        self.status.set_xalign(0); self.status.set_wrap(True)
        box.append(self.status)
        self.view = Gtk.TextView(editable=False, cursor_visible=False, monospace=True, wrap_mode=Gtk.WrapMode.WORD_CHAR)
        scroll = Gtk.ScrolledWindow(); scroll.set_vexpand(True); scroll.set_child(self.view)
        box.append(scroll)
        actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.check_button = Gtk.Button(label="Check for updates")
        self.check_button.connect("clicked", self.check_updates)
        actions.append(self.check_button)
        self.install_button = Gtk.Button(label="Install reviewed updates")
        self.install_button.add_css_class("suggested-action")
        self.install_button.set_sensitive(False)
        self.install_button.connect("clicked", self.install_updates)
        actions.append(self.install_button)
        box.append(actions)
        note = Gtk.Label(label="Installation requires administrator authentication. Updates that require removing packages are blocked.")
        note.set_wrap(True); note.set_xalign(0)
        box.append(note)
        self.window.set_child(box); self.window.present()
        self.check_updates()

    def show_text(self, value):
        self.view.get_buffer().set_text(value)

    def run_worker(self, fn):
        if self.busy:
            return
        self.busy = True
        self.check_button.set_sensitive(False)
        self.install_button.set_sensitive(False)
        threading.Thread(target=fn, daemon=True).start()

    def check_updates(self, *_):
        self.status.set_text("Refreshing signed APT metadata…")
        self.run_worker(self._check_worker)

    def _check_worker(self):
        try:
            refresh = subprocess.run(["pkexec", "apt-get", "update"], text=True,
                                     capture_output=True, timeout=900, check=False)
            if refresh.returncode:
                detail = (refresh.stdout + "\n" + refresh.stderr)[-7000:]
                GLib.idle_add(self._finish, "Could not refresh repositories. No updates were installed.", detail, [])
                return
            sim = subprocess.run(["apt-get", "-s", "upgrade"], text=True,
                                 capture_output=True, timeout=180, check=False)
            if sim.returncode:
                GLib.idle_add(self._finish, "APT could not produce a safe upgrade plan.", sim.stderr[-7000:], [])
                return
            lines = [line for line in sim.stdout.splitlines() if line.startswith("Inst ")]
            packages = sorted({line.split()[1] for line in lines if len(line.split()) > 1})
            summary = "\n".join(lines) if lines else "Your system is up to date."
            GLib.idle_add(self._finish,
                          f"{len(packages)} package update(s) available." if packages else "Your system is up to date.",
                          summary, packages)
        except (OSError, subprocess.TimeoutExpired) as exc:
            GLib.idle_add(self._finish, "Update check failed.", str(exc), [])

    def _finish(self, status, output, packages):
        self.status.set_text(status); self.show_text(output)
        self.pending = list(packages); self.busy = False
        self.check_button.set_sensitive(True)
        self.install_button.set_sensitive(bool(self.pending))
        return GLib.SOURCE_REMOVE

    def install_updates(self, *_):
        if not self.pending or self.busy:
            return
        approved = list(self.pending)
        self.status.set_text("Requesting administrator approval to install the reviewed package list…")
        self.run_worker(lambda: self._install_worker(approved))

    def _install_worker(self, approved):
        try:
            # Recompute immediately before elevation. If the plan changed, require review again.
            sim = subprocess.run(["apt-get", "-s", "upgrade"], text=True,
                                 capture_output=True, timeout=180, check=False)
            current = sorted({line.split()[1] for line in sim.stdout.splitlines()
                              if line.startswith("Inst ") and len(line.split()) > 1})
            if sim.returncode or current != approved:
                GLib.idle_add(self._finish, "The update plan changed. Review the new list before installing.",
                              "\n".join(current) if current else sim.stderr[-7000:], current)
                return
            result = subprocess.run(
                ["pkexec", "apt-get", "--no-remove", "--only-upgrade", "install",
                 "-y", "--", *approved],
                text=True, capture_output=True, timeout=3600, check=False)
            detail = (result.stdout + "\n" + result.stderr)[-9000:]
            GLib.idle_add(self._finish,
                          "Updates installed successfully. Restart if requested." if result.returncode == 0
                          else "Update installation failed. Review the output below.",
                          detail, [])
        except (OSError, subprocess.TimeoutExpired) as exc:
            GLib.idle_add(self._finish, "Update installation failed.", str(exc), [])

if __name__ == "__main__":
    raise SystemExit(ZenovaUpdater().run())
