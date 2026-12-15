#!/usr/bin/env bash
# Diagnose device-node and mount access before live-build enters package configuration.
set -u

ROOT="${1:-chroot}"
section() { printf '\n===== %s =====\n' "$1"; }

if [ "$ROOT" = "preflight" ]; then
  section "Live-build capability preflight"
  workspace="${ZENOVA_BUILD_WORKSPACE:-/work}"
  [[ -d "$workspace" ]] || workspace="$PWD"
  minimum_gib="${ZENOVA_MIN_BUILD_FREE_GIB:-40}"
  available_bytes="$(df -PB1 "$workspace" | awk 'NR == 2 { print $4 }')"
  required_bytes="$((minimum_gib * 1024 * 1024 * 1024))"
  printf 'BUILD_WORKSPACE=%s\\nFREE_BYTES=%s\\nREQUIRED_BYTES=%s\\n' "$workspace" "$available_bytes" "$required_bytes"
  if [[ ! "$available_bytes" =~ ^[0-9]+$ ]] || (( available_bytes < required_bytes )); then
    echo "BUILD_BLOCKED: at least ${minimum_gib} GiB free space is required on the build workspace before live-build starts." >&2
    df -h "$workspace" >&2 || true
    exit 1
  fi
  echo "BUILD_DISK_SPACE=OK"
  if ! command -v unshare >/dev/null 2>&1 || ! command -v mount >/dev/null 2>&1 || ! command -v umount >/dev/null 2>&1; then
    echo "BUILD_BLOCKED: unshare, mount and umount are required for the live-build preflight." >&2
    exit 1
  fi
  probe="$(mktemp -d)"
  cleanup() { rmdir "$probe" 2>/dev/null || true; }
  trap cleanup EXIT
  if ! unshare --mount --fork sh -c 'mount -t tmpfs tmpfs "$1" && umount "$1"' sh "$probe" >/dev/null 2>&1; then
    echo "BUILD_BLOCKED: the runner cannot create and remove a temporary mount in a private mount namespace; live-build/debootstrap may fail." >&2
    exit 1
  fi
  echo "PRIVATE_MOUNT_PROBE=OK"
  if [ ! -c /dev/null ] || [ ! -w /dev/null ] || ! ( : > /dev/null ) 2>/dev/null; then
    echo "BUILD_BLOCKED: host /dev/null is missing or not writable." >&2
    exit 1
  fi
  echo "HOST_DEV_NULL=OK"
  echo "Runner has passed the live-build capability preflight."
  exit 0
fi

section "Runner identity"
printf 'CI_RUNNER_DESCRIPTION=%s\n' "${CI_RUNNER_DESCRIPTION:-unknown}"
printf 'CI_RUNNER_TAGS=%s\n' "${CI_RUNNER_TAGS:-unknown}"
printf 'container='
if [ -f /.dockerenv ]; then echo docker; else echo unknown; fi
uname -a

section "Host /dev/null"
ls -l /dev/null 2>&1 || true
stat -c 'type=%F mode=%a major_minor=%t:%T owner=%U:%G' /dev/null 2>&1 || true
if [ -c /dev/null ] && [ -w /dev/null ] && ( : > /dev/null ) 2>/dev/null; then
  echo "HOST_DEV_NULL=OK"
else
  echo "HOST_DEV_NULL=FAILED"
fi

section "Host /dev/pts"
ls -ld /dev/pts /dev/ptmx 2>&1 || true
findmnt -T /dev/pts 2>&1 || true
if [ -r /dev/ptmx ] && [ -w /dev/ptmx ]; then
  echo "HOST_PTMX_ACCESS=OK"
else
  echo "HOST_PTMX_ACCESS=FAILED"
fi

section "Live-build chroot device nodes: $ROOT"
if [ -d "$ROOT" ]; then
  for node in null zero random urandom tty ptmx; do
    if [ -e "$ROOT/dev/$node" ] || [ -L "$ROOT/dev/$node" ]; then
      ls -l "$ROOT/dev/$node" 2>&1 || true
      stat -c "$node: type=%F mode=%a major_minor=%t:%T owner=%U:%G" "$ROOT/dev/$node" 2>&1 || true
    else
      echo "$node: MISSING"
    fi
  done
  if [ -d "$ROOT/dev/pts" ]; then
    ls -ld "$ROOT/dev/pts"
    findmnt -T "$ROOT/dev/pts" 2>&1 || true
  else
    echo "chroot /dev/pts: MISSING"
  fi
else
  echo "CHROOT_DIRECTORY_NOT_PRESENT"
fi

section "Filesystem mount options for chroot /dev/null"
if [ -e "$ROOT/dev/null" ]; then
  findmnt -no TARGET,OPTIONS -T "$ROOT/dev/null" 2>&1 || true
  if findmnt -no OPTIONS -T "$ROOT/dev/null" 2>/dev/null | tr ',' '\n' | grep -qx nodev; then
    echo "CHROOT_FILESYSTEM_NODEV=YES"
  else
    echo "CHROOT_FILESYSTEM_NODEV=NO_OR_UNKNOWN"
  fi
fi

section "Mount capability probe (non-destructive)"
if command -v unshare >/dev/null 2>&1; then
  if unshare --mount true >/dev/null 2>&1; then
    echo "MOUNT_NAMESPACE=AVAILABLE"
  else
    echo "MOUNT_NAMESPACE=DENIED"
  fi
else
  echo "MOUNT_NAMESPACE=UNTESTED (unshare unavailable)"
fi

echo
if [ -d "$ROOT" ]; then
  section "Required writable null device"
  if [ ! -c "$ROOT/dev/null" ]; then
    echo "BUILD_BLOCKED: $ROOT/dev/null is missing or is not a character device." >&2
    exit 1
  fi
  if ! ( : > "$ROOT/dev/null" ) 2>/dev/null; then
    echo "BUILD_BLOCKED: $ROOT/dev/null is not writable; package post-install scripts may fail." >&2
    exit 1
  fi
  echo "CHROOT_DEV_NULL=OK"
fi

echo "Diagnostic completed."
