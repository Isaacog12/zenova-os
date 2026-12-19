#!/usr/bin/env bash
# Fast, source-only CI gate. VM/ISO acceptance is intentionally a separate stage.
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
rc=0
trap 'rc=$?; echo "ERROR: validation failed at ${BASH_SOURCE[0]}:${LINENO} (exit ${rc})." >&2; exit "$rc"' ERR

fail() { echo "REQUIREMENT MISSING: $1. Fix: $2" >&2; exit 1; }
[[ -s .zenova-ci.env ]] || fail "central CI configuration" ".zenova-ci.env:1"

# shellcheck disable=SC1091
# shellcheck source=.zenova-ci.env
source .zenova-ci.env
[[ "${ZENOVA_BRANCH:-}" =~ ^[A-Za-z0-9._/-]+$ ]] || fail "valid ZENOVA_BRANCH" ".zenova-ci.env:3"
CURRENT_BRANCH="${GITHUB_HEAD_REF:-${GITHUB_REF_NAME:-${CI_COMMIT_REF_NAME:-$(git branch --show-current 2>/dev/null || true)}}}"
if [[ -n "$CURRENT_BRANCH" && "$CURRENT_BRANCH" != "$ZENOVA_BRANCH" ]]; then
  fail "branch isolation (expected $ZENOVA_BRANCH, found $CURRENT_BRANCH)" ".zenova-ci.env:3"
fi

mkdir -p artifacts
for script in scripts/check-build-host.sh scripts/verify-checksum.sh scripts/validate-desktop.sh scripts/validate-security.sh scripts/validate-installer.sh scripts/install-windows-compat.sh scripts/install-android-compat.sh scripts/zenova-hardware-report.sh scripts/diagnose-live-build-runner.sh scripts/collect-failure.sh scripts/validate-ci.sh scripts/qemu-acceptance.sh scripts/qemu-installed-acceptance.sh scripts/install-whitesur-icons.sh scripts/prepare-qemu-acceptance-iso.sh scripts/audit-iso-icons.sh scripts/validate-icons.sh; do
  [[ -s "$script" ]] || fail "required script $script" "$script"
  bash -n "$script" || fail "shell syntax in $script" "$script"
done
sh -n config/auto/config || fail "live-build config shell syntax" "config/auto/config"
sh -n config/hooks/normal/010-enable-gdm.hook.chroot || fail "GDM hook shell syntax" "config/hooks/normal/010-enable-gdm.hook.chroot"
sh -n config/includes.chroot/usr/local/bin/zenova-wallpaper || fail "wallpaper service shell syntax" "config/includes.chroot/usr/local/bin/zenova-wallpaper"
bash -n config/includes.chroot/usr/local/sbin/zenova-grub-install || fail "signed GRUB installer wrapper syntax" "config/includes.chroot/usr/local/sbin/zenova-grub-install"
python3 -c 'import yaml' || fail "PyYAML dependency" "install python3-yaml"
[[ -s config/package-lists/zenova-base.list.chroot ]] || fail "base package manifest" "config/package-lists/zenova-base.list.chroot"
[[ -s config/package-lists/zenova-desktop.list.chroot ]] || fail "desktop package manifest" "config/package-lists/zenova-desktop.list.chroot"

bash scripts/validate-desktop.sh || fail "GNOME desktop static validation" "scripts/validate-desktop.sh"

# Preserve and expose every security check result in the CI log and artifacts.
if ! bash scripts/validate-security.sh 2>&1 | tee artifacts/security-validation.log; then
  fail "security baseline validation (see artifacts/security-validation.log)" "scripts/validate-security.sh"
fi

bash scripts/validate-installer.sh || fail "Calamares/UEFI/free-space validation" "scripts/validate-installer.sh"
python3 -m py_compile scripts/audit-icons.py tests/qemu-acceptance/zenova-qemu-acceptance.py || fail "icon or QEMU acceptance Python syntax" "scripts/audit-icons.py and tests/qemu-acceptance/zenova-qemu-acceptance.py"
python3 -c 'import yaml; [yaml.safe_load(open(p, encoding="utf-8")) for p in ("tests/qemu-acceptance/settings.conf", "tests/qemu-acceptance/shellprocess-acceptance-user.conf", "tests/qemu-acceptance/shellprocess-acceptance-cleanup.conf")]' || fail "QEMU Calamares YAML configuration" "tests/qemu-acceptance/*.conf"
python3 -m compileall -q installer scripts config/includes.chroot/usr/lib/zenova config/includes.chroot/usr/local/share/zenova tests || fail "Python syntax validation" "installer/, scripts/, config/includes.chroot/usr/lib/zenova/, tests/"
python3 -m py_compile installer/zenova-partition-prepare || fail "partition helper Python syntax" "installer/zenova-partition-prepare"
cmp installer/storage.py config/includes.chroot/usr/lib/zenova/storage.py || fail "installer storage source parity" "installer/storage.py and installed storage.py"
cmp installer/zenova_storage.py config/includes.chroot/usr/local/share/zenova/zenova_storage.py || fail "guided storage source parity" "installer/zenova_storage.py and live image copy"
cmp installer/zenova_disk_picker.py config/includes.chroot/usr/local/share/zenova/zenova_disk_picker.py || fail "disk picker source parity" "installer/zenova_disk_picker.py and live image copy"
cmp scripts/install-whitesur-icons.sh config/includes.chroot/usr/local/bin/zenova-install-icon-theme || fail "WhiteSur installer source parity" "scripts/install-whitesur-icons.sh and live image copy"
bash scripts/validate-icons.sh || fail "WhiteSur icon theme static validation" "scripts/validate-icons.sh"
for test_file in tests/qemu-acceptance/settings.conf tests/qemu-acceptance/shellprocess-acceptance-user.conf tests/qemu-acceptance/shellprocess-acceptance-cleanup.conf tests/qemu-acceptance/zenova-qemu-acceptance.desktop tests/qemu-acceptance/60-zenova-qemu-acceptance.rules; do
  [[ -s "$test_file" ]] || fail "QEMU-only Calamares acceptance fixture $test_file" "$test_file"
done
! grep -Rql 'zenova-qemu-acceptance' config/includes.chroot config/hooks || fail "production chroot must not contain the test-only Calamares automation hook" "keep all unattended-install fixtures under tests/qemu-acceptance/"
cmp installer/zenova-partition-prepare config/includes.chroot/usr/local/share/zenova/zenova-partition-prepare || fail "partition helper source parity" "installer/zenova-partition-prepare and live image copy"
cmp installer/calamares-zenova-partition/main.py config/includes.chroot/usr/local/share/zenova/calamares-zenova-partition/main.py || fail "Calamares job source parity" "Calamares module source and live image copy"
cmp installer/calamares-zenova-partition/module.desc config/includes.chroot/usr/local/share/zenova/calamares-zenova-partition/module.desc || fail "Calamares module descriptor parity" "module.desc and live image copy"
python3 -m unittest discover -s tests -v 2>&1 | tee artifacts/test-report.txt || fail "Python unit tests" "tests/"

echo "PASS: fast source validation. No ISO build, QEMU boot, disk write, or visual acceptance was performed."
