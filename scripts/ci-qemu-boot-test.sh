#!/usr/bin/env bash
set -Eeuo pipefail
iso="${1:?ISO required}"
firmware="${2:?uefi or bios required}"
out="${3:?output directory required}"
mkdir -p "$out"
exec > >(tee -a "$out/boot-test.log") 2>&1
printf 'SOURCE_SHA=%s\nFIRMWARE=%s\nISO=%s\n' "${GITHUB_SHA:-unknown}" "$firmware" "$iso" | tee "$out/metadata.txt"
test -s "$iso"
command -v qemu-system-x86_64
command -v tesseract
qmp="$out/qmp.sock"; serial="$out/serial.log"; ppm="$out/screen.ppm"; ocr="$out/screen.txt"
bios_args=()
if [[ "$firmware" == uefi ]]; then
  code="$(find /usr/share/OVMF -maxdepth 1 -type f -name OVMF_CODE_4M.fd -print -quit)"
  vars="$(find /usr/share/OVMF -maxdepth 1 -type f -name OVMF_VARS_4M.fd -print -quit)"
  [[ -n "$code" && -n "$vars" ]] || { echo "OVMF 4M firmware files not found"; exit 1; }
  cp "$vars" "$out/OVMF_VARS.fd"
  bios_args=(-drive "if=pflash,format=raw,readonly=on,file=$code" -drive "if=pflash,format=raw,file=$out/OVMF_VARS.fd")
elif [[ "$firmware" != bios ]]; then
  echo "Unsupported firmware mode: $firmware"; exit 2
fi
qemu-system-x86_64 -machine q35,accel=tcg -cpu max -m 4096 -smp 2 "${bios_args[@]}" -cdrom "$iso" -boot order=d -vga std -display vnc=127.0.0.1:1 -qmp "unix:$qmp,server=on,wait=off" -serial "file:$serial" -no-reboot >"$out/qemu.log" 2>&1 &
pid=$!
cleanup(){ kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true; }
trap cleanup EXIT
send_boot_enter(){
 python3 - "$qmp" <<'PY'
import json,socket,sys,time
path=sys.argv[1]; deadline=time.time()+20
s=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
while True:
 try: s.connect(path); break
 except OSError:
  if time.time()>deadline: raise
  time.sleep(.25)
f=s.makefile("rwb",buffering=0); f.readline()
def cmd(p):
 f.write((json.dumps(p)+"\r\n").encode())
 while True:
  line=f.readline()
  if not line: raise RuntimeError("QMP closed")
  r=json.loads(line)
  if "return" in r: return r["return"]
  if "error" in r: raise RuntimeError(r["error"])
cmd({"execute":"qmp_capabilities"})
cmd({"execute":"human-monitor-command","arguments":{"command-line":"sendkey ret"}})
s.close()
PY
 echo "SENT_ENTER_TO_LIVE_BOOT_MENU"
}
sleep 12
send_boot_enter
capture_screen(){
 python3 - "$qmp" "$ppm" <<'PY'
import json,socket,sys,time
path,image=sys.argv[1:3]; deadline=time.time()+20
s=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
while True:
 try: s.connect(path); break
 except OSError:
  if time.time()>deadline: raise
  time.sleep(.25)
f=s.makefile("rwb",buffering=0); f.readline()
def cmd(p):
 f.write((json.dumps(p)+"\r\n").encode())
 while True:
  line=f.readline()
  if not line: raise RuntimeError("QMP closed")
  r=json.loads(line)
  if "return" in r: return r
  if "error" in r: raise RuntimeError(r["error"])
cmd({"execute":"qmp_capabilities"})
cmd({"execute":"screendump","arguments":{"filename":image}})
s.close()
PY
 tesseract "$ppm" "$out/screen" 2>/dev/null
}
deadline=$((SECONDS+240)); reached=0
while (( SECONDS<deadline )); do
 if ! kill -0 "$pid" 2>/dev/null; then echo "QEMU exited before login screen"; exit 1; fi
 if capture_screen && grep -Eiq 'username|password|log[[:space:]]?in' "$ocr"; then reached=1; break; fi
 sleep 10
done
if (( reached!=1 )); then echo "FAIL: greetd login prompt not visible within 240 seconds"; [[ -s "$ocr" ]] && cat "$ocr" || true; exit 1; fi
echo "PASS: Zenova login prompt detected in $firmware QEMU boot"
sha256sum "$iso" | tee "$out/iso.sha256"
