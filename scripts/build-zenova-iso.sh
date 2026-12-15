#!/usr/bin/env bash
# Reproducible entry point for a clean Zenova live ISO build.
set -Eeuo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"

if [[ "$(id -u)" -ne 0 ]]; then
  echo "Run this script as root (for example: sudo bash scripts/build-zenova-iso.sh)." >&2
  exit 1
fi

for command in lb debootstrap xorriso unsquashfs dpkg-deb dpkg sha256sum df awk find; do
  command -v "$command" >/dev/null 2>&1 || {
    echo "Missing ISO build dependency: $command" >&2
    exit 1
  }
done

workspace="${ZENOVA_BUILD_WORKSPACE:-$root}"
minimum_gib="${ZENOVA_MIN_BUILD_FREE_GIB:-32}"
available_bytes="$(df -PB1 "$workspace" | awk 'NR == 2 { print $4 }')"
required_bytes="$((minimum_gib * 1024 * 1024 * 1024))"
if [[ ! "$available_bytes" =~ ^[0-9]+$ ]] || (( available_bytes < required_bytes )); then
  echo "BUILD_BLOCKED: need at least ${minimum_gib} GiB free on $workspace before building Zenova." >&2
  df -h "$workspace" >&2 || true
  exit 1
fi

test -s config/auto/config
test -s config/package-lists/zenova-base.list.chroot
test -s config/package-lists/zenova-desktop.list.chroot

version="${ZENOVA_PACKAGE_VERSION:-0.1.0~ci}"
output_dir="${1:-$root/dist/iso}"
mkdir -p "$output_dir" "$root/dist/packages" "$root/config/packages.chroot"

echo "[1/6] Building the Zenova desktop package..."
bash scripts/build-zenova-deb.sh "$version" "$root/dist/packages"
package="$root/dist/packages/zenova-desktop_${version}_all.deb"
test -s "$package"
dpkg-deb --field "$package" Package Version Architecture

echo "[2/6] Preparing a clean live-build workspace..."
# Keep the checked-in config/ tree; remove generated live-build state so stale
# chroot/binary output cannot leak into a new ISO.
lb clean --all
rm -f "$root/config/packages.chroot"/zenova-desktop_*.deb
install -m 0644 "$package" "$root/config/packages.chroot/"

echo "[3/6] Applying the checked-in live-build configuration..."
lb config

echo "[4/6] Building the live system and hybrid ISO..."
lb build

echo "[5/6] Locating the newly generated ISO..."
mapfile -d '' images < <(find "$root" -maxdepth 2 -type f -name '*.iso' \
  ! -path "$output_dir/*" -print0)
if (( ${#images[@]} != 1 )); then
  printf 'Expected exactly one newly generated ISO; found %s.\n' "${#images[@]}" >&2
  printf '%s\n' "${images[@]}" >&2
  exit 1
fi
iso="$output_dir/$(basename "${images[0]}")"
install -m 0644 "${images[0]}" "$iso"

echo "[6/6] Validating the complete ISO and embedded SquashFS..."
bash scripts/validate-live-iso.sh "$iso"
(
  cd "$output_dir"
  sha256sum "$(basename "$iso")" > SHA256SUMS
  sha256sum --check SHA256SUMS
)

echo "ZENOVA_ISO_BUILD=PASS"
echo "ISO=$iso"
echo "SHA256_MANIFEST=$output_dir/SHA256SUMS"
