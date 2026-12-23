#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
failures=()
mapfile -t entries < <(awk 'NF && $1 !~ /^#/ {print $1}' config/package-lists/zenova-base.list.chroot config/package-lists/zenova-desktop.list.chroot)
mapfile -t packages < <(printf "%s\n" "${entries[@]}" | sort -u)
EXPECTED_UNIQUE_PACKAGES=123
if [[ "${#packages[@]}" -ne "$EXPECTED_UNIQUE_PACKAGES" ]]; then
  echo "ERROR: expected $EXPECTED_UNIQUE_PACKAGES unique package names, found ${#packages[@]}." >&2
  printf 'Unique package names:\n%s\n' "${packages[@]}" >&2
  exit 1
fi
if [[ "$(dpkg --print-architecture)" != amd64 ]]; then
  echo "ERROR: package resolution must run on amd64; got $(dpkg --print-architecture)." >&2
  exit 2
fi

# shellcheck disable=SC1091
# shellcheck source=/etc/os-release
if ! . /etc/os-release || [[ "${VERSION_CODENAME:-}" != trixie ]]; then
  echo "ERROR: package resolution must run in Debian trixie; got ${VERSION_CODENAME:-unknown}." >&2
  exit 2
fi
echo "Checking ${#packages[@]} unique manifest packages (${#entries[@]} total entries) for Debian trixie/amd64..."
for package in "${packages[@]}"; do
  candidate="$(apt-cache policy "$package" 2>/dev/null | awk '/Candidate:/ && !found {candidate=$2; found=1} END {if (found) print candidate}')"
  if [[ -z "$candidate" || "$candidate" == "(none)" ]]; then
    failures+=("$package (no trixie/amd64 candidate)")
  else
    printf 'PASS package %-36s %s\n' "$package" "$candidate"
  fi
done

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
verify_archive() {
  local label="$1" url="$2" expected="$3" output="$4" actual
  echo "Downloading $label..."
  if ! curl --fail --location --retry 3 --retry-delay 2 --silent --show-error "$url" -o "$tmp/$output"; then
    failures+=("$label (download failed)")
    return
  fi
  actual="$(sha256sum "$tmp/$output" | awk '{print $1}')"
  if [[ "$actual" != "$expected" ]]; then
    failures+=("$label (SHA-256 mismatch: expected $expected, got $actual)")
  else
    echo "PASS archive $label SHA-256 $actual"
  fi
}
verify_archive "WhiteSur icon theme 2026-09-10" "https://sourceforge.net/projects/whitesur-icon-theme.mirror/files/2026-09-10/2026-09-10%20source%20code.tar.gz/download" "4138dbfcaed118b2d5550e22a24a2b36eca51ab3573bcf178449ebf9f4ce1f85" "whitesur.tar.gz"
verify_archive "Dash2Dock Lite v50.1" "https://github.com/icedman/dash2dock-lite/releases/download/v50.1/dash2dock-lite%40icedman.github.com.zip" "40df45f7da7672031227b0ea70ab94495c603ab92e373c09a3a1328ad31cfa64" "dash2dock.zip"

if (("${#failures[@]}" > 0)); then
  echo "DEPENDENCY VERIFICATION FAILED:" >&2
  printf ' - %s\n' "${failures[@]}" >&2
  exit 1
fi
echo "PASS: all ${#packages[@]} unique manifest packages have Debian trixie/amd64 candidates; both pinned archives match."
