#!/usr/bin/python3
"""Zenova update manager: check signed APT repositories, install only on consent."""
from __future__ import annotations

import subprocess
import threading
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk


class UpdateManager(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="name.zenova.UpdateManager")
        self.window = None
        self.status = None
        self.output = None
        self.install_button = None
        self.reviewed_updates = []
        self.reviewed_packages = []

    def do_activate(self):
        if self.window:
            self.window.present()
            return
        self.window = Gtk.ApplicationWindow(application=self, title="Zenova Software Updates")
        self.window.set_default_size(680, 520)
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        root.set_margin_top(24); root.set_margin_bottom(22)
        root.set_margin_start(26); root.set_margin_end(26)
        title = Gtk.Label(label="Software Updates")
        title.add_css_class("title-1"); title.set_xalign(0)
        root.append(title)
        intro = Gtk.Label(label="Zenova checks your configured, signature-verified Debian repositories. Nothing is installed until you choose Install.")
        intro.set_wrap(True); intro.set_xalign(0)
        root.append(intro)
        self.status = Gtk.Label(label="Ready to check for updates.")
        self.status.set_xalign(0); self.status.set_wrap(True)
        root.append(self.status)
        self.output = Gtk.TextView(editable=False, monospace=True, wrap_mode=Gtk.WrapMode.WORD_CHAR)
        self.output.set_vexpand(True)
        scroll = Gtk.ScrolledWindow()
        scroll.set_vexpand(True); scroll.set_child(self.output)
        root.append(scroll)
        actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        check = Gtk.Button(label="Check for updates")
        check.connect("clicked", self.check_updates)
        actions.append(check)
        self.install_button = Gtk.Button(label="Install listed package updates")
        self.install_button.add_css_class("suggested-action")
        self.install_button.set_sensitive(False)
        self.install_button.connect("clicked", self.install_updates)
        actions.append(self.install_button)
        root.append(actions)
        note = Gtk.Label(label="Installing updates requires administrator authentication. Keep your laptop connected to power.")
        note.set_wrap(True); note.set_xalign(0)
        root.append(note)
        self.window.set_child(root)
        self.window.present()
        self.check_updates()

    def set_output(self, text):
        self.output.get_buffer().set_text(text)

    def check_updates(self, *_):
        self.install_button.set_sensitive(False)
        self.status.set_text("Refreshing package lists and checking repository signatures…")
        threading.Thread(target=self._check_worker, daemon=True).start()

    def _check_worker(self):
        try:
            source_file = Path("/etc/apt/sources.list.d/zenova.list")
            keyring_file = Path("/usr/share/keyrings/zenova-archive-keyring.gpg")
            try:
                source_text = source_file.read_text(encoding="utf-8")
            except OSError:
                source_text = ""
            active_source = any(
                line.strip().startswith("deb ")
                and "https://" in line
                and "signed-by=/usr/share/keyrings/zenova-archive-keyring.gpg" in line
                for line in source_text.splitlines()
            )
            if not keyring_file.is_file() or not active_source:
                GLib.idle_add(self._show_bootstrap_required)
                return
            installed = subprocess.run(
                ["dpkg-query", "-W", "-f=${Status}", "zenova-desktop"],
                text=True, capture_output=True, timeout=15, check=False,
            )
            if installed.returncode != 0 or installed.stdout.strip() != "install ok installed":
                GLib.idle_add(self._show_bootstrap_required)
                return
            update = subprocess.run(["pkexec", "apt-get", "update"], text=True, capture_output=True, timeout=900, check=False)
            if update.returncode != 0:
                detail = (update.stderr or update.stdout or "Repository refresh failed.")[-5000:]
                GLib.idle_add(self._show_check_error, detail)
                return
            result = subprocess.run(["apt-get", "-s", "upgrade"], text=True, capture_output=True, timeout=120, check=False)
            if result.returncode != 0:
                GLib.idle_add(self._show_check_error, (result.stderr or result.stdout)[-5000:])
                return
            lines = [line for line in result.stdout.splitlines() if line.startswith("Inst ")]
            GLib.idle_add(self._show_updates, lines)
        except (OSError, subprocess.TimeoutExpired) as error:
            GLib.idle_add(self._show_check_error, str(error))

    def _show_bootstrap_required(self):
        self.status.set_text("Zenova's signed update source is not configured on this installation.")
        self.set_output(
            "This installation cannot receive Zenova project updates yet. "
            "A one-time trusted-repository bootstrap is required. "
            "See docs/UPDATE-SYSTEM.md for the verified bootstrap procedure. "
            "Do not install packages from an unverified source."
        )
        self.install_button.set_sensitive(False)
        return GLib.SOURCE_REMOVE

    def _show_check_error(self, detail):
        self.status.set_text("Could not safely check updates. Review the message below.")
        self.set_output(detail)
        self.install_button.set_sensitive(False)
        return GLib.SOURCE_REMOVE

    def _show_updates(self, lines):
        self.reviewed_updates = list(lines)
        self.reviewed_packages = sorted({line.split()[1] for line in lines if len(line.split()) > 1})
        self.pending = bool(lines) and bool(self.reviewed_packages)
        if lines:
            self.status.set_text(f"{len(lines)} package update(s) are available. Review the package list before installing.")
            self.set_output("\n".join(lines))
            self.install_button.set_sensitive(True)
        else:
            self.status.set_text("Your installed packages are up to date.")
            self.set_output("No package updates are currently available.")
            self.install_button.set_sensitive(False)
        return GLib.SOURCE_REMOVE

    def install_updates(self, *_):
        if not getattr(self, "pending", False):
            return
        self.install_button.set_sensitive(False)
        self.status.set_text("Waiting for administrator authorization. Follow the system authentication prompt.")
        threading.Thread(target=self._install_worker, daemon=True).start()

    def _install_worker(self):
        try:
            # Re-check the exact plan immediately before elevation. Never silently
            # install packages that were not in the list the user reviewed.
            review = subprocess.run(["apt-get", "-s", "upgrade"], text=True,
                                    capture_output=True, timeout=120, check=False)
            if review.returncode != 0:
                GLib.idle_add(self._show_check_error,
                              (review.stderr or review.stdout)[-5000:])
                return
            current = [line for line in review.stdout.splitlines()
                       if line.startswith("Inst ")]
            if current != self.reviewed_updates:
                GLib.idle_add(self._show_updates, current)
                GLib.idle_add(self._show_plan_changed)
                return
            if not self.reviewed_packages:
                GLib.idle_add(self._show_check_error, "No reviewed package names were available; no changes were installed.")
                return
            # Install only package names shown in the reviewed plan. --only-upgrade
            # prevents silently adding new packages, and --no-remove blocks a
            # transaction that would remove installed packages.
            result = subprocess.run(
                ["pkexec", "apt-get", "--no-remove", "--only-upgrade", "install",
                 "--no-install-recommends", "-y", "--", *self.reviewed_packages],
                text=True, capture_output=True, timeout=3600, check=False)
            detail = (result.stdout + "\n" + result.stderr)[-8000:]
            GLib.idle_add(self._show_install_result, result.returncode, detail)
        except (OSError, subprocess.TimeoutExpired) as error:
            GLib.idle_add(self._show_install_result, 1, str(error))

    def _show_plan_changed(self):
        self.status.set_text("The available update plan changed. Review the refreshed list and click Install again to approve it.")
        return GLib.SOURCE_REMOVE

    def _show_install_result(self, code, detail):
        self.set_output(detail)
        if code == 0:
            self.status.set_text("Update process completed. Restart if the system asks you to.")
        else:
            self.status.set_text("Updates did not complete. Review the output; your system may need another check.")
        self.install_button.set_sensitive(False)
        self.pending = False
        return GLib.SOURCE_REMOVE


if __name__ == "__main__":
    raise SystemExit(UpdateManager().run())
