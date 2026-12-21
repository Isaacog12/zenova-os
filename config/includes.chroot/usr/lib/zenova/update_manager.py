#!/usr/bin/python3
"""Zenova Update Manager: review and selectively install OS and desktop updates."""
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

from update_core import fetch_release_json, is_newer_version, verify_sha256

ZENOVA_RELEASE_REPOS = ("Isaacog12/zenova-os", "Tifebot/zenova-os")
ZENOVA_COMPONENT_ASSET = re.compile(r"zenova-dock-performance_([0-9][A-Za-z0-9.+:~_-]*)_all\.deb")


def find_component_release():
    """Find the newest verified component package across the known publisher repos."""
    candidates = []
    errors = []
    for repository in ZENOVA_RELEASE_REPOS:
        api = f"https://api.github.com/repos/{repository}/releases?per_page=30"
        request = urllib.request.Request(
            api,
            headers={"Accept": "application/vnd.github+json", "User-Agent": "Zenova-Update-Manager"},
        )
        try:
            with urllib.request.urlopen(request, timeout=25) as response:
                payload = response.read(2_000_001)
            if len(payload) > 2_000_000:
                raise ValueError(f"Release metadata from {repository} exceeds the 2 MiB safety limit.")
            releases = json.loads(payload.decode("utf-8"))
            if not isinstance(releases, list):
                raise ValueError(f"GitHub returned an unexpected release list for {repository}.")
            prefix = f"https://github.com/{repository}/releases/download/"
            for release in releases:
                if not isinstance(release, dict) or release.get("draft"):
                    continue
                for asset in release.get("assets", []):
                    if not isinstance(asset, dict):
                        continue
                    match = ZENOVA_COMPONENT_ASSET.fullmatch(asset.get("name", ""))
                    digest = asset.get("digest", "")
                    url = asset.get("browser_download_url", "")
                    if match and digest.startswith("sha256:") and url.startswith(prefix):
                        candidates.append((match.group(1), release, asset, repository))
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            errors.append(f"{repository}: {exc}")
    if not candidates:
        detail = "; ".join(errors) if errors else "No published release contains a SHA-256-verifiable zenova-dock-performance .deb asset."
        raise RuntimeError(detail)
    newest = candidates[0]
    for candidate in candidates[1:]:
        if is_newer_version(candidate[0], newest[0]):
            newest = candidate
    return newest


def parse_upgrade_lines(output: str) -> list[dict]:
    updates = []
    for line in output.splitlines():
        if not line.startswith("Inst "):
            continue
        match = re.match(r"^Inst\s+(\S+)(?:\s+\[([^]]+)\])?\s+\((\S+)", line)
        if not match:
            continue
        updates.append({
            "name": match.group(1),
            "installed": match.group(2) or "unknown",
            "version": match.group(3),
            "raw": line,
            "kind": "apt",
        })
    return updates


def pinned_specs(updates: list[dict]) -> list[str]:
    specs = []
    for update in updates:
        name, version = update["name"], update["version"]
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9+.-]*", name):
            raise ValueError("APT returned an unsafe package name.")
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9.+:~_-]*", version):
            raise ValueError("APT returned an unsafe package version.")
        specs.append(f"{name}={version}")
    return sorted(set(specs))


class ZenovaUpdater(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="name.zenova.Updater")
        self.updates = []
        self.check_buttons = {}
        self.busy = False
        self.zenova_update = None

    def do_activate(self):
        if getattr(self, "window", None):
            self.window.present()
            return
        self.window = Gtk.ApplicationWindow(application=self, title="Zenova Update Manager")
        self.window.set_default_size(980, 700)
        self.window.set_size_request(720, 520)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        root.set_margin_top(22); root.set_margin_bottom(22)
        root.set_margin_start(24); root.set_margin_end(24)

        heading = Gtk.Label(label="Software Update")
        heading.add_css_class("title-1"); heading.set_xalign(0)
        root.append(heading)
        intro = Gtk.Label(label="Keep Zenova and its applications up to date. Review each available update, read its changes, then install only the updates you choose.")
        intro.set_wrap(True); intro.set_xalign(0)
        root.append(intro)

        self.status = Gtk.Label(label="Ready to check for updates.")
        self.status.set_xalign(0); self.status.set_wrap(True)
        self.status.add_css_class("dim-label")
        root.append(self.status)

        split = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        split.set_wide_handle(True)
        split.set_vexpand(True)

        left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        list_heading = Gtk.Label(label="AVAILABLE UPDATES")
        list_heading.add_css_class("heading"); list_heading.set_xalign(0)
        left.append(list_heading)
        self.count_label = Gtk.Label(label="Check for updates to see what's available.")
        self.count_label.set_xalign(0); self.count_label.add_css_class("dim-label")
        left.append(self.count_label)

        list_scroll = Gtk.ScrolledWindow()
        list_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        list_scroll.set_min_content_width(340)
        self.update_list = Gtk.ListBox()
        self.update_list.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.update_list.add_css_class("boxed-list")
        self.update_list.connect("row-selected", self.on_update_selected)
        list_scroll.set_child(self.update_list)
        list_scroll.set_vexpand(True)
        left.append(list_scroll)

        right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        detail_heading = Gtk.Label(label="UPDATE DETAILS")
        detail_heading.add_css_class("heading"); detail_heading.set_xalign(0)
        right.append(detail_heading)
        self.detail_title = Gtk.Label(label="Select an update")
        self.detail_title.add_css_class("title-2"); self.detail_title.set_xalign(0)
        self.detail_title.set_wrap(True)
        right.append(self.detail_title)
        self.detail_version = Gtk.Label(label="Choose an update on the left to inspect it.")
        self.detail_version.set_xalign(0); self.detail_version.set_wrap(True)
        self.detail_version.add_css_class("dim-label")
        right.append(self.detail_version)
        detail_scroll = Gtk.ScrolledWindow()
        detail_scroll.set_vexpand(True)
        self.details = Gtk.TextView(editable=False, cursor_visible=False, wrap_mode=Gtk.WrapMode.WORD_CHAR)
        self.details.set_left_margin(10); self.details.set_right_margin(10)
        detail_scroll.set_child(self.details)
        right.append(detail_scroll)

        split.set_start_child(left); split.set_end_child(right)
        split.set_resize_start_child(True); split.set_shrink_start_child(False)
        root.append(split)

        controls = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.check_button = Gtk.Button(label="Check for updates")
        self.check_button.connect("clicked", self.check_updates)
        controls.append(self.check_button)
        self.select_all_button = Gtk.Button(label="Select all")
        self.select_all_button.connect("clicked", lambda *_: self.set_all_selected(True))
        controls.append(self.select_all_button)
        self.select_none_button = Gtk.Button(label="Select none")
        self.select_none_button.connect("clicked", lambda *_: self.set_all_selected(False))
        controls.append(self.select_none_button)
        controls.append(Gtk.Box(hexpand=True))
        self.install_button = Gtk.Button(label="Download and install selected")
        self.install_button.add_css_class("suggested-action")
        self.install_button.set_sensitive(False)
        self.install_button.connect("clicked", self.install_selected)
        controls.append(self.install_button)
        root.append(controls)

        note = Gtk.Label(label="Updates are installed only after you approve them. Administrator authentication may be required. Updates that would remove packages are blocked.")
        note.set_wrap(True); note.set_xalign(0); note.add_css_class("dim-label")
        root.append(note)

        self.window.set_child(root)
        self.window.present()
        self.check_updates()

    def set_details(self, value):
        self.details.get_buffer().set_text(value)

    def set_busy(self, busy):
        self.busy = busy
        self.check_button.set_sensitive(not busy)
        self.install_button.set_sensitive(not busy and any(
            button.get_active() for button in self.check_buttons.values()
        ))

    def run_worker(self, fn):
        if self.busy:
            return
        self.set_busy(True)
        threading.Thread(target=fn, daemon=True).start()

    def check_updates(self, *_):
        self.status.set_text("Refreshing signed software repositories…")
        self.run_worker(self._check_worker)

    def _check_worker(self):
        try:
            refresh = subprocess.run(
                ["pkexec", "apt-get", "update"], text=True, capture_output=True,
                timeout=900, check=False,
            )
            if refresh.returncode:
                GLib.idle_add(self.finish_check, [], "Repository refresh failed. No updates were installed.",
                              (refresh.stdout + "\n" + refresh.stderr)[-7000:])
                return
            result = subprocess.run(
                ["apt-get", "-s", "upgrade"], text=True, capture_output=True,
                timeout=180, check=False,
            )
            if result.returncode:
                GLib.idle_add(self.finish_check, [], "APT could not calculate the available updates.", result.stderr[-7000:])
                return
            updates = parse_upgrade_lines(result.stdout)
            component_note = ""
            try:
                target, release, asset, publisher = find_component_release()
                installed_result = subprocess.run(
                    ["dpkg-query", "-W", "-f=" + "$" + "{Version}", "zenova-dock-performance"],
                    text=True, capture_output=True, timeout=15, check=False,
                )
                installed = installed_result.stdout.strip() if installed_result.returncode == 0 else "0"
                if is_newer_version(target, installed):
                    updates.append({
                        "name": "Zenova Desktop Components",
                        "installed": installed,
                        "version": target,
                        "raw": f"Zenova desktop components {installed} → {target}",
                        "kind": "zenova",
                        "url": asset["browser_download_url"],
                        "digest": asset["digest"].split(":", 1)[1],
                        "release_notes": release.get("body", "") or "No release notes were published.",
                    })
            except (OSError, ValueError, RuntimeError, json.JSONDecodeError, subprocess.TimeoutExpired) as exc:
                component_note = f"\\nZenova component release check unavailable: {exc}"
            status = f"{len(updates)} update(s) available." if updates else (
                "Update check incomplete — the Zenova component feed could not be checked." if component_note
                else "Zenova is up to date."
            )
            detail = "\\n".join(item["raw"] for item in updates) if updates else "No software updates are currently available."
            GLib.idle_add(self.finish_check, updates, status, detail + component_note)
        except (OSError, subprocess.TimeoutExpired) as exc:
            GLib.idle_add(self.finish_check, [], "Update check failed.", str(exc))

    def finish_check(self, updates, status, detail):
        self.updates = updates
        self.check_buttons = {}
        child = self.update_list.get_first_child()
        while child:
            next_child = child.get_next_sibling()
            self.update_list.remove(child)
            child = next_child
        for update in updates:
            row_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            row_box.set_margin_top(9); row_box.set_margin_bottom(9)
            row_box.set_margin_start(9); row_box.set_margin_end(9)
            check = Gtk.CheckButton()
            check.set_active(True)
            check.connect("toggled", self.on_selection_changed)
            labels = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
            labels.set_hexpand(True)
            name = Gtk.Label(label=update["name"])
            name.set_xalign(0); name.set_ellipsize(3)
            version = Gtk.Label(label=f'{update["installed"]}  →  {update["version"]}')
            version.set_xalign(0); version.add_css_class("dim-label")
            labels.append(name); labels.append(version)
            row_box.append(check); row_box.append(labels)
            row = Gtk.ListBoxRow()
            row.set_child(row_box)
            self.update_list.append(row)
            self.check_buttons[update["name"]] = check
        self.status.set_text(status)
        self.count_label.set_text(f"{len(updates)} update(s) found · selected updates will be installed")
        self.set_details(detail)
        self.detail_title.set_text("Select an update")
        self.detail_version.set_text("Choose an update on the left to inspect its description and changelog.")
        self.set_busy(False)
        self.install_button.set_sensitive(bool(updates))
        return GLib.SOURCE_REMOVE

    def on_selection_changed(self, *_):
        selected = sum(1 for button in self.check_buttons.values() if button.get_active())
        self.count_label.set_text(f"{len(self.updates)} update(s) found · {selected} selected")
        self.install_button.set_sensitive(not self.busy and selected > 0)

    def set_all_selected(self, selected):
        for button in self.check_buttons.values():
            button.set_active(selected)

    def on_update_selected(self, _listbox, row):
        if row is None:
            return
        index = row.get_index()
        if index < 0 or index >= len(self.updates):
            return
        update = self.updates[index]
        self.detail_title.set_text(update["name"])
        self.detail_version.set_text(f'Installed: {update["installed"]}    Available: {update["version"]}')
        if update.get("kind") == "zenova":
            self.set_details("WHAT'S NEW / FIXED\n\n" + update.get("release_notes", "No release notes were published."))
            return
        self.set_details("Loading package description and changelog…")
        self.run_worker(lambda: self._load_details_worker(update))

    def _load_details_worker(self, update):
        try:
            info = subprocess.run(
                ["apt-cache", "show", f'{update["name"]}={update["version"]}'],
                text=True, capture_output=True, timeout=30, check=False,
            )
            description = []
            in_description = False
            for line in info.stdout.splitlines():
                if line.startswith("Description:"):
                    in_description = True
                    description.append(line.partition(":")[2].strip())
                elif in_description and (line.startswith(" ") or line.startswith(".")):
                    description.append(line.strip() or "")
                elif in_description:
                    break
            changelog = subprocess.run(
                ["apt-get", "changelog", update["name"]],
                text=True, capture_output=True, timeout=45, check=False,
            )
            body = "\n".join(description).strip() or "No package description is available from the configured repositories."
            if changelog.returncode == 0 and changelog.stdout.strip():
                body += "\n\nCHANGELOG / BUG FIXES\n" + changelog.stdout[-12000:]
            else:
                body += "\n\nCHANGELOG\nThe repository does not provide a downloadable changelog for this package. The package description above is the available release information.\n"
                if changelog.stderr.strip():
                    body += "\n" + changelog.stderr[-1500:]
            GLib.idle_add(self.set_details, body)
        except (OSError, subprocess.TimeoutExpired) as exc:
            GLib.idle_add(self.set_details, f"Could not load update details: {exc}")
        finally:
            GLib.idle_add(self.set_busy, False)

    def install_selected(self, *_):
        chosen = [item for item in self.updates
                  if item["name"] in self.check_buttons and self.check_buttons[item["name"]].get_active()]
        if not chosen or self.busy:
            return
        self.status.set_text(f"Preparing to install {len(chosen)} selected update(s)…")
        approved_plan = [item["raw"] for item in chosen if item.get("kind") == "apt"]
        self.run_worker(lambda: self._install_worker(chosen, approved_plan))

    def _install_worker(self, chosen, approved_plan):
        package_path = None
        logs = []
        try:
            component = next((item for item in chosen if item.get("kind") == "zenova"), None)
            apt_updates = [item for item in chosen if item.get("kind") == "apt"]
            if component:
                request = urllib.request.Request(component["url"], headers={"User-Agent": "Zenova-Update-Manager"})
                with urllib.request.urlopen(request, timeout=60) as response:
                    payload = response.read(20 * 1024 * 1024 + 1)
                if len(payload) > 20 * 1024 * 1024:
                    raise ValueError("The Zenova component package exceeds the 20 MiB safety limit.")
                if not verify_sha256(payload, component["digest"]):
                    raise ValueError("The Zenova package failed SHA-256 verification; it was not installed.")
                with tempfile.NamedTemporaryFile(prefix="zenova-components-", suffix=".deb", delete=False) as package:
                    package.write(payload)
                    package_path = package.name
                result = subprocess.run(
                    ["pkexec", "apt-get", "install", "-y", "--no-remove", "--no-install-recommends", package_path],
                    text=True, capture_output=True, timeout=900, check=False,
                )
                logs.append(result.stdout + "\n" + result.stderr)
                if result.returncode:
                    GLib.idle_add(self.finish_install, False, "Zenova desktop component installation failed.", "\n".join(logs)[-9000:])
                    return
            if apt_updates:
                # Recompute the selected upgrade lines immediately before elevation.
                # Any change invalidates the user's previously reviewed package plan.
                current_simulation = subprocess.run(
                    ["apt-get", "-s", "upgrade"], text=True, capture_output=True,
                    timeout=180, check=False,
                )
                selected_names = {item["name"] for item in apt_updates}
                current_plan = [
                    item["raw"] for item in parse_upgrade_lines(current_simulation.stdout)
                    if item["name"] in selected_names
                ]
                if current_simulation.returncode or current_plan != approved_plan:
                    detail = (current_simulation.stdout + "\\n" + current_simulation.stderr)[-7000:]
                    GLib.idle_add(
                        self.finish_install, False,
                        "The update plan changed since it was reviewed. Check for updates and review it again.",
                        detail,
                    )
                    return
                specs = pinned_specs(apt_updates)
                simulation = subprocess.run(
                    ["apt-get", "-s", "--no-remove", "--only-upgrade",
                     "--no-install-recommends", "install", "--", *specs],
                    text=True, capture_output=True, timeout=180, check=False,
                )
                if simulation.returncode or any(line.startswith("Remv ") for line in simulation.stdout.splitlines()):
                    GLib.idle_add(self.finish_install, False,
                                  "The selected updates cannot be installed safely without removing packages.",
                                  (simulation.stdout + "\n" + simulation.stderr)[-7000:])
                    return
                planned = parse_upgrade_lines(simulation.stdout)
                requested = {item["name"] for item in apt_updates}
                resolved = {item["name"] for item in planned}
                if not requested.issubset(resolved):
                    GLib.idle_add(self.finish_install, False,
                                  "APT's plan no longer matches the updates you selected. Check for updates again.",
                                  simulation.stdout[-7000:])
                    return
                result = subprocess.run(
                    ["pkexec", "apt-get", "--no-remove", "--only-upgrade",
                     "--no-install-recommends", "install", "-y", "--", *specs],
                    text=True, capture_output=True, timeout=3600, check=False,
                )
                logs.append(result.stdout + "\n" + result.stderr)
                if result.returncode:
                    GLib.idle_add(self.finish_install, False, "System package installation failed.", "\n".join(logs)[-9000:])
                    return
            GLib.idle_add(self.finish_install, True, "Selected updates installed successfully. Restart if requested.", "\n".join(logs)[-9000:] or "No changes were required.")
        except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
            GLib.idle_add(self.finish_install, False, "Update installation failed safely.", str(exc))
        finally:
            if package_path and os.path.exists(package_path):
                os.unlink(package_path)

    def finish_install(self, success, status, detail):
        self.status.set_text(status)
        self.set_details(detail)
        self.set_busy(False)
        if success:
            self.updates = []
            self.check_buttons = {}
            child = self.update_list.get_first_child()
            while child:
                next_child = child.get_next_sibling()
                self.update_list.remove(child)
                child = next_child
            self.count_label.set_text("Installation complete. Check again for remaining updates.")
            self.install_button.set_sensitive(False)
        return GLib.SOURCE_REMOVE


if __name__ == "__main__":
    raise SystemExit(ZenovaUpdater().run())
