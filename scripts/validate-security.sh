#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
base="$root/config/package-lists/zenova-base.list.chroot"
boot="$root/config/auto/config"
updates="$root/config/includes.chroot/etc/apt/apt.conf.d/20auto-upgrades"
policy="$root/config/includes.chroot/etc/apt/apt.conf.d/52zenova-security-upgrades"
sysctl="$root/config/includes.chroot/etc/sysctl.d/90-zenova-hardening.conf"
hook="$root/config/hooks/normal/010-enable-greetd.hook.chroot"
for package in apparmor apparmor-utils firewalld unattended-upgrades; do
  grep -qx "$package" "$base" || { echo "Missing security package: $package" >&2; exit 1; }
done
grep -q 'security=apparmor' "$boot"
grep -q 'APT::Periodic::Unattended-Upgrade "1"' "$updates"
grep -q 'distro_codename}-security' "$policy"
grep -q 'Automatic-Reboot "false"' "$policy"
grep -q 'kernel.dmesg_restrict = 1' "$sysctl"
grep -q 'systemctl enable firewalld.service' "$hook"
echo "Zenova security configuration checks: OK"
