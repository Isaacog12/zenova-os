#!/usr/bin/env bash
# Stage-a source validation. Every failure names the exact file and check.
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
trap 'rc=$?; echo "ERROR: validation failed at ${BASH_SOURCE[0]}:$LINENO (exit $rc). Inspect the named check above." >&2; exit "$rc"' ERR

fail() { echo "REQUIREMENT MISSING: $1. Fix: $2" >&2; exit 1; }
[[ -s .zenova-ci.env ]] || fail "central CI configuration" ".zenova-ci.env:1"
# shellcheck disable=SC1091
source .zenova-ci.env
[[ "$ZENOVA_BRANCH" =~ ^[A-Za-z0-9._/-]+$ ]] || fail "valid ZENOVA_BRANCH" ".zenova-ci.env:3"
[[ "$(git branch --show-current 2>/dev/null || printf detached)" == "$ZENOVA_BRANCH" || "${CI_COMMIT_REF_NAME:-}" == "$ZENOVA_BRANCH" || "${GITHUB_REF_NAME:-}" == "$ZENOVA_BRANCH" ]] || fail "CI branch isolation ($ZENOVA_BRANCH)" ".zenova-ci.env:3 and CI branch guard"

for script in scripts/check-build-host.sh scripts/verify-checksum.sh scripts/validate-desktop.sh scripts/validate-security.sh scripts/validate-installer.sh scripts/install-windows-compat.sh scripts/install-android-compat.sh scripts/zenova-hardware-report.sh scripts/diagnose-live-build-runner.sh scripts/validate-ci.sh; do
  [[ -s "$script" ]] || fail "required script $script" "$script"
  bash -n "$script" || fail "shell syntax in $script" "$script"
done
sh -n config/auto/config || fail "live-build config shell syntax" "config/auto/config"
sh -n config/hooks/normal/010-enable-gdm.hook.chroot || fail "GDM hook shell syntax" "config/hooks/normal/010-enable-gdm.hook.chroot"
sh -n config/includes.chroot/usr/local/bin/zenova-wallpaper || fail "wallpaper service shell syntax" "config/includes.chroot/usr/local/bin/zenova-wallpaper"
[[ -s config/package-lists/zenova-base.list.chroot ]] || fail "base package manifest" "config/package-lists/zenova-base.list.chroot"
[[ -s config/package-lists/zenova-desktop.list.chroot ]] || fail "desktop package manifest" "config/package-lists/zenova-desktop.list.chroot"
bash scripts/validate-desktop.sh || fail "GNOME desktop static validation" "scripts/validate-desktop.sh"
bash scripts/validate-security.sh || fail "security baseline validation" "scripts/validate-security.sh"
bash scripts/validate-installer.sh || fail "Calamares/UEFI installer validation" "scripts/validate-installer.sh"

python3 -m compileall -q installer scripts config/includes.chroot/usr/lib/zenova tests || fail "Python syntax validation" "installer/, scripts/, config/includes.chroot/usr/lib/zenova/, tests/"
cmp installer/storage.py config/includes.chroot/usr/lib/zenova/storage.py || fail "installer storage source parity" "installer/storage.py and installed storage.py"
mkdir -p artifacts
python3 -m unittest discover -s tests -v 2>&1 | tee artifacts/test-report.txt || fail "Python unit tests" "tests/"

echo "PASS: Stage-a source validation. Runtime/visual/disk-safety acceptance has NOT been performed."
