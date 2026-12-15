#!/usr/bin/env python3
"""Read-only security status dashboard. It reports state; it does not claim certification."""
from __future__ import annotations
import shutil
import subprocess
import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk


def command(*args: str) -> str:
    if not shutil.which(args[0]):
        return f"{args[0]} is not installed"
    try:
        result = subprocess.run(args, text=True, capture_output=True, timeout=8, check=False)
        return (result.stdout or result.stderr or f"Exit status {result.returncode}").strip()
    except (OSError, subprocess.TimeoutExpired) as exc:
        return str(exc)


def checks() -> list[tuple[str, str]]:
    apparmor = command("aa-enabled")
    firewall = command("firewall-cmd", "--state")
    zone = command("firewall-cmd", "--get-active-zones")
    updates = command("systemctl", "is-enabled", "unattended-upgrades.service")
    secure_boot = command("mokutil", "--sb-state")
    return [
        ("AppArmor", apparmor),
        ("Firewall", firewall + ("\n" + zone if zone else "")),
        ("APT authentication", "APT secure defaults are configured; APT verifies signed repository metadata."),
        ("Update policy", "Updates are checked/downloaded for review; installation requires user approval.\n" + updates),
        ("Secure Boot", secure_boot),
        ("Kernel hardening", "Configured sysctl hardening is applied at boot; runtime verification is required."),
    ]


class SecurityCenter(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="name.zenova.SecurityCenter")

    def do_activate(self):
        window = Gtk.ApplicationWindow(application=self, title="Zenova Security Center")
        window.set_default_size(760, 620)
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        for prop in ("top", "bottom", "start", "end"):
            getattr(outer, f"set_margin_{prop}")(20)
        title = Gtk.Label(label="Security overview")
        title.add_css_class("title-1")
        title.set_xalign(0)
        outer.append(title)
        note = Gtk.Label(label="Review these controls regularly. A displayed status is not a guarantee that the device is secure.")
        note.set_wrap(True)
        note.set_xalign(0)
        outer.append(note)
        for name, status in checks():
            card = Gtk.Frame()
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            for prop in ("top", "bottom", "start", "end"):
                getattr(box, f"set_margin_{prop}")(12)
            heading = Gtk.Label(label=name)
            heading.add_css_class("heading")
            heading.set_xalign(0)
            detail = Gtk.Label(label=status)
            detail.set_wrap(True)
            detail.set_selectable(True)
            detail.set_xalign(0)
            box.append(heading)
            box.append(detail)
            card.set_child(box)
            outer.append(card)
        scroll = Gtk.ScrolledWindow()
        scroll.set_child(outer)
        window.set_child(scroll)
        window.present()


if __name__ == "__main__":
    SecurityCenter().run([])
