#!/usr/bin/env bash
# Validate Zenova's security baseline. Reports every failed assertion.
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BASE="$ROOT/config/package-lists/zenova-base.list.chroot"
BOOT="$ROOT/config/auto/config"
GRUB_SECURITY="$ROOT/config/includes.chroot/etc/default/grub.d/10-zenova-security.cfg"
UPDATES="$ROOT/config/includes.chroot/etc/apt/apt.conf.d/20auto-upgrades"
POLICY="$ROOT/config/includes.chroot/etc/apt/apt.conf.d/52zenova-security-upgrades"
SYSCTL="$ROOT/config/includes.chroot/etc/sysctl.d/90-zenova-hardening.conf"
HOOK="$ROOT/config/hooks/normal/010-enable-gdm.hook.chroot"
FIREWALL="$ROOT/config/includes.chroot/etc/firewalld/zones/public.xml"

failures=0
checks=0
pass() { printf 'PASS: %s\n' "$1"; }
fail() { printf 'FAIL: %s\n' "$1" >&2; failures=$((failures + 1)); }
check_file() {
  local file="$1" label="$2"
  checks=$((checks + 1))
  if [[ -s "$file" ]]; then pass "$label exists"; else fail "$label is missing or empty ($file)"; fi
}
check_fixed() {
  local label="$1" file="$2" pattern="$3"
  checks=$((checks + 1))
  if [[ -s "$file" ]] && grep -Fq -- "$pattern" "$file"; then pass "$label"; else fail "$label (expected '$pattern' in $file)"; fi
}
check_regex() {
  local label="$1" file="$2" pattern="$3"
  checks=$((checks + 1))
  if [[ -s "$file" ]] && grep -Eq -- "$pattern" "$file"; then pass "$label"; else fail "$label (expected /$pattern/ in $file)"; fi
}

printf 'Running Zenova security baseline validation from %s\n' "$ROOT"
check_file "$BASE" "Base package list"
check_file "$BOOT" "Live boot configuration"
check_file "$GRUB_SECURITY" "Installed GRUB security configuration"
check_file "$UPDATES" "APT periodic update configuration"
check_file "$POLICY" "APT security policy"
check_file "$SYSCTL" "Kernel hardening configuration"
check_file "$HOOK" "Security service hook"
check_file "$FIREWALL" "Default firewalld public zone"

for package in apparmor apparmor-utils firewalld unattended-upgrades; do
  check_regex "Security package '$package' is listed" "$BASE" "^[[:space:]]*$package[[:space:]]*$"
done
check_fixed "AppArmor is enabled in live boot parameters" "$BOOT" "security=apparmor"
check_fixed "AppArmor is enabled in installed GRUB parameters" "$GRUB_SECURITY" "security=apparmor"
check_fixed "APT unattended upgrades are enabled" "$UPDATES" 'APT::Periodic::Unattended-Upgrade "1";'
check_fixed "Debian security archive is configured" "$POLICY" '${distro_codename}-security'
check_fixed "Automatic reboot is disabled" "$POLICY" 'Unattended-Upgrade::Automatic-Reboot "false";'
check_regex "Kernel dmesg access is restricted" "$SYSCTL" '^[[:space:]]*kernel\.dmesg_restrict[[:space:]]*=[[:space:]]*1([[:space:]]|$)'
check_fixed "AppArmor service is enabled by image hook" "$HOOK" "systemctl enable apparmor.service"
check_fixed "Firewalld is enabled by image hook" "$HOOK" "systemctl enable firewalld.service"
check_fixed "GNOME Display Manager is enabled by image hook" "$HOOK" "systemctl enable gdm3.service"
check_fixed "Default public firewall zone drops unsolicited inbound traffic" "$FIREWALL" '<zone target="DROP">'
checks=$((checks + 1))
if [[ -s "$FIREWALL" ]] && ! grep -Eq '<(service|port|protocol|forward-port|icmp-block)([[:space:]>])' "$FIREWALL"; then
  pass "Default public firewall zone has no inbound exceptions"
else
  fail "Default public firewall zone contains an inbound exception or is missing"
fi

printf '\nSecurity checks: %d\n' "$checks"
if (( failures > 0 )); then
  printf 'Security validation failed: %d problem(s).\n' "$failures" >&2
  exit 1
fi
echo "Zenova security configuration checks: OK"
