#!/usr/bin/env bash
# QEMU/loop-device acceptance for the guided free-space transaction.
# This validates the 500 GB disk layout, ESP preflight, preservation checks,
# and live ISO boot with OVMF Secure Boot both enabled and disabled.
set -Eeuo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ISO="${1:-}"
ACCEPTANCE_ISO="${2:-$ISO}"
ART="$ROOT/artifacts/qemu-acceptance"
mkdir -p "$ART"
exec > >(tee "$ART/acceptance.log") 2>&1
fail() { echo "FAIL: $*" >&2; exit 1; }
[[ -s "$ISO" ]] || fail "Pass the built production Zenova ISO as the first argument."
[[ -s "$ACCEPTANCE_ISO" ]] || fail "Pass the test-only Calamares acceptance ISO as the second argument."
for cmd in qemu-system-x86_64 qemu-img losetup parted mkfs.fat mkfs.ntfs sha256sum python3 mount umount tesseract; do
  command -v "$cmd" >/dev/null 2>&1 || fail "Missing required command: $cmd"
done
[[ "$(id -u)" -eq 0 ]] || fail "Run this acceptance script as root."
OVMF_DIR=/usr/share/OVMF
find_ovmf() {
  local name="$1"
  for candidate in "$OVMF_DIR/$name" "$OVMF_DIR/OVMF_$name"; do
    [[ -s "$candidate" ]] && { echo "$candidate"; return 0; }
  done
  find "$OVMF_DIR" -maxdepth 1 -type f -iname "*$name*" -print -quit
}
SECURE_CODE="$(find_ovmf CODE_4M.secboot.fd)"
SECURE_VARS="$(find_ovmf VARS_4M.ms.fd)"
PLAIN_CODE="$(find_ovmf CODE_4M.fd)"
PLAIN_VARS="$(find_ovmf VARS_4M.fd)"
[[ -s "$SECURE_CODE" && -s "$SECURE_VARS" && -s "$PLAIN_CODE" && -s "$PLAIN_VARS" ]] || fail "Could not locate OVMF 4 MiB Secure Boot and non-Secure-Boot firmware templates."
echo "ISO=$ISO"
echo "Secure Boot firmware=$SECURE_CODE"
echo "Non-Secure-Boot firmware=$PLAIN_CODE"

make_disk() {
  local image="$1" loop
  truncate -s 500000000000 "$image"
  loop="$(losetup --find --show --partscan "$image")"
  parted --script "$loop" mklabel gpt
  parted --script "$loop" mkpart ESP fat32 1MiB 101MiB
  parted --script "$loop" set 1 esp on
  parted --script "$loop" mkpart Windows ntfs 101MiB 200105906176B
  partprobe "$loop"
  udevadm settle
  mkfs.fat -F 32 -n SYSTEM "${loop}p1" >/dev/null
  mkfs.ntfs -F -Q -L Windows "${loop}p2" >/dev/null
  echo "$loop"
}
manifest_esp() {
  local mountpoint="$1" output="$2"
  find "$mountpoint" -type f -print0 | sort -z | xargs -0 -r sha256sum > "$output"
}
verify_manifest() {
  local mountpoint="$1" expected="$2" actual="$3"
  manifest_esp "$mountpoint" "$actual"
  diff -u "$expected" "$actual"
}
mount_esp() {
  local device="$1" mountpoint="$2"
  mkdir -p "$mountpoint"
  mount -t vfat "$device" "$mountpoint"
}
unmount_esp() { umount "$1"; }

echo "===== Build 500 GB disk: 100 MiB ESP + 200 GB NTFS + free space ====="
DISK="$(mktemp /tmp/zenova-500g.XXXXXX)"
SMALL_DISK="$DISK.small"
cleanup_disks() {
  for image in "$DISK" "$SMALL_DISK"; do
    losetup -j "$image" 2>/dev/null | cut -d: -f1 | xargs -r losetup -d || true
  done
  rm -f "$DISK" "$SMALL_DISK"
}
trap cleanup_disks EXIT
LOOP="$(make_disk "$DISK")"
ESP="${LOOP}p1"
NTFS="${LOOP}p2"
ESP_MNT="$ART/esp"
mount_esp "$ESP" "$ESP_MNT"
mkdir -p "$ESP_MNT/EFI/Microsoft/Boot" "$ESP_MNT/EFI/OEM" "$ESP_MNT/Boot"
# Deterministic fixture files stand in for pre-existing Windows EFI files.
python3 - "$ESP_MNT" <<'PY'
from pathlib import Path
import sys
root = Path(sys.argv[1])
(root / "EFI/Microsoft/Boot/bootmgfw.efi").write_bytes(b"WINDOWS-BOOT-FIXTURE\n" + bytes(range(256)) * 4096)
(root / "EFI/Microsoft/Boot/BCD").write_bytes(b"WINDOWS-BCD-FIXTURE\n" + bytes(range(255, -1, -1)) * 2048)
(root / "EFI/OEM/vendor.dat").write_bytes(b"OTHER-ESP-FILE\n" * 4096)
(root / "Boot/bootstat.dat").write_bytes(b"BOOT-STATUS-FIXTURE\n" * 2048)
PY
unmount_esp "$ESP_MNT"
sha256sum "$NTFS" | awk '{print $1}' > "$ART/ntfs.before.digest"
mount_esp "$ESP" "$ESP_MNT"
manifest_esp "$ESP_MNT" "$ART/esp.before.sha256"
unmount_esp "$ESP_MNT"
echo "NTFS partition checksum captured before transaction."
echo "EFI/Microsoft and all pre-existing ESP file checksums captured before transaction."

echo "===== Test insufficient ESP capacity: must abort before creating root ====="
# Fill a temporary copy of the ESP with an extra file, preserving the main disk.
cp --sparse=always "$DISK" "$SMALL_DISK"
SMALL_LOOP="$(losetup --find --show --partscan "$SMALL_DISK")"
SMALL_ESP="${SMALL_LOOP}p1"
SMALL_MNT="$ART/esp-small"
mount_esp "$SMALL_ESP" "$SMALL_MNT"
dd if=/dev/zero of="$SMALL_MNT/esp-capacity-test.bin" bs=1M count=90 status=none
sync
unmount_esp "$SMALL_MNT"
SMALL_BEFORE="$(lsblk -nrpo NAME,TYPE "$SMALL_LOOP" | awk '$2=="part"{n++} END{print n+0}')"
set +e
python3 - "$ROOT" "$SMALL_LOOP" >"$ART/esp-too-small.log" 2>&1 <<'PY'
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from installer.zenova_storage import inspect_disks, prepare_free_space
disk = next(d for d in inspect_disks() if d["path"] == sys.argv[2])
if not 95 * 1024**2 <= disk["partitions"][0]["size"] <= 105 * 1024**2:
    raise SystemExit("The EFI System Partition is not approximately 100 MiB.")
if not 199_000_000_000 <= disk["partitions"][1]["size"] <= 201_000_000_000:
    raise SystemExit("The Windows NTFS partition is not approximately 200 GB.")
if not disk["free"] or max(item["size_bytes"] for item in disk["free"]) < 250_000_000_000:
    raise SystemExit("The disk does not retain the expected large unallocated area.")
extent = max(disk["free"], key=lambda item: item["size_bytes"])
prepare_free_space(sys.argv[2], extent["start"], extent["end"])
PY
SMALL_RC=$?
set -e
[[ "$SMALL_RC" -ne 0 ]] || fail "Insufficient ESP space was incorrectly accepted."
grep -Eqi "only .* MiB free|needs at least" "$ART/esp-too-small.log" || fail "Insufficient-ESP abort did not explain the reason."
SMALL_AFTER="$(lsblk -nrpo NAME,TYPE "$SMALL_LOOP" | awk '$2=="part"{n++} END{print n+0}')"
[[ "$SMALL_BEFORE" -eq "$SMALL_AFTER" ]] || fail "A partition was created despite insufficient ESP capacity."
losetup -d "$SMALL_LOOP"
echo "PASS: low-space ESP aborts before any partition is created."

echo "===== Run guided free-space partition transaction on the 500 GiB disk ====="
python3 - "$ROOT" "$LOOP" >"$ART/partition-transaction.log" 2>&1 <<'PY'
import sys
sys.path.insert(0, sys.argv[1])
from installer.zenova_storage import inspect_disks, prepare_free_space
disk = next(d for d in inspect_disks() if d["path"] == sys.argv[2])
if disk["size_bytes"] < 490_000_000_000:
    raise SystemExit("Disk is not approximately 500 GiB.")
if len(disk["partitions"]) != 2 or disk["partitions"][1]["fstype"] != "ntfs":
    raise SystemExit("Expected exactly the ESP and the pre-existing NTFS partition.")
extent = max(disk["free"], key=lambda item: item["size_bytes"])
plan = prepare_free_space(sys.argv[2], extent["start"], extent["end"])
print("ROOT_DEVICE=" + plan["root"]["device"])
print("EFI_DEVICE=" + plan["efi"]["device"])
print("EFI_MOUNTPOINT=" + plan["efi"]["mountPoint"])
print(plan["safety"])
PY
cat "$ART/partition-transaction.log"
[[ "$(lsblk -nrpo FSTYPE "$NTFS")" == "ntfs" ]] || fail "NTFS filesystem type changed."
[[ "$(sha256sum "$NTFS" | awk '{print $1}')" == "$(cat "$ART/ntfs.before.digest")" ]] || fail "NTFS partition checksum changed after the partition transaction."
mount_esp "$ESP" "$ESP_MNT"
verify_manifest "$ESP_MNT" "$ART/esp.before.sha256" "$ART/esp.after-partition.sha256"
unmount_esp "$ESP_MNT"
echo "PASS: NTFS partition and every pre-existing ESP file are byte-for-byte unchanged after partition creation."

losetup -d "$LOOP"
udevadm settle

boot_vm() {
  local mode="$1" code="$2" vars_template="$3"
  local vars="$ART/ovmf-$mode-vars.fd"
  local monitor="$ART/monitor-$mode.sock" screenshot="$ART/boot-$mode.ppm" serial="$ART/serial-$mode.log"
  local dockshot="$ART/dock-$mode.ppm" launchshot="$ART/launchpad-$mode.ppm" filesshot="$ART/files-sidebar-$mode.ppm"
  cp "$vars_template" "$vars"
  rm -f "$monitor" "$screenshot" "$serial"
  echo "===== QEMU live ISO boot: Secure Boot $mode ====="
  qemu-system-x86_64 \
    -machine q35,smm=on \
    -drive if=pflash,format=raw,unit=0,readonly=on,file="$code" \
    -drive if=pflash,format=raw,unit=1,file="$vars" \
    -m 4096 -smp 2 -cpu max \
    -cdrom "$ISO" \
    -drive file="$DISK",format=raw,if=virtio,readonly=on \
    -boot order=d,menu=off -display none -serial "file:$serial" \
    -monitor "unix:$monitor,server,nowait" \
    -no-reboot -no-shutdown >"$ART/qemu-$mode.stdout.log" 2>&1 &
  local pid=$!
  for _ in $(seq 1 120); do
    kill -0 "$pid" 2>/dev/null || { cat "$ART/qemu-$mode.stdout.log"; fail "QEMU exited before the boot screenshot for Secure Boot $mode."; }
    [[ -S "$monitor" ]] && break
    sleep 1
  done
  [[ -S "$monitor" ]] || fail "QEMU monitor did not become available for Secure Boot $mode."
  sleep 180
  kill -0 "$pid" 2>/dev/null || fail "QEMU exited during live boot for Secure Boot $mode."
  python3 - "$monitor" "$screenshot" "$dockshot" "$launchshot" "$filesshot" <<'PY'
import socket, sys, time
sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
sock.settimeout(5)
sock.connect(sys.argv[1])
time.sleep(.5)
try:
    sock.recv(65536)
except TimeoutError:
    pass
def command(value, delay=2):
    sock.sendall((value + "\n").encode())
    time.sleep(delay)
command("screendump " + sys.argv[2], 3)
command("sendkey alt-f4", 3)
command("mouse_move 512 767 0", 3)
command("screendump " + sys.argv[3], 3)
command("sendkey super+a", 12)
command("screendump " + sys.argv[4], 3)
command("sendkey esc", 2)
command("sendkey super", 2)
for key in ("f", "i", "l", "e", "s"):
    command("sendkey " + key, .25)
command("sendkey ret", 15)
command("screendump " + sys.argv[5], 3)
command("quit", 1)
sock.close()
PY
  wait "$pid" || true
  [[ -s "$screenshot" ]] || fail "No VM screenshot captured for Secure Boot $mode."
  python3 - "$screenshot" <<'PY'
from pathlib import Path
import sys
p = Path(sys.argv[1])
data = p.read_bytes()
if len(data) < 10000 or not data.startswith(b"P6"):
    raise SystemExit("QEMU screenshot is missing or invalid.")
print(f"Captured {p.name}: {len(data)} bytes")
PY
  tesseract "$screenshot" "$ART/boot-$mode" >/dev/null 2>&1 || fail "Could not OCR the QEMU screen for Secure Boot $mode."
  grep -Eiq "Install Zenova|Choose where Zenova should be installed|Free space" "$ART/boot-$mode.txt" || fail "The Zenova live installer UI was not visible in the Secure Boot $mode VM screenshot."
  echo "PASS: Zenova live installer UI detected with Secure Boot $mode."
  for shot in "$dockshot" "$launchshot" "$filesshot"; do
    [[ -s "$shot" ]] || fail "Missing desktop icon acceptance screenshot: $shot"
  done
  python3 - "$dockshot" <<'PY'
from pathlib import Path
import re, sys
data = Path(sys.argv[1]).read_bytes()
match = re.match(rb"P6\s+(\d+)\s+(\d+)\s+(\d+)\s", data)
if not match:
    raise SystemExit("Dock screenshot is not a valid PPM image.")
width, height, maxval = map(int, match.groups())
pixels = data[match.end():]
if len(pixels) < width * height * 3:
    raise SystemExit("Dock screenshot pixel data is truncated.")
start = int(height * .78) * width * 3
band = pixels[start:]
sampled = [tuple(band[i:i+3]) for i in range(0, len(band)-2, 9)]
bright = sum(1 for rgb in sampled if min(rgb) > 190)
if len(set(sampled)) < 25 or bright < 20:
    raise SystemExit("Dock screenshot does not contain enough rendered icon artwork.")
PY
  tesseract "$launchshot" "$ART/launchpad-$mode" >/dev/null 2>&1 || fail "Could not OCR Launchpad screenshot for Secure Boot $mode."
  grep -Eiq "Launchpad" "$ART/launchpad-$mode.txt" || fail "Launchpad app icon/label is missing from the app grid."
  grep -Eiq "Files" "$ART/launchpad-$mode.txt" || fail "Launchpad screenshot is missing the Files app label."
  grep -Eiq "Terminal" "$ART/launchpad-$mode.txt" || fail "Launchpad screenshot is missing the Terminal app label."
  grep -Eiq "Settings" "$ART/launchpad-$mode.txt" || fail "Launchpad screenshot is missing the Settings app label."
  grep -Eiq "Software" "$ART/launchpad-$mode.txt" || fail "Launchpad screenshot is missing the Software app label."
  tesseract "$filesshot" "$ART/files-sidebar-$mode" >/dev/null 2>&1 || fail "Could not OCR Files sidebar screenshot for Secure Boot $mode."
  grep -Eiq "Home" "$ART/files-sidebar-$mode.txt" || fail "Files sidebar screenshot is missing Home."
  grep -Eiq "Trash" "$ART/files-sidebar-$mode.txt" || fail "Files sidebar screenshot is missing Trash."
  echo "PASS: dock, Launchpad and Files sidebar screenshots captured for Secure Boot $mode."
}

boot_vm on "$SECURE_CODE" "$SECURE_VARS"
boot_vm off "$PLAIN_CODE" "$PLAIN_VARS"

echo "===== Re-check preservation after both QEMU boots ====="
LOOP="$(losetup --find --show --partscan "$DISK")"
udevadm settle
NTFS="${LOOP}p2"
ESP="${LOOP}p1"
[[ "$(sha256sum "$NTFS" | awk '{print $1}')" == "$(cat "$ART/ntfs.before.digest")" ]] || fail "NTFS partition checksum changed after the QEMU boot matrix."
mount_esp "$ESP" "$ESP_MNT"
verify_manifest "$ESP_MNT" "$ART/esp.before.sha256" "$ART/esp.after-qemu.sha256"
unmount_esp "$ESP_MNT"
losetup -d "$LOOP"
echo "PASS: NTFS and pre-existing EFI files remain unchanged after both QEMU boot modes."
sudo bash "$ROOT/scripts/qemu-installed-acceptance.sh" "$ACCEPTANCE_ISO" "$ART"
echo "ACCEPTANCE_RESULT=PASS"
echo "PASS: full Calamares install, installed-disk Secure Boot boots, EFI/fstab and preservation checks completed."
