#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
version="${1:-${ZENOVA_PACKAGE_VERSION:-0.1.0~dev1}}"
output_dir="${2:-$root/dist/packages}"
template="$root/packaging/zenova-desktop/control"
source_root="$root/config/includes.chroot"

command -v dpkg-deb >/dev/null 2>&1 || {
  echo "dpkg-deb is required (install the dpkg-dev package)." >&2
  exit 1
}
command -v dpkg >/dev/null 2>&1 || {
  echo "dpkg is required to validate Debian package versions." >&2
  exit 1
}
[[ -s "$template" ]] || { echo "Missing package control template: $template" >&2; exit 1; }
dpkg --validate-version "$version" >/dev/null || {
  echo "Invalid Debian package version: $version" >&2
  exit 1
}

stage="$(mktemp -d)"
trap 'rm -rf "$stage"' EXIT
pkg="$stage/zenova-desktop"
install -d "$pkg/DEBIAN" "$pkg/usr/lib/zenova" "$pkg/usr/bin" "$pkg/usr/share/applications" "$pkg/etc/zenova" "$pkg/usr/share/backgrounds/zenova" "$pkg/usr/share/icons/hicolor/scalable/apps" "$pkg/etc/apt/apt.conf.d" "$pkg/etc/apt/sources.list.d" "$pkg/usr/share/keyrings" "$pkg/etc/xdg/autostart"

sed "s/@VERSION@/$version/g" "$template" > "$pkg/DEBIAN/control"
: > "$pkg/DEBIAN/conffiles"

copy_conffile() {
  local relative="$1" source="$source_root/$1" mode
  [[ -s "$source" ]] || return 0
  mode="$(stat -c '%a' "$source")"
  install -D -m "$mode" "$source" "$pkg/$relative"
  printf '/%s\n' "$relative" >> "$pkg/DEBIAN/conffiles"
}

# System policy/configuration files are package-managed conffiles: dpkg
# preserves local administrator edits and stages changed defaults as
# .dpkg-dist instead of silently overwriting them.
for relative in \
  etc/zenova/defaults.json \
  etc/apt/sources.list.d/zenova.list \
  etc/apt/apt.conf.d/20auto-upgrades \
  etc/apt/apt.conf.d/52zenova-security-upgrades \
  etc/apt/apt.conf.d/99zenova-secure-defaults \
  etc/audit/auditd.conf \
  etc/audit/rules.d/zenova.rules \
  etc/default/zramswap \
  etc/environment.d/90-zenova-rendering.conf \
  etc/firewalld/firewalld.conf \
  etc/firewalld/zones/public.xml \
  etc/security/limits.d/90-zenova.conf \
  etc/sudoers.d/zenova-admin \
  etc/sysctl.d/90-zenova-hardening.conf \
  etc/xdg/autostart/zenova-first-run.desktop \
  etc/greetd/config.toml \
  etc/zenova/wlgreet.toml \
  etc/wlogout/layout \
  etc/wlogout/style.css; do
  copy_conffile "$relative"
done

# The archive key is managed as a conffile as well, so key rotation can be
# delivered by a signed package while preserving local trust customizations.
copy_conffile usr/share/keyrings/zenova-archive-keyring.gpg

# Update the defaults used for newly created accounts. Existing home-directory
# copies are handled by the additive, backup-first user migration service below.
if [[ -d "$source_root/etc/skel" ]]; then
  find "$source_root/etc/skel" -type f -print0 |
    while IFS= read -r -d '' source; do
      relative="${source#"$source_root"/}"
      copy_conffile "$relative"
    done
fi

# Ship the complete Zenova-owned user-space application set. New desktop
# utilities, helpers, launchers and artwork become updateable Debian files.
find "$source_root/usr/lib/zenova" -maxdepth 1 -type f -print0 |
  while IFS= read -r -d '' source; do
    mode="$(stat -c '%a' "$source")"
    install -m "$mode" "$source" "$pkg/usr/lib/zenova/$(basename "$source")"
  done
find "$source_root/usr/bin" -maxdepth 1 -type f -name 'zenova-*' -print0 |
  while IFS= read -r -d '' source; do
    install -m 0755 "$source" "$pkg/usr/bin/$(basename "$source")"
  done
find "$source_root/usr/share/applications" -maxdepth 1 -type f -name 'zenova-*.desktop' -print0 |
  while IFS= read -r -d '' source; do
    install -m 0644 "$source" "$pkg/usr/share/applications/$(basename "$source")"
  done
find "$source_root/usr/lib/systemd/user" -maxdepth 1 -type f -name 'zenova-*' -print0 |
  while IFS= read -r -d '' source; do
    install -m 0644 "$source" "$pkg/usr/lib/systemd/user/$(basename "$source")"
  done
find "$source_root/usr/share/backgrounds/zenova" -type f -name '*.svg' -print0 |
  while IFS= read -r -d '' source; do
    relative="${source#"$source_root"/}"
    install -D -m 0644 "$source" "$pkg/$relative"
  done

# Keep the primary brand assets and first-run entry point in the package too.
for relative in \
  usr/share/backgrounds/zenova.svg \
  usr/share/icons/hicolor/scalable/apps/zenova.svg \
  etc/xdg/autostart/zenova-first-run.desktop; do
  if [[ -s "$source_root/$relative" ]]; then
    install -D -m 0644 "$source_root/$relative" "$pkg/$relative"
  fi
done

# Keep notification checks enabled for all user sessions. This timer only
# reads cached APT metadata; it never installs packages automatically.
cat > "$pkg/DEBIAN/postinst" <<'POSTINST'
#!/bin/sh
set -e
if command -v systemctl >/dev/null 2>&1; then
  systemctl --global enable zenova-update-notify.timer >/dev/null 2>&1 || true
  systemctl --global enable zenova-config-migrate.service >/dev/null 2>&1 || true
  if getent passwd _greetd >/dev/null 2>&1 && getent group video >/dev/null 2>&1 && command -v usermod >/dev/null 2>&1; then
    usermod -aG video _greetd || true
  fi
  systemctl daemon-reload >/dev/null 2>&1 || true
fi
exit 0
POSTINST
chmod 0755 "$pkg/DEBIAN/postinst"

mkdir -p "$output_dir"
output="$output_dir/zenova-desktop_${version}_all.deb"
dpkg-deb --root-owner-group --build "$pkg" "$output" >/dev/null
dpkg-deb --info "$output" >/dev/null
echo "Built Zenova desktop package: $output"
