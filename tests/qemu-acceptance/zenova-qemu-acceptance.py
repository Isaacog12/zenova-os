#!/usr/bin/python3
"""Test-only auto-installer. Added only to the CI acceptance ISO overlay."""
from pathlib import Path
import subprocess
import sys
import threading
import time
sys.path.insert(0, "/usr/local/lib/zenova")
from zenova_storage import inspect_disks

log = Path("/home/zenova/zenova-qemu-acceptance.log")
log.parent.mkdir(parents=True, exist_ok=True)
try:
    serial = open("/dev/ttyS0", "w", buffering=1, encoding="utf-8")
except OSError:
    serial = None

def record(value):
    with log.open("a", encoding="utf-8") as stream:
        stream.write(str(value) + "\n")
    print(value, flush=True)
    if serial is not None:
        try:
            serial.write(str(value) + "\n")
        except OSError:
            pass

try:
    record("ZENOVA_QEMU_ACCEPTANCE_BEGIN")
    time.sleep(8)
    disks = inspect_disks()
    matches = [d for d in disks if d["size_bytes"] >= 490000000000 and d["table"].lower() == "gpt" and d["efi"] is not None and d["efi_count"] == 1 and any(p["fstype"] == "ntfs" for p in d["partitions"]) and d["free"]]
    if len(matches) != 1:
        raise RuntimeError("Expected exactly one 500 GB NTFS disk with free space; found " + str(len(matches)))
    selected = matches[0]
    for part in selected["partitions"]:
        if part["mountpoints"]:
            subprocess.run(["udisksctl", "unmount", "-b", part["path"]], check=True, text=True, capture_output=True)
    selected = next(d for d in inspect_disks() if d["path"] == selected["path"])
    extent = max(selected["free"], key=lambda item: item["size_bytes"])
    record("Preparing free space on " + selected["path"])
    prep = subprocess.run(["pkexec", "/usr/local/sbin/zenova-partition-prepare", selected["path"], str(extent["start"]), str(extent["end"])], text=True, capture_output=True, timeout=300)
    record(prep.stdout)
    record(prep.stderr)
    if prep.returncode:
        raise RuntimeError("Safe partition preparation failed: " + str(prep.returncode))
    record("Starting unattended Calamares install.")
    result = subprocess.Popen(["pkexec", "/usr/bin/calamares", "-c", "/etc/calamares-acceptance"], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, bufsize=1)
    def stream_calamares():
        for line in result.stdout:
            record(line.rstrip())
    log_thread = threading.Thread(target=stream_calamares, daemon=True)
    log_thread.start()
    try:
        result.wait(timeout=2400)
    except subprocess.TimeoutExpired:
        result.kill()
        result.wait()
        log_thread.join(timeout=10)
        raise RuntimeError("Calamares exceeded the 40-minute acceptance timeout.")
    log_thread.join(timeout=10)
    if result.returncode:
        raise RuntimeError("Calamares returned " + str(result.returncode))
    record("ZENOVA_QEMU_ACCEPTANCE_INSTALL_OK")
    subprocess.run(["systemctl", "poweroff"], check=True, timeout=60)
except Exception as exc:
    record("ZENOVA_QEMU_ACCEPTANCE_FAIL: " + str(exc))
    subprocess.run(["notify-send", "Zenova QEMU acceptance failed", str(exc)], check=False)
    raise
