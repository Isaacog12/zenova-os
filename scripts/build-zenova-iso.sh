#!/usr/bin/env bash
# Reproducible entry point for a clean Zenova live ISO build.
set -Eeuo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"

if [[ "$(id -u)" -ne 0 ]]; then
  echo "Run this script as root (for example: sudo bash scripts/build-zenova-iso.sh)." >&2
  exit 1
fi

for command in lb debootstrap xorriso unsquashfs dpkg-deb dpkg sha256sum df awk find chroot gpg python3 desktop-file-validate; do
  command -v "$command" >/dev/null 2>&1 || {
    echo "Missing ISO build dependency: $command" >&2
    exit 1
  }
done

workspace="${ZENOVA_BUILD_WORKSPACE:-$root}"
minimum_gib="${ZENOVA_MIN_BUILD_FREE_GIB:-32}"
[[ "$minimum_gib" =~ ^[0-9]+$ ]] || {
  echo "ZENOVA_MIN_BUILD_FREE_GIB must be a positive integer." >&2
  exit 1
}
minimum_gib_num="$((10#$minimum_gib))"
(( minimum_gib_num >= 1 )) || {
  echo "ZENOVA_MIN_BUILD_FREE_GIB must be a positive integer." >&2
  exit 1
}
available_bytes="$(df -PB1 "$workspace" | awk 'NR == 2 { print $4 }')"
required_bytes="$((minimum_gib_num * 1024 * 1024 * 1024))"
if [[ ! "$available_bytes" =~ ^[0-9]+$ ]] || (( available_bytes < required_bytes )); then
  echo "BUILD_BLOCKED: need at least ${minimum_gib} GiB free on $workspace before building Zenova." >&2
  df -h "$workspace" >&2 || true
  exit 1
fi

test -s config/auto/config
test -s config/package-lists/zenova-base.list.chroot
test -s config/package-lists/zenova-desktop.list.chroot
python3 -c 'import yaml' >/dev/null 2>&1 || {
  echo "PyYAML is required for the Zenova validation suite (install python3-yaml)." >&2
  exit 1
}

echo "[0/7] Validating source, desktop, security and unit tests..."
bash scripts/configure-zenova-apt-source.sh
bash scripts/validate-desktop.sh
bash scripts/validate-security.sh
python3 -m unittest discover -s tests -v

version="${ZENOVA_PACKAGE_VERSION:-0.1.0~ci}"
output_dir="${1:-$root/dist/iso}"
mkdir -p "$output_dir" "$root/dist/packages" "$root/config/packages.chroot"
output_dir="$(cd "$output_dir" && pwd)"

echo "[1/7] Building the Zenova desktop package..."
bash scripts/build-zenova-deb.sh "$version" "$root/dist/packages"
package="$root/dist/packages/zenova-desktop_${version}_all.deb"
test -s "$package"
dpkg-deb --field "$package" Package Version Architecture

echo "[2/7] Checking runner mount and device-node capabilities..."
bash scripts/diagnose-live-build-runner.sh preflight

echo "[3/7] Preparing a clean live-build workspace..."
# Keep the checked-in config/ tree; remove generated live-build state so stale
# chroot/binary output cannot leak into a new ISO.
lb clean --all
rm -f "$root/config/packages.chroot"/zenova-desktop_*.deb
install -m 0644 "$package" "$root/config/packages.chroot/"

echo "[4/7] Applying the checked-in live-build configuration..."
lb config

echo "[5/7] Bootstrapping and configuring the live system..."
lb bootstrap
bash scripts/diagnose-live-build-runner.sh chroot
lb chroot

audit_output="$(chroot chroot dpkg --audit)"
if [[ -n "$audit_output" ]]; then
  printf '%s\n' "$audit_output" >&2
  echo "BUILD_BLOCKED: dpkg reports incomplete packages in the live system." >&2
  exit 1
fi
chroot chroot apt-get check

for required in \
  chroot/usr/bin/calamares \
  chroot/usr/sbin/wlgreet \
  chroot/usr/bin/swaybg \
  chroot/usr/bin/rsvg-convert \
  chroot/usr/bin/zenova-live-greeter \
  chroot/usr/bin/zenova-live-wlgreet-session \
  chroot/usr/lib/zenova/live_welcome.py \
  chroot/usr/lib/zenova/update_manager.py \
  chroot/etc/calamares/settings.conf \
  chroot/etc/calamares/modules/partition.conf \
  chroot/etc/calamares/modules/unpackfs.conf \
  chroot/etc/calamares/modules/bootloader.conf; do
  [[ -s "$required" ]] || {
    echo "Required live-system file is missing: $required" >&2
    exit 1
  }
done

echo "[6/7] Building the hybrid ISO..."
lb binary

echo "[7/7] Locating the newly generated ISO..."
mapfile -d '' images < <(find "$root" -maxdepth 2 -type f -name '*.iso' \
  ! -path "$output_dir/*" -print0)
if (( ${#images[@]} != 1 )); then
  printf 'Expected exactly one newly generated ISO; found %s.\n' "${#images[@]}" >&2
  printf '%s\n' "${images[@]}" >&2
  exit 1
fi
iso="$output_dir/$(basename "${images[0]}")"
install -m 0644 "${images[0]}" "$iso"

echo "Validating the complete ISO and embedded SquashFS..."
bash scripts/validate-live-iso.sh "$iso"
(
  cd "$output_dir"
  sha256sum "$(basename "$iso")" > SHA256SUMS
  sha256sum --check SHA256SUMS
)

echo "ZENOVA_ISO_BUILD=PASS"
echo "ISO=$iso"
echo "SHA256_MANIFEST=$output_dir/SHA256SUMS"
