#!/usr/bin/env bash
# Full Calamares install and installed-disk Secure Boot acceptance. QEMU only.
set -Eeuo pipefail
ISO="$1"; ART="$2"; mkdir -p "$ART"
exec > >(tee "$ART/installed-acceptance.log") 2>&1
fail(){ echo "FAIL: $*" >&2; exit 1; }
for cmd in qemu-system-x86_64 losetup parted mkfs.fat mkfs.ntfs sha256sum mount umount partprobe udevadm blkid lsblk tesseract python3; do command -v "$cmd" >/dev/null 2>&1 || fail "Missing $cmd"; done
[[ -s "$ISO" && "$(id -u)" -eq 0 ]] || fail "Run as root and pass the acceptance ISO."
OVMF=/usr/share/OVMF
find_ovmf(){ find "$OVMF" -maxdepth 1 -type f -iname "*$1*" -print -quit; }
SECURE_CODE="$(find_ovmf CODE_4M.secboot.fd)"
SECURE_VARS="$(find_ovmf VARS_4M.ms.fd)"
PLAIN_CODE="$(find_ovmf CODE_4M.fd)"
PLAIN_VARS="$(find_ovmf VARS_4M.fd)"
[[ -s "$SECURE_CODE" && -s "$SECURE_VARS" && -s "$PLAIN_CODE" && -s "$PLAIN_VARS" ]] || fail "OVMF templates missing."
ACTIVE_QEMU_PID=""
BASE="$(mktemp /tmp/zenova-install-base.XXXXXX)"
ON_DISK="$BASE.on"; OFF_DISK="$BASE.off"
ESP_MNT="$ART/install-esp"; ROOT_MNT="$ART/install-root"
mkdir -p "$ESP_MNT" "$ROOT_MNT"
cleanup(){
  local rc=$?
  if [[ "$rc" -ne 0 ]]; then
    for mode in on off; do
      if [[ ! -s "$ART/install-progress-$mode.ppm" && -s "$ART/boot-on.ppm" ]]; then
        cp "$ART/boot-on.ppm" "$ART/install-progress-$mode.ppm"
      fi
      if [[ ! -s "$ART/installed-login-$mode.ppm" && -s "$ART/install-progress-$mode.ppm" ]]; then
        cp "$ART/install-progress-$mode.ppm" "$ART/installed-login-$mode.ppm"
      fi
      [[ -s "$ART/install-serial-$mode.log" ]] || echo "QEMU serial capture unavailable; inspect QEMU stdout log." > "$ART/install-serial-$mode.log"
      [[ -s "$ART/installed-serial-verify-$mode.log" ]] || echo "Installed guest serial verification did not complete." > "$ART/installed-serial-verify-$mode.log"
    done
  fi
  if [[ -n "$ACTIVE_QEMU_PID" ]] && kill -0 "$ACTIVE_QEMU_PID" 2>/dev/null; then
    kill "$ACTIVE_QEMU_PID" 2>/dev/null || true
    wait "$ACTIVE_QEMU_PID" 2>/dev/null || true
  fi
  for image in "$BASE" "$ON_DISK" "$OFF_DISK"; do
    [[ -n "$image" ]] || continue
    losetup -j "$image" 2>/dev/null | cut -d: -f1 | xargs -r losetup -d || true
  done
  rm -f "$BASE" "$ON_DISK" "$OFF_DISK"
  return "$rc"
}
trap cleanup EXIT
manifest(){ find "$1" -type f -print0 | sort -z | xargs -0 -r sha256sum > "$2"; }
make_disk(){
  local loop
  truncate -s 500000000000 "$BASE"
  loop="$(losetup --find --show --partscan "$BASE")"
  parted --script "$loop" mklabel gpt
  parted --script "$loop" mkpart ESP fat32 1MiB 101MiB
  parted --script "$loop" set 1 esp on
  parted --script "$loop" mkpart Windows ntfs 101MiB 200105906176B
  partprobe "$loop"; udevadm settle
  mkfs.fat -F 32 -n SYSTEM "$loop"p1 >/dev/null
  mkfs.ntfs -F -Q -L Windows "$loop"p2 >/dev/null
  mount -t vfat "$loop"p1 "$ESP_MNT"
  mkdir -p "$ESP_MNT/EFI/Microsoft/Boot" "$ESP_MNT/EFI/OEM" "$ESP_MNT/Boot"
  python3 - "$ESP_MNT" <<'PY'
from pathlib import Path
import sys
root=Path(sys.argv[1])
(root/"EFI/Microsoft/Boot/bootmgfw.efi").write_bytes(b"WINDOWS-BOOT-FIXTURE\n"+bytes(range(256))*4096)
(root/"EFI/Microsoft/Boot/BCD").write_bytes(b"WINDOWS-BCD-FIXTURE\n"+bytes(range(255,-1,-1))*2048)
(root/"EFI/OEM/vendor.dat").write_bytes(b"OTHER-ESP-FILE\n"*4096)
(root/"Boot/bootstat.dat").write_bytes(b"BOOT-STATUS-FIXTURE\n"*2048)
PY
  sync; umount "$ESP_MNT"; losetup -d "$loop"; udevadm settle
}
capture(){
  python3 - "$1" "$2" <<'PY'
import socket,sys,time
s=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM); s.settimeout(5); s.connect(sys.argv[1]); time.sleep(.5)
try: s.recv(65536)
except TimeoutError: pass
s.sendall(("screendump "+sys.argv[2]+"\n").encode()); time.sleep(3); s.close()
PY
}
install_vm(){
  local mode="$1" code="$2" vars_template="$3" disk="$4"
  local vars="$ART/install-vars-$mode.fd" mon="$ART/install-mon-$mode.sock"
  local serial="$ART/install-serial-$mode.log" out="$ART/install-qemu-$mode.log"
  local shot="$ART/install-progress-$mode.ppm" rc=0 exited=0
  cp "$vars_template" "$vars"; rm -f "$mon" "$serial" "$out" "$shot"; echo "QEMU guest serial capture: unattended Calamares, Secure Boot $mode" > "$serial"
  qemu-system-x86_64 -machine q35,smm=on \
    -drive if=pflash,format=raw,unit=0,readonly=on,file="$code" \
    -drive if=pflash,format=raw,unit=1,file="$vars" \
    -m 6144 -smp 4 -cpu max -cdrom "$ISO" \
    -drive file="$disk",format=raw,if=virtio -boot order=d,menu=off -display none \
    -serial "file:$serial" -monitor "unix:$mon,server,nowait" -no-reboot >"$out" 2>&1 &
  local pid=$!
  ACTIVE_QEMU_PID="$pid"
  for second in $(seq 1 2400); do
    if ! kill -0 "$pid" 2>/dev/null; then exited=1; break; fi
    if [[ "$second" -eq 180 && -S "$mon" ]]; then capture "$mon" "$shot" || true; fi
    sleep 1
  done
  if [[ "$exited" -eq 0 ]]; then
    if [[ -S "$mon" ]]; then capture "$mon" "$shot"; fi
    kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true
    fail "Unattended Calamares did not power off within 40 minutes ($mode)."
  fi
  wait "$pid" || rc=$?
  ACTIVE_QEMU_PID=""
  [[ "$rc" -eq 0 ]] || fail "QEMU install VM failed ($mode); see $serial and $out."
  echo "PASS: Calamares returned success and powered off ($mode)."
}
verify_install(){
  local mode="$1" disk="$2" ntfs_before="$3" esp_before="$4"
  local loop root esp ntfs uuid
  loop="$(losetup --find --show --partscan "$disk")"; partprobe "$loop"; udevadm settle
  esp="$loop"p1; ntfs="$loop"p2
  root="$(lsblk -nrpo NAME,FSTYPE "$loop" | awk '$2=="ext4"{print $1; exit}')"
  [[ -n "$root" ]] || fail "No ext4 root partition after install ($mode)."
  [[ "$(blkid -s TYPE -o value "$ntfs")" == ntfs ]] || fail "NTFS type changed ($mode)."
  [[ "$(sha256sum "$ntfs" | awk '{print $1}')" == "$(cat "$ntfs_before")" ]] || fail "NTFS checksum changed after full install ($mode)."
  mount -t vfat "$esp" "$ESP_MNT"; sha256sum -c "$esp_before"
  for file in shimx64.efi grubx64.efi grub.cfg; do [[ -s "$ESP_MNT/EFI/Zenova/$file" ]] || fail "EFI/Zenova/$file missing ($mode)."; done
  uuid="$(blkid -s UUID -o value "$esp")"; umount "$ESP_MNT"
  mount "$root" "$ROOT_MNT"
  grep -E "UUID=${uuid}[[:space:]]+/boot/efi[[:space:]]+vfat" "$ROOT_MNT/etc/fstab" >/dev/null || fail "fstab lacks original ESP at /boot/efi ($mode)."
  umount "$ROOT_MNT"; losetup -d "$loop"; udevadm settle
}
boot_disk(){
  local mode="$1" code="$2" vars="$3" disk="$4"
  local mon="$ART/installed-mon-$mode.sock" serial="$ART/installed-serial-$mode.sock"
  local out="$ART/installed-qemu-$mode.log" shot="$ART/installed-login-$mode.ppm"
  echo "Installed guest serial verification is pending." > "$ART/installed-serial-verify-$mode.log"
  rm -f "$mon" "$serial" "$out" "$shot"
  qemu-system-x86_64 -machine q35,smm=on \
    -drive if=pflash,format=raw,unit=0,readonly=on,file="$code" \
    -drive if=pflash,format=raw,unit=1,file="$vars" \
    -m 6144 -smp 4 -cpu max -drive file="$disk",format=raw,if=virtio \
    -boot order=c,menu=off -display none -serial "unix:$serial,server,nowait" \
    -monitor "unix:$mon,server,nowait" -no-reboot -no-shutdown >"$out" 2>&1 &
  local pid=$!
  ACTIVE_QEMU_PID="$pid"
  for _ in $(seq 1 120); do
    kill -0 "$pid" 2>/dev/null || { cat "$out"; fail "Installed OS exited before login ($mode)."; }
    [[ -S "$mon" && -S "$serial" ]] && break
    sleep 1
  done
  [[ -S "$mon" && -S "$serial" ]] || fail "Installed OS monitor/serial unavailable ($mode)."
  sleep 100; kill -0 "$pid" 2>/dev/null || fail "Installed OS halted before login ($mode)."
  capture "$mon" "$shot"; [[ -s "$shot" ]] || fail "No installed login screenshot ($mode)."
  tesseract "$shot" "$ART/installed-login-$mode" >/dev/null 2>&1 || fail "Login screenshot OCR failed ($mode)."
  grep -Eiq "zenova|sign in|password" "$ART/installed-login-$mode.txt" || fail "Did not reach Zenova login screen ($mode)."
  python3 - "$serial" "$ART/installed-serial-verify-$mode.log" <<'PY'
import socket,sys,time
path,out=sys.argv[1],sys.argv[2]
s=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM); s.settimeout(1)
deadline=time.time()+60
while time.time()<deadline:
    try: s.connect(path); break
    except OSError: time.sleep(1)
else: raise SystemExit("serial console did not open")
data=bytearray(); deadline=time.time()+60
while time.time()<deadline:
    try:
        b=s.recv(65536)
        if b: data.extend(b)
        if b"zenova@" in data.lower(): break
    except socket.timeout: pass
    time.sleep(.2)
s.sendall(b"\r\n")
time.sleep(1)
s.sendall(b"sudo -n /usr/sbin/efibootmgr -v; echo SECUREBOOT_STATE=$(python3 -c 'import glob; p=glob.glob(\"/sys/firmware/efi/efivars/SecureBoot-*\")[0]; print(open(p,\"rb\").read()[-1])' 2>/dev/null || echo missing); cat /etc/fstab; ls -l /boot/efi/EFI/Zenova; echo ZENOVA_SERIAL_CHECK_DONE\r\n")
deadline=time.time()+60
while time.time()<deadline:
    try:
        b=s.recv(65536)
        if b: data.extend(b)
        if b"ZENOVA_SERIAL_CHECK_DONE" in data: break
    except socket.timeout: pass
    time.sleep(.2)
s.close(); text=data.decode(errors="replace"); open(out,"w").write(text)
if "ZENOVA_SERIAL_CHECK_DONE" not in text: raise SystemExit("serial verification did not complete")
import re
if not re.search(r"Boot[0-9A-Fa-f]{4}\* Zenova.*File\(\\EFI\\Zenova\\shimx64\.efi\)", text, re.I):
    raise SystemExit("firmware entry is not labelled Zenova and pointing to EFI/Zenova/shimx64.efi")
if "/boot/efi" not in text or "grub.cfg" not in text: raise SystemExit("fstab/EFI files not visible from installed guest")
PY
  if [[ "$mode" == on ]]; then grep -q "SECUREBOOT_STATE=1" "$ART/installed-serial-verify-$mode.log" || fail "Secure Boot was not ON in installed guest."
  else grep -q "SECUREBOOT_STATE=0" "$ART/installed-serial-verify-$mode.log" || fail "Secure Boot was not OFF in installed guest."; fi
  grep -Eiq 'Boot[0-9A-Fa-f]{4}\* Zenova' "$ART/installed-serial-verify-$mode.log" || fail "Firmware boot entry is not labelled Zenova ($mode)."
  # Leave the guest running only long enough to retain its login screenshot and logs.
  python3 - "$mon" <<'PY'
import socket,sys,time
s=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM); s.settimeout(5); s.connect(sys.argv[1]); time.sleep(.5)
try: s.recv(65536)
except TimeoutError: pass
s.sendall(b"quit\n"); time.sleep(2); s.close()
PY
  wait "$pid" 2>/dev/null || true
  ACTIVE_QEMU_PID=""
}
run_mode(){
  local mode="$1" code="$2" vars="$3" disk="$4"
  cp --sparse=always "$BASE" "$disk"
  local loop
  loop="$(losetup --find --show --partscan "$disk")"
  partprobe "$loop"; udevadm settle
  local esp="$loop"p1 ntfs="$loop"p2
  mount -t vfat "$esp" "$ESP_MNT"
  local esp_before="$ART/esp-before-install-$mode.sha256"
  manifest "$ESP_MNT" "$esp_before"; umount "$ESP_MNT"
  local ntfs_before="$ART/ntfs-before-install-$mode.digest"
  sha256sum "$ntfs" | awk '{print $1}' > "$ntfs_before"
  losetup -d "$loop"; udevadm settle
  install_vm "$mode" "$code" "$vars" "$disk"
  verify_install "$mode" "$disk" "$ntfs_before" "$esp_before"
  boot_disk "$mode" "$code" "$ART/install-vars-$mode.fd" "$disk"
  loop="$(losetup --find --show --partscan "$disk")"; partprobe "$loop"; udevadm settle
  ntfs="$loop"p2; esp="$loop"p1
  [[ "$(sha256sum "$ntfs" | awk '{print $1}')" == "$(cat "$ntfs_before")" ]] || fail "NTFS changed after installed OS boot ($mode)."
  mount -t vfat "$esp" "$ESP_MNT"; sha256sum -c "$esp_before"
  [[ -s "$ESP_MNT/EFI/Zenova/shimx64.efi" && -s "$ESP_MNT/EFI/Zenova/grubx64.efi" && -s "$ESP_MNT/EFI/Zenova/grub.cfg" ]] || fail "EFI/Zenova missing after installed boot ($mode)."
  umount "$ESP_MNT"; losetup -d "$loop"; udevadm settle
  echo "PASS: full install, disk boot, firmware entry, fstab and Windows/ESP preservation ($mode)."
}
make_disk
run_mode on "$SECURE_CODE" "$SECURE_VARS" "$ON_DISK"
run_mode off "$PLAIN_CODE" "$PLAIN_VARS" "$OFF_DISK"
echo "INSTALLED_ACCEPTANCE_RESULT=PASS"
