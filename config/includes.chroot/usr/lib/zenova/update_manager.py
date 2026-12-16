#!/usr/bin/python3
"""Zenova graphical updater. APT verifies repository signatures before updates."""
from __future__ import annotations

import subprocess
import threading

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk


def upgrade_lines(output: str) -> list[str]:
    return [line for line in output.splitlines() if line.startswith("Inst ")]


def package_names(lines: list[str]) -> list[str]:
    return sorted({line.split()[1] for line in lines if len(line.split()) > 1})


def pinned_package_specs(lines: list[str]) -> list[str]:
    """Convert reviewed APT Inst lines to exact package=version requests."""
    specs = set()
    for line in lines:
        fields = line.split()
        if len(fields) < 4 or not fields[3].startswith("("):
            raise ValueError("APT returned an upgrade line that could not be safely pinned: " + line)
        version = fields[3][1:].rstrip(")")
        if not version or any(char.isspace() for char in version):
            raise ValueError("APT returned an invalid target version: " + line)
        specs.add(f"{fields[1]}={version}")
    return sorted(specs)


class ZenovaUpdater(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="name.zenova.Updater")
        self.pending = []
        self.reviewed_plan = []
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
        intro = Gtk.Label(label="Check configured Debian and Zenova APT repositories. Updates are never installed until you review the package list and approve installation.")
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
            refresh = subprocess.run(
                ["pkexec", "apt-get", "update"], text=True, capture_output=True,
                timeout=900, check=False,
            )
            if refresh.returncode:
                detail = (refresh.stdout + "\n" + refresh.stderr)[-7000:]
                GLib.idle_add(self._finish, "Could not refresh repositories. No updates were installed.", detail, [])
                return
            sim = subprocess.run(
                ["apt-get", "-s", "upgrade"], text=True, capture_output=True,
                timeout=180, check=False,
            )
            if sim.returncode:
                GLib.idle_add(self._finish, "APT could not produce a safe upgrade plan.", sim.stderr[-7000:], [])
                return
            lines = upgrade_lines(sim.stdout)
            packages = package_names(lines)
            summary = "\n".join(lines) if lines else "Your system is up to date."
            status = f"{len(packages)} package update(s) available." if packages else "Your system is up to date."
            GLib.idle_add(self._finish, status, summary, packages, lines)
        except (OSError, subprocess.TimeoutExpired) as exc:
            GLib.idle_add(self._finish, "Update check failed.", str(exc), [])

    def _finish(self, status, output, packages, plan_lines=None):
        self.status.set_text(status)
        self.show_text(output)
        self.pending = list(packages)
        self.reviewed_plan = list(plan_lines or [])
        self.busy = False
        self.check_button.set_sensitive(True)
        self.install_button.set_sensitive(bool(self.pending))
        return GLib.SOURCE_REMOVE

    def install_updates(self, *_):
        if not self.pending or self.busy:
            return
        approved_packages = list(self.pending)
        approved_plan = list(self.reviewed_plan)
        self.status.set_text("Requesting administrator approval to install the reviewed package list…")
        self.run_worker(lambda: self._install_worker(approved_packages, approved_plan))

    def _install_worker(self, approved_packages, approved_plan):
        try:
            # Recompute immediately before elevation and compare exact APT plan lines.
            sim = subprocess.run(
                ["apt-get", "-s", "upgrade"], text=True, capture_output=True,
                timeout=180, check=False,
            )
            current_plan = upgrade_lines(sim.stdout)
            current_packages = package_names(current_plan)
            if sim.returncode or current_plan != approved_plan:
                detail = "\n".join(current_plan) if current_plan else sim.stderr[-7000:]
                GLib.idle_add(
                    self._finish,
                    "The update plan changed. Review the refreshed list before installing.",
                    detail, current_packages, current_plan,
                )
                return
            if current_packages != approved_packages:
                GLib.idle_add(self._finish, "The reviewed package set changed. Check updates again.", "\n".join(current_plan), current_packages, current_plan)
                return
            specs = pinned_package_specs(approved_plan)
            if not specs:
                GLib.idle_add(self._finish, "No reviewed package updates remain.", "No packages were changed.", [])
                return
            result = subprocess.run(
                ["pkexec", "apt-get", "--no-remove", "--only-upgrade",
                 "--no-install-recommends", "install", "-y", "--", *specs],
                text=True, capture_output=True, timeout=3600, check=False,
            )
            detail = (result.stdout + "\n" + result.stderr)[-9000:]
            status = (
                "Updates installed successfully. Restart if requested."
                if result.returncode == 0
                else "Update installation failed. Review the output below."
            )
            GLib.idle_add(self._finish, status, detail, [])
        except (OSError, subprocess.TimeoutExpired, ValueError) as exc:
            GLib.idle_add(self._finish, "Update installation failed safely.", str(exc), [])


if __name__ == "__main__":
    raise SystemExit(ZenovaUpdater().run())
