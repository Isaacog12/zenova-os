#!/usr/bin/env python3
"""Read-only Zenova security dashboard; status output is not a security certification."""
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


def flatpak_permissions() -> list[tuple[str, str]]:
    if not shutil.which("flatpak"):
        return []
    result = subprocess.run(
        ["flatpak", "list", "--app", "--columns=application,name"],
        text=True, capture_output=True, timeout=12, check=False,
    )
    apps = []
    for line in result.stdout.splitlines():
        fields = line.split("\t", 1)
        app_id = fields[0].strip()
        if not app_id:
            continue
        display_name = fields[1].strip() if len(fields) > 1 else app_id
        permissions = command("flatpak", "info", "--show-permissions", app_id)
        apps.append((display_name, permissions or "No permission details returned."))
    return apps


def checks() -> list[tuple[str, str]]:
    apparmor = command("aa-enabled")
    firewall = command("firewall-cmd", "--state")
    zone = command("firewall-cmd", "--get-active-zones")
    rules = command("firewall-cmd", "--list-all")
    audit = command("systemctl", "is-active", "auditd.service")
    audit_status = command("auditctl", "-s")
    audit_log = command("stat", "-c", "%a %U:%G %n", "/var/log/audit/audit.log")
    usbguard = command("systemctl", "is-active", "usbguard.service")
    updates = command("systemctl", "is-enabled", "unattended-upgrades.service")
    secure_boot = command("mokutil", "--sb-state")
    listeners = command("ss", "-lntup")
    enabled_services = command("systemctl", "list-unit-files", "--state=enabled", "--type=service", "--no-legend")
    block_devices = command("lsblk", "-o", "NAME,TYPE,FSTYPE,MOUNTPOINTS")
    tpm = command("systemd-cryptenroll", "--tpm2-device=list")
    cmdline = command("cat", "/proc/cmdline")
    mitigations = command("cat", "/sys/devices/system/cpu/vulnerabilities/meltdown")
    bubblewrap = command("bwrap", "--version")
    flatpak_version = command("flatpak", "--version")
    wine_version = command("wine", "--version")
    waydroid = command("systemctl", "is-active", "waydroid-container.service")
    runtime_sysctls = []
    for key in (
        "kernel.randomize_va_space", "kernel.dmesg_restrict",
        "kernel.kptr_restrict", "kernel.yama.ptrace_scope",
        "kernel.unprivileged_bpf_disabled", "kernel.perf_event_paranoid",
    ):
        runtime_sysctls.append(key + ": " + command("sysctl", "-n", key))
    return [
        ("Attack surface", "Listening TCP/UDP sockets:\n" + listeners + "\n\nEnabled services (review remote-access and unused services):\n" + enabled_services),
        ("Disk encryption and TPM", "Block-device/filesystem overview:\n" + block_devices + "\n\nTPM2 enrollment capability:\n" + tpm),
        ("Boot chain", "Secure Boot:\n" + secure_boot + "\nKernel command line:\n" + cmdline),
        ("Runtime kernel protections", "\n".join(runtime_sysctls) + "\nCPU vulnerability status:\n" + mitigations),
        ("AppArmor", apparmor + "\n" + command("aa-status")),
        ("Firewall", firewall + ("\n" + zone if zone else "") + ("\n" + rules if rules else "")),
        ("Security audit logging", audit + "\n" + audit_status + "\nLog file: " + audit_log + "\nAudit rules are installed under /etc/audit/rules.d. Local root-owned logs are not tamper-proof against a compromised root account."),
        ("Application isolation", "Bubblewrap: " + bubblewrap + "\nFlatpak: " + flatpak_version + "\nWine: " + wine_version + "\nWaydroid service: " + waydroid + "\nWindows app helper uses a bubblewrap namespace; this is not a VM and has not passed escape testing. Ordinary native Debian applications are not automatically sandboxed."),
        ("USB device control", "USBGuard service: " + usbguard + "\nDeliberately disabled until a tested device allow-list and recovery path exist."),
        ("APT authentication", "APT secure defaults are configured; APT verifies signed repository metadata."),
        ("Update policy", "Updates are checked/downloaded for review; installation requires user approval.\n" + updates),
        ("Emergency response", "If you suspect compromise: disconnect Wi-Fi and Ethernet, stop entering passwords, preserve logs, and use trusted recovery media. Change important passwords from a separate clean device. Do not attempt destructive repair before backing up data. See docs/SECURITY-INCIDENT-RESPONSE.md for the full procedure."),
    ]


class SecurityCenter(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="name.zenova.SecurityCenter")

    @staticmethod
    def add_card(parent: Gtk.Box, name: str, status: str):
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
        parent.append(card)

    def do_activate(self):
        window = Gtk.ApplicationWindow(application=self, title="Zenova Security Center")
        window.set_default_size(760, 680)
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        for prop in ("top", "bottom", "start", "end"):
            getattr(outer, f"set_margin_{prop}")(20)
        title = Gtk.Label(label="Security overview")
        title.add_css_class("title-1")
        title.set_xalign(0)
        outer.append(title)
        note = Gtk.Label(label="Review these controls regularly. This dashboard reports system state; it does not certify that the device is secure.")
        note.set_wrap(True)
        note.set_xalign(0)
        outer.append(note)
        for name, status in checks():
            self.add_card(outer, name, status)
        self.add_card(outer, "Application permissions",
                      "Flatpak applications use sandbox permissions. The entries below show each installed app's declared permissions. Review broad filesystem, device and session-bus access before trusting an app.")
        apps = flatpak_permissions()
        for app_name, permissions in apps:
            self.add_card(outer, app_name, permissions)
        if not apps:
            self.add_card(outer, "Flatpak applications", "No installed Flatpak applications were found, or Flatpak is unavailable.")
        scroll = Gtk.ScrolledWindow()
        scroll.set_child(outer)
        window.set_child(scroll)
        window.present()


if __name__ == "__main__":
    SecurityCenter().run([])
