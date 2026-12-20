#!/usr/bin/python3
"""Zenova graphical updater. APT verifies repository signatures before updates."""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import tempfile
import threading
import urllib.request

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk


ZENOVA_RELEASE_API = "https://api.github.com/repos/Isaacog12/zenova-os/releases/tags/zenova-dock-update"
ZENOVA_RELEASE_PREFIX = "https://github.com/Isaacog12/zenova-os/releases/download/zenova-dock-update/"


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
        self.zenova_update = None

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
        self.zenova_check_button = Gtk.Button(label="Check Zenova updates")
        self.zenova_check_button.connect("clicked", self.check_zenova_updates)
        actions.append(self.zenova_check_button)
        self.zenova_install_button = Gtk.Button(label="Install Zenova component update")
        self.zenova_install_button.add_css_class("suggested-action")
        self.zenova_install_button.set_sensitive(False)
        self.zenova_install_button.connect("clicked", self.install_zenova_update)
        actions.append(self.zenova_install_button)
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
        self.zenova_check_button.set_sensitive(False)
        self.zenova_install_button.set_sensitive(False)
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
        self.zenova_check_button.set_sensitive(True)
        self.zenova_install_button.set_sensitive(bool(self.zenova_update))
        return GLib.SOURCE_REMOVE

    def check_zenova_updates(self, *_):
        self.status.set_text("Checking the official Zenova component release…")
        self.run_worker(self._check_zenova_worker)

    def _check_zenova_worker(self):
        try:
            request = urllib.request.Request(
                ZENOVA_RELEASE_API,
                headers={"Accept": "application/vnd.github+json", "User-Agent": "Zenova-Update-Manager"},
            )
            with urllib.request.urlopen(request, timeout=30) as response:
                release = json.loads(response.read(1_000_000).decode("utf-8"))
            if release.get("tag_name") != "zenova-dock-update" or not release.get("prerelease"):
                raise ValueError("The Zenova dock release metadata is not the expected prerelease.")
            candidates = []
            for item in release.get("assets", []):
                match = re.fullmatch(r"zenova-dock-performance_([0-9][A-Za-z0-9.+:~_-]*)_all\\.deb", item.get("name", ""))
                if match:
                    candidates.append((match.group(1), item))
            if not candidates:
                raise ValueError("The published Zenova dock package is not available yet.")
            version_result = subprocess.run(
                ["dpkg-query", "-W", "-f=" + "$" + "{Version}", "zenova-dock-performance"],
                text=True, capture_output=True, timeout=15, check=False,
            )
            installed = version_result.stdout.strip() if version_result.returncode == 0 else "0"
            target, asset = candidates[0]
            for candidate_version, candidate_asset in candidates[1:]:
                newer_candidate = subprocess.run(
                    ["dpkg", "--compare-versions", candidate_version, "gt", target],
                    check=False, timeout=15,
                ).returncode == 0
                if newer_candidate:
                    target, asset = candidate_version, candidate_asset
            digest = asset.get("digest", "")
            url = asset.get("browser_download_url", "")
            if not digest.startswith("sha256:") or not url.startswith(ZENOVA_RELEASE_PREFIX):
                raise ValueError("The release is missing a trusted SHA-256 digest or has an unexpected download URL.")
            newer = subprocess.run(
                ["dpkg", "--compare-versions", target, "gt", installed],
                check=False, timeout=15,
            ).returncode == 0
            if newer:
                update = {"url": url, "digest": digest.split(":", 1)[1], "version": target}
                GLib.idle_add(
                    self._finish_zenova,
                    f"Zenova dock update {target} is available (installed: {installed}).",
                    "A verified dock performance package is ready. Review and install it with administrator approval.",
                    update,
                )
            else:
                GLib.idle_add(
                    self._finish_zenova,
                    f"Zenova dock component is up to date ({installed}).",
                    "No Zenova dock component update is required.",
                    None,
                )
        except (OSError, ValueError, json.JSONDecodeError, subprocess.TimeoutExpired) as exc:
            GLib.idle_add(
                self._finish_zenova,
                "Could not check Zenova component updates.",
                str(exc),
                None,
            )

    def _finish_zenova(self, status, output, update):
        self.status.set_text(status)
        self.show_text(output)
        self.zenova_update = update
        self.busy = False
        self.check_button.set_sensitive(True)
        self.install_button.set_sensitive(bool(self.pending))
        self.zenova_check_button.set_sensitive(True)
        self.zenova_install_button.set_sensitive(bool(update))
        return GLib.SOURCE_REMOVE

    def install_zenova_update(self, *_):
        if not self.zenova_update or self.busy:
            return
        update = dict(self.zenova_update)
        self.status.set_text("Downloading and verifying the Zenova dock update…")
        self.run_worker(lambda: self._install_zenova_worker(update))

    def _install_zenova_worker(self, update):
        package_path = None
        try:
            request = urllib.request.Request(
                update["url"], headers={"User-Agent": "Zenova-Update-Manager"},
            )
            with urllib.request.urlopen(request, timeout=60) as response:
                payload = response.read(20 * 1024 * 1024 + 1)
            if len(payload) > 20 * 1024 * 1024:
                raise ValueError("The Zenova component package exceeds the 20 MiB safety limit.")
            actual = hashlib.sha256(payload).hexdigest()
            if actual != update["digest"]:
                raise ValueError("The downloaded package failed SHA-256 verification; it was not installed.")
            with tempfile.NamedTemporaryFile(prefix="zenova-dock-", suffix=".deb", delete=False) as package:
                package.write(payload)
                package_path = package.name
            result = subprocess.run(
                ["pkexec", "apt-get", "install", "-y", "--no-remove",
                 "--no-install-recommends", package_path],
                text=True, capture_output=True, timeout=900, check=False,
            )
            detail = (result.stdout + "\n" + result.stderr)[-9000:]
            status = (
                f"Zenova dock update {update['version']} installed. Log out and back in to reload GNOME Shell."
                if result.returncode == 0
                else "Zenova dock update installation failed. Review the output below."
            )
            GLib.idle_add(self._finish_zenova, status, detail, None if result.returncode == 0 else update)
        except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
            GLib.idle_add(self._finish_zenova, "Zenova dock update failed safely.", str(exc), update)
        finally:
            if package_path and os.path.exists(package_path):
                os.unlink(package_path)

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
