#!/usr/bin/env bash
# Validate the security baseline against the files actually shipped in Zenova.
set -Eeuo pipefail
ROOT="${ZENOVA_SECURITY_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
exec python3 - "$ROOT" <<'PY'
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

root = Path(sys.argv[1])
failures = 0
checks = 0

def check(label, ok, detail):
    global checks, failures
    checks += 1
    if ok:
        print(f"PASS: {label}")
    else:
        failures += 1
        print(f"FAIL: {label} — {detail}", file=sys.stderr)

def read(relative):
    path = root / relative
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        check(f"{relative} is readable", False, str(exc))
        return ""

base_path = "config/package-lists/zenova-base.list.chroot"
boot_path = "config/auto/config"
grub_path = "config/includes.chroot/etc/default/grub.d/10-zenova-security.cfg"
updates_path = "config/includes.chroot/etc/apt/apt.conf.d/20auto-upgrades"
policy_path = "config/includes.chroot/etc/apt/apt.conf.d/52zenova-security-upgrades"
sysctl_path = "config/includes.chroot/etc/sysctl.d/90-zenova-hardening.conf"
hook_path = "config/hooks/normal/010-enable-gdm.hook.chroot"
firewall_path = "config/includes.chroot/etc/firewalld/zones/public.xml"

base = read(base_path)
boot = read(boot_path)
grub = read(grub_path)
updates = read(updates_path)
policy = read(policy_path)
sysctl = read(sysctl_path)
hook = read(hook_path)
firewall = read(firewall_path)

packages = {
    line.split("#", 1)[0].strip().split()[0]
    for line in base.splitlines()
    if line.split("#", 1)[0].strip()
}
for package in ("apparmor", "apparmor-utils", "firewalld", "unattended-upgrades"):
    check(f"base image includes {package}", package in packages,
          f"add {package} to {base_path}")

check("live kernel command line enables AppArmor",
      "security=apparmor" in boot, f"add security=apparmor to {boot_path}")
check("installed GRUB command line enables AppArmor",
      "security=apparmor" in grub, f"add security=apparmor to {grub_path}")
check("APT periodic package-list refresh is enabled",
      'APT::Periodic::Update-Package-Lists "1";' in updates,
      f"configure {updates_path}")
check("APT unattended upgrades are enabled",
      'APT::Periodic::Unattended-Upgrade "1";' in updates,
      f"configure {updates_path}")
check("unattended upgrades are restricted to Debian security",
      "${distro_codename}-security" in policy and "Debian-Security" in policy,
      f"configure the Debian security origin in {policy_path}")
check("unattended upgrades cannot reboot automatically",
      'Unattended-Upgrade::Automatic-Reboot "false";' in policy,
      f"set Automatic-Reboot false in {policy_path}")
check("kernel dmesg access is restricted",
      re.search(r"(?m)^\s*kernel\.dmesg_restrict\s*=\s*1(?:\s|$)", sysctl) is not None,
      f"set kernel.dmesg_restrict = 1 in {sysctl_path}")
for service in ("apparmor.service", "firewalld.service", "gdm3.service"):
    check(f"image hook enables {service}",
          f"systemctl enable {service}" in hook,
          f"enable {service} in {hook_path}")


# Inspect only repository-owned sudoers files. Strip comments before matching
# the NOPASSWD tag so documentation examples cannot trigger false positives.
sudoers_files = []
main_sudoers = root / "config/includes.chroot/etc/sudoers"
if main_sudoers.is_file():
    sudoers_files.append(main_sudoers)
sudoers_dir = root / "config/includes.chroot/etc/sudoers.d"
if sudoers_dir.is_dir():
    sudoers_files.extend(sorted(p for p in sudoers_dir.iterdir() if p.is_file()))

active_nopasswd = []
for sudoers_file in sudoers_files:
    try:
        lines = sudoers_file.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        active_nopasswd.append(f"{sudoers_file.relative_to(root)}: unreadable: {exc}")
        continue
    for line_number, raw_line in enumerate(lines, start=1):
        active_line = raw_line.split("#", 1)[0]
        if re.search(r"\\bNOPASSWD\\s*:", active_line, re.IGNORECASE):
            active_nopasswd.append(
                f"{sudoers_file.relative_to(root)}:{line_number}: {active_line.strip()}"
            )
check("no active passwordless sudo rules", not active_nopasswd,
      f"remove active NOPASSWD tags: {active_nopasswd}")

try:
    zone = ET.fromstring(firewall)
    check("public firewalld zone defaults to DROP",
          zone.tag == "zone" and zone.attrib.get("target") == "DROP",
          f"set target=DROP in {firewall_path}")
    exceptions = {"service", "port", "protocol", "forward-port", "icmp-block"}
    found = [child.tag for child in zone if child.tag in exceptions]
    check("public firewalld zone has no inbound exceptions",
          not found, f"remove inbound exceptions from {firewall_path}: {found}")
except ET.ParseError as exc:
    check("public firewalld zone is valid XML", False, str(exc))

print(f"\nSecurity checks: {checks}; failures: {failures}")
if failures:
    raise SystemExit(1)
print("Zenova security configuration checks: OK")
PY
