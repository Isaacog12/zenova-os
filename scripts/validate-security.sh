#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
base="$root/config/package-lists/zenova-base.list.chroot"
desktop="$root/config/package-lists/zenova-desktop.list.chroot"
boot="$root/config/auto/config"
updates="$root/config/includes.chroot/etc/apt/apt.conf.d/20auto-upgrades"
apt_secure="$root/config/includes.chroot/etc/apt/apt.conf.d/99zenova-secure-defaults"
policy="$root/config/includes.chroot/etc/apt/apt.conf.d/52zenova-security-upgrades"
sysctl="$root/config/includes.chroot/etc/sysctl.d/90-zenova-hardening.conf"
hook="$root/config/hooks/normal/010-enable-greetd.hook.chroot"
firewall="$root/config/includes.chroot/etc/firewalld/firewalld.conf"
zone="$root/config/includes.chroot/etc/firewalld/zones/public.xml"
sudoers="$root/config/includes.chroot/etc/sudoers.d/zenova-admin"
audit_rules="$root/config/includes.chroot/etc/audit/rules.d/zenova.rules"
auditd_conf="$root/config/includes.chroot/etc/audit/auditd.conf"
security_center="$root/config/includes.chroot/usr/lib/zenova/security_center.py"
updater="$root/config/includes.chroot/usr/lib/zenova/update_manager.py"
live_password="$root/config/includes.chroot/usr/lib/zenova/set-live-password.sh"
live_greeter="$root/config/includes.chroot/usr/bin/zenova-live-greeter"
live_service="$root/config/includes.chroot/etc/systemd/system/zenova-live-password.service"
greetd_dropin="$root/config/includes.chroot/etc/systemd/system/greetd.service.d/zenova-live-password.conf"
windows_helper="$root/config/includes.chroot/usr/bin/zenova-windows-app"
winetricks_helper="$root/config/includes.chroot/usr/bin/zenova-winetricks"
notify_helper="$root/config/includes.chroot/usr/bin/zenova-update-notify"

for package in apparmor apparmor-utils firewalld unattended-upgrades mokutil auditd usbguard iproute2 util-linux libnotify-bin; do
  grep -qx "$package" "$base" || { echo "Missing security package: $package" >&2; exit 1; }
done
grep -qx "bubblewrap" "$desktop"

grep -q 'security=apparmor' "$boot"
grep -q 'APT::Periodic::Unattended-Upgrade "0"' "$updates"
grep -q 'APT::Periodic::Download-Upgradeable-Packages "1"' "$updates"
grep -q 'AllowUnauthenticated "false"' "$apt_secure"
grep -q 'AllowInsecureRepositories "false"' "$apt_secure"
grep -Fq '${distro_codename}-security' "$policy"
grep -q 'Automatic-Reboot "false"' "$policy"

for setting in \
  'kernel.dmesg_restrict = 1' \
  'kernel.yama.ptrace_scope = 1' \
  'kernel.unprivileged_bpf_disabled = 1' \
  'kernel.randomize_va_space = 2' \
  'fs.protected_fifos = 2' \
  'net.ipv4.tcp_syncookies = 1' \
  'net.ipv4.conf.all.accept_redirects = 0' \
  'net.ipv4.conf.all.accept_source_route = 0' \
  'net.ipv6.conf.all.accept_source_route = 0'; do
  grep -Fq "$setting" "$sysctl" || { echo "Missing kernel hardening: $setting" >&2; exit 1; }
done

grep -q 'systemctl enable zenova-live-password.service' "$hook"
grep -q 'systemctl enable greetd.service' "$hook"
grep -q 'chmod 0755 /usr/lib/zenova/set-live-password.sh /usr/bin/zenova-live-greeter' "$hook"
grep -q 'chpasswd --crypt-method YESCRYPT' "$live_password"
grep -q 'ConditionKernelCommandLine=boot=live' "$live_service"
grep -q '^After=live-config.servicegrep -q 'Requires=zenova-live-password.service' "$greetd_dropin"
grep -q '/usr/bin/zenova-live-greeter' "$root/config/includes.chroot/etc/greetd/config.toml"
grep -q 'Temporary live password:' "$live_greeter"

grep -q 'systemctl enable firewalld.service' "$hook"
grep -q 'systemctl enable auditd.service' "$hook"
grep -q 'systemctl disable usbguard.service' "$hook"
grep -q '/etc/sudoers.d/' "$audit_rules"
grep -q '/etc/apt/apt.conf.d/' "$audit_rules"
grep -q 'package_changes' "$audit_rules"
grep -q '^write_logs = yes$' "$auditd_conf"
grep -q '^log_group = root$' "$auditd_conf"
grep -q '^max_log_file_action = ROTATE$' "$auditd_conf"
grep -q 'visudo -cf /etc/sudoers' "$hook"
grep -q 'Defaults use_pty' "$sudoers"
grep -q 'Defaults timestamp_timeout=5' "$sudoers"
if grep -Eq 'NOPASSWD|!authenticate' "$sudoers"; then
  echo "Unsafe passwordless sudo rule found" >&2
  exit 1
fi

grep -q '^DefaultZone=public$' "$firewall"
grep -q '<zone>' "$zone"
grep -q 'No unsolicited inbound services' "$zone"
if grep -Eq '^(openssh-server|telnetd|vsftpd|proftpd-basic|xrdp|cockpit)$' "$base"; then
  echo "Unexpected remote service package in base image" >&2
  exit 1
fi

grep -q 'unexpected_tcp' "$root/scripts/audit-attack-surface.sh"
grep -q 'bwrap' "$windows_helper"
grep -q -- '--unshare-net' "$windows_helper"
grep -q 'disabled until a sandboxed workflow is implemented' "$winetricks_helper"

for file in "$security_center" "$updater" "$live_password" "$live_greeter" \
  "$live_service" "$greetd_dropin" "$windows_helper" "$winetricks_helper" "$notify_helper" "$auditd_conf" \
  "$root/config/includes.chroot/usr/share/applications/zenova-security-center.desktop" \
  "$root/docs/SECURITY-ARCHITECTURE.md" \
  "$root/docs/SECURITY-TEST-PLAN.md" \
  "$root/docs/USB-DEVICE-SECURITY.md" \
  "$root/docs/SECURITY-HARDENING-REQUIREMENTS.md" \
  "$root/docs/RUNTIME-SECURITY-AUDIT.md" \
  "$root/scripts/audit-attack-surface.sh"; do
  test -s "$file" || { echo "Missing security file: $file" >&2; exit 1; }
done

bash -n "$root/scripts/audit-attack-surface.sh"
bash -n "$root/scripts/validate-security.sh"
bash -n "$notify_helper"
bash -n "$windows_helper"
bash -n "$winetricks_helper"
bash -n "$live_greeter"
bash -n "$live_password"
python3 -m py_compile "$security_center" "$updater"
python3 -m unittest discover -s "$root/tests" -p 'test_security_config.py' -v

echo "Zenova security configuration checks: OK"
 "$live_service"
grep -q '^Before=greetd.servicegrep -q 'Requires=zenova-live-password.service' "$greetd_dropin"
grep -q '/usr/bin/zenova-live-greeter' "$root/config/includes.chroot/etc/greetd/config.toml"
grep -q 'Temporary live password:' "$live_greeter"

grep -q 'systemctl enable firewalld.service' "$hook"
grep -q 'systemctl enable auditd.service' "$hook"
grep -q 'systemctl disable usbguard.service' "$hook"
grep -q '/etc/sudoers.d/' "$audit_rules"
grep -q '/etc/apt/apt.conf.d/' "$audit_rules"
grep -q 'package_changes' "$audit_rules"
grep -q '^write_logs = yes$' "$auditd_conf"
grep -q '^log_group = root$' "$auditd_conf"
grep -q '^max_log_file_action = ROTATE$' "$auditd_conf"
grep -q 'visudo -cf /etc/sudoers' "$hook"
grep -q 'Defaults use_pty' "$sudoers"
grep -q 'Defaults timestamp_timeout=5' "$sudoers"
if grep -Eq 'NOPASSWD|!authenticate' "$sudoers"; then
  echo "Unsafe passwordless sudo rule found" >&2
  exit 1
fi

grep -q '^DefaultZone=public$' "$firewall"
grep -q '<zone>' "$zone"
grep -q 'No unsolicited inbound services' "$zone"
if grep -Eq '^(openssh-server|telnetd|vsftpd|proftpd-basic|xrdp|cockpit)$' "$base"; then
  echo "Unexpected remote service package in base image" >&2
  exit 1
fi

grep -q 'unexpected_tcp' "$root/scripts/audit-attack-surface.sh"
grep -q 'bwrap' "$windows_helper"
grep -q -- '--unshare-net' "$windows_helper"
grep -q 'disabled until a sandboxed workflow is implemented' "$winetricks_helper"

for file in "$security_center" "$updater" "$live_password" "$live_greeter" \
  "$live_service" "$greetd_dropin" "$windows_helper" "$winetricks_helper" "$notify_helper" "$auditd_conf" \
  "$root/config/includes.chroot/usr/share/applications/zenova-security-center.desktop" \
  "$root/docs/SECURITY-ARCHITECTURE.md" \
  "$root/docs/SECURITY-TEST-PLAN.md" \
  "$root/docs/USB-DEVICE-SECURITY.md" \
  "$root/docs/SECURITY-HARDENING-REQUIREMENTS.md" \
  "$root/docs/RUNTIME-SECURITY-AUDIT.md" \
  "$root/scripts/audit-attack-surface.sh"; do
  test -s "$file" || { echo "Missing security file: $file" >&2; exit 1; }
done

bash -n "$root/scripts/audit-attack-surface.sh"
bash -n "$root/scripts/validate-security.sh"
bash -n "$notify_helper"
bash -n "$windows_helper"
bash -n "$winetricks_helper"
bash -n "$live_greeter"
bash -n "$live_password"
python3 -m py_compile "$security_center" "$updater"
python3 -m unittest discover -s "$root/tests" -p 'test_security_config.py' -v

echo "Zenova security configuration checks: OK"
 "$live_service"
grep -q 'Requires=zenova-live-password.service' "$greetd_dropin"
grep -q '/usr/bin/zenova-live-greeter' "$root/config/includes.chroot/etc/greetd/config.toml"
grep -q 'Temporary live password:' "$live_greeter"

grep -q 'systemctl enable firewalld.service' "$hook"
grep -q 'systemctl enable auditd.service' "$hook"
grep -q 'systemctl disable usbguard.service' "$hook"
grep -q '/etc/sudoers.d/' "$audit_rules"
grep -q '/etc/apt/apt.conf.d/' "$audit_rules"
grep -q 'package_changes' "$audit_rules"
grep -q '^write_logs = yes$' "$auditd_conf"
grep -q '^log_group = root$' "$auditd_conf"
grep -q '^max_log_file_action = ROTATE$' "$auditd_conf"
grep -q 'visudo -cf /etc/sudoers' "$hook"
grep -q 'Defaults use_pty' "$sudoers"
grep -q 'Defaults timestamp_timeout=5' "$sudoers"
if grep -Eq 'NOPASSWD|!authenticate' "$sudoers"; then
  echo "Unsafe passwordless sudo rule found" >&2
  exit 1
fi

grep -q '^DefaultZone=public$' "$firewall"
grep -q '<zone>' "$zone"
grep -q 'No unsolicited inbound services' "$zone"
if grep -Eq '^(openssh-server|telnetd|vsftpd|proftpd-basic|xrdp|cockpit)$' "$base"; then
  echo "Unexpected remote service package in base image" >&2
  exit 1
fi

grep -q 'unexpected_tcp' "$root/scripts/audit-attack-surface.sh"
grep -q 'bwrap' "$windows_helper"
grep -q -- '--unshare-net' "$windows_helper"
grep -q 'disabled until a sandboxed workflow is implemented' "$winetricks_helper"

for file in "$security_center" "$updater" "$live_password" "$live_greeter" \
  "$live_service" "$greetd_dropin" "$windows_helper" "$winetricks_helper" "$notify_helper" "$auditd_conf" \
  "$root/config/includes.chroot/usr/share/applications/zenova-security-center.desktop" \
  "$root/docs/SECURITY-ARCHITECTURE.md" \
  "$root/docs/SECURITY-TEST-PLAN.md" \
  "$root/docs/USB-DEVICE-SECURITY.md" \
  "$root/docs/SECURITY-HARDENING-REQUIREMENTS.md" \
  "$root/docs/RUNTIME-SECURITY-AUDIT.md" \
  "$root/scripts/audit-attack-surface.sh"; do
  test -s "$file" || { echo "Missing security file: $file" >&2; exit 1; }
done

bash -n "$root/scripts/audit-attack-surface.sh"
bash -n "$root/scripts/validate-security.sh"
bash -n "$notify_helper"
bash -n "$windows_helper"
bash -n "$winetricks_helper"
bash -n "$live_greeter"
bash -n "$live_password"
python3 -m py_compile "$security_center" "$updater"
python3 -m unittest discover -s "$root/tests" -p 'test_security_config.py' -v

echo "Zenova security configuration checks: OK"
