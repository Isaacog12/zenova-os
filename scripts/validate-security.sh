#!/usr/bin/env bash
# Validate the security baseline and report every failure instead of stopping
# at the first failed grep. This script does not modify the system.
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BASE="$ROOT/config/package-lists/zenova-base.list.chroot"
BOOT="$ROOT/config/auto/config"
GRUB_SECURITY="$ROOT/config/includes.chroot/etc/default/grub.d/10-zenova-security.cfg"
UPDATES="$ROOT/config/includes.chroot/etc/apt/apt.conf.d/20auto-upgrades"
POLICY="$ROOT/config/includes.chroot/etc/apt/apt.conf.d/52zenova-security-upgrades"
SYSCTL="$ROOT/config/includes.chroot/etc/sysctl.d/90-zenova-hardening.conf"
HOOK="$ROOT/config/hooks/normal/010-enable-greetd.hook.chroot"
FIREWALL="$ROOT/config/includes.chroot/etc/firewalld/zones/public.xml"

failures=0
checks=0

pass() {
  printf 'PASS: %s\n' "$1"
}

fail() {
  printf 'FAIL: %s\n' "$1" >&2
  failures=$((failures + 1))
}

check_file() {
  local file="$1"
  local label="$2"
  checks=$((checks + 1))
  if [[ -s "$file" ]]; then
    pass "$label exists and is non-empty"
    return 0
  fi
  fail "$label is missing or empty ($file)"
  return 1
}

check_fixed() {
  local label="$1"
  local file="$2"
  local pattern="$3"
  checks=$((checks + 1))
  if [[ -s "$file" ]] && grep -Fq -- "$pattern" "$file"; then
    pass "$label"
  else
    fail "$label (expected text: $pattern; file: $file)"
  fi
}

check_regex() {
  local label="$1"
  local file="$2"
  local pattern="$3"
  checks=$((checks + 1))
  if [[ -s "$file" ]] && grep -Eq -- "$pattern" "$file"; then
    pass "$label"
  else
    fail "$label (expected pattern: $pattern; file: $file)"
  fi
}

for item in \
  "$BASE|base package list" \
  "$BOOT|live-build boot configuration" \
  "$GRUB_SECURITY|installed-system GRUB security configuration" \
  "$UPDATES|APT periodic updates configuration" \
  "$POLICY|APT security policy" \
  "$SYSCTL|kernel hardening configuration" \
  "$HOOK|security service hook" \
  "$FIREWALL|default firewalld public zone"; do
  file="${item%%|*}"
  label="${item#*|}"
  check_file "$file" "$label" || true
done

for package in apparmor apparmor-utils firewalld unattended-upgrades; do
  check_regex "Security package '$package' is listed" "$BASE" "^[[:space:]]*$package[[:space:]]*$"
done

check_fixed "AppArmor is enabled in the live boot parameters" "$BOOT" "security=apparmor"
check_fixed "AppArmor is enabled in installed-system GRUB parameters" "$GRUB_SECURITY" "security=apparmor"
check_fixed "APT unattended upgrades are enabled" "$UPDATES" 'APT::Periodic::Unattended-Upgrade "1";'
check_fixed "Debian security archive is configured" "$POLICY" 'distro_codename}-security'
check_fixed "Automatic reboot is disabled" "$POLICY" 'Unattended-Upgrade::Automatic-Reboot "false";'
check_regex "Kernel dmesg access is restricted" "$SYSCTL" '^[[:space:]]*kernel\.dmesg_restrict[[:space:]]*=[[:space:]]*1([[:space:]]|$)'
check_fixed "AppArmor service is enabled by the image hook" "$HOOK" "systemctl enable apparmor.service"
check_fixed "Firewalld is enabled by the image hook" "$HOOK" "systemctl enable firewalld.service"
check_fixed "Default public firewall zone drops unsolicited inbound traffic" "$FIREWALL" '<zone target="DROP">'
checks=$((checks + 1))
if [[ -s "$FIREWALL" ]] && ! grep -Eq '<(service|port|protocol|forward-port|icmp-block)([[:space:]>])' "$FIREWALL"; then
  pass "Default public firewall zone has no inbound service or port exceptions"
else
  fail "Default public firewall zone contains an inbound exception or is missing"
fi

printf '\nSecurity checks: %d\n' "$checks"
if (( failures > 0 )); then
  printf 'Security validation failed: %d problem(s).\n' "$failures" >&2
  exit 1
fi

echo "Zenova security configuration checks: OK"
