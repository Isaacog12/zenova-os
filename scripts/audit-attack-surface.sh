#!/usr/bin/env bash
# Runtime attack-surface audit for a booted Zenova installation.
set -uo pipefail
strict=0
if [[ "${1:-}" == "--strict" ]]; then strict=1; fi
failed=0
check_service() {
  local service="$1" state
  state="$(systemctl is-enabled "$service" 2>/dev/null || true)"
  if [[ "$state" == enabled || "$state" == enabled-runtime ]]; then
    printf 'WARNING: remote-access service enabled: %s\n' "$service"
    failed=1
  fi
}
echo "== Security control status =="
for service in firewalld auditd; do
  state="$(systemctl is-active "$service" 2>/dev/null || true)"
  printf '%-12s %s\n' "$service" "${state:-unknown}"
  if [[ "$state" != active ]]; then failed=1; fi
done
if aa-enabled >/dev/null 2>&1; then apparmor=enabled; else apparmor=disabled; failed=1; fi
printf '%-12s %s\n' "AppArmor" "$apparmor"
echo
echo "== Remote services (must remain disabled unless explicitly approved) =="
for service in ssh.service sshd.service telnet.socket rsh.socket vsftpd.service proftpd.service apache2.service nginx.service cockpit.socket xrdp.service; do
  check_service "$service"
done
echo "== Listening sockets =="
ss -lntup 2>/dev/null || true
tcp_listeners="$(ss -H -lnt 2>/dev/null || true)"
unexpected_tcp="$(printf '%s\n' "$tcp_listeners" | awk '$4 !~ /^127\./ && $4 !~ /^\[::1\]:/ && $4 !~ /^::1:/ { print }')"
if [[ -n "$unexpected_tcp" ]]; then
  echo "WARNING: TCP listener is bound beyond loopback:"
  printf '%s\n' "$unexpected_tcp"
  failed=1
fi
echo
echo "== Firewall =="
firewall-cmd --state 2>/dev/null || true
firewall-cmd --get-active-zones 2>/dev/null || true
if (( strict && failed )); then
  echo "STRICT AUDIT FAILED: one or more baseline controls need attention." >&2
  exit 1
fi
if (( failed )); then
  echo "AUDIT WARNING: review failed controls before release."
else
  echo "Baseline service checks passed. Review the socket list for unexpected listeners."
fi
