#!/usr/bin/env python3
"""Collect a privacy-conscious, best-effort Zenova hardware compatibility report."""
from __future__ import annotations
import argparse, glob, os, platform, re, shutil, subprocess
from pathlib import Path

def run(command):
    if not shutil.which(command[0]): return ""
    try:
        result = subprocess.run(command, check=False, capture_output=True, text=True, timeout=8)
        return result.stdout.strip()
    except (OSError, subprocess.TimeoutExpired): return ""

def read(path):
    try: return Path(path).read_text(encoding="utf-8").strip()
    except (OSError, UnicodeError): return ""

def devices(pattern):
    return [p for p in glob.glob(pattern) if Path(p).exists()]

def status_line(label, status, detail=""):
    return f"{label}: {status}" + (f" — {detail}" if detail else "")

def build_report():
    lines = ["ZENOVA HARDWARE COMPATIBILITY REPORT", f"Generated: {run(['date', '-Is']) or 'unknown'}", ""]
    lines += ["[PLATFORM]", f"Architecture: {platform.machine()}", f"Kernel: {platform.release()}"]
    os_release = read("/etc/os-release")
    pretty = next((x.split("=", 1)[1].strip('"') for x in os_release.splitlines() if x.startswith("PRETTY_NAME=")), "unknown")
    lines += [f"Operating system: {pretty}", f"Firmware boot mode: {'UEFI' if Path('/sys/firmware/efi').exists() else 'Legacy BIOS or UEFI-CSM (not distinguishable)'}", ""]
    cpu = run(["lscpu"])
    model = next((x.split(":", 1)[1].strip() for x in cpu.splitlines() if x.startswith("Model name:")), "unknown")
    cpus = next((x.split(":", 1)[1].strip() for x in cpu.splitlines() if x.startswith("CPU(s):")), "unknown")
    mem = read("/proc/meminfo")
    match = next((re.search(r"\d+", x) for x in mem.splitlines() if x.startswith("MemTotal:")), None)
    gib = int(match.group()) / 1024 / 1024 if match else 0
    lines += ["[CPU AND MEMORY]", f"CPU: {model}", f"Logical CPUs: {cpus}", f"Installed RAM: {gib:.1f} GiB"]
    for package in ("amd64-microcode", "intel-microcode"):
        state = run(["dpkg-query", "-W", "-f=${db:Status-Status}", package])
        lines.append(status_line(package, "INSTALLED" if state == "installed" else "NOT INSTALLED"))
    lines += [
              status_line("Zenova baseline", "MEETS INITIAL TARGET" if platform.machine() in ("x86_64", "amd64") and gib >= 4 else "BELOW INITIAL TARGET", "x86-64 and at least 4 GiB RAM; performance still requires testing"), ""]
    pci = run(["lspci", "-nnk"])
    lines += ["[GRAPHICS, NETWORK AND AUDIO]"]
    for category, pattern in [
        ("Graphics controllers", r"(?im)^.*(?:VGA compatible controller|3D controller|Display controller).*$"),
        ("Network controllers", r"(?im)^.*(?:Network controller|Ethernet controller).*$"),
        ("Audio controllers", r"(?im)^.*(?:Audio device|Multimedia audio controller).*$")]:
        found = re.findall(pattern, pci)
        lines.append(category + ":")
        if found: lines.extend("  " + x.strip() for x in found[:12])
        else: lines.append("  Not detected by lspci (tool unavailable or no matching PCI device)")
    gpu_lines = re.findall(r"(?im)^.*(?:VGA compatible controller|3D controller|Display controller).*$", pci)
    for vendor, pci_id in (("Intel", "8086"), ("AMD", "1002"), ("NVIDIA", "10de")):
        detected = any(re.search(r"\[" + pci_id + r":", line, re.IGNORECASE) for line in gpu_lines)
        lines.append(status_line(vendor + " graphics", "DETECTED" if detected else "NOT DETECTED"))
    lines.append("Kernel driver bindings:")
    bindings = re.findall(r"(?m)^\s*(?:Kernel driver in use|Kernel modules):.*$", pci)
    lines.extend("  " + x.strip() for x in bindings[:30])
    lines += ["", "[GPU ACCELERATION AND USB]"]
    renderer = run(["glxinfo", "-B"])
    renderer_lines = [line.strip() for line in renderer.splitlines()
                      if line.strip().startswith(("OpenGL vendor string:", "OpenGL renderer string:", "OpenGL version string:"))]
    lines.extend(renderer_lines or ["OpenGL renderer: NOT CONFIRMED (glxinfo unavailable or no graphical session)"])
    usb = run(["lsusb", "-t"])
    lines.append("USB topology:")
    lines.extend("  " + line for line in usb.splitlines()[:30]) if usb else lines.append("  Not available")
    lines += ["", "[LAPTOP FEATURES]"]
    wifi = devices("/sys/class/net/*/wireless")
    lines.append(status_line("Wi-Fi", "DETECTED" if wifi else "NOT DETECTED", "wireless interface exists" if wifi else "may be absent, blocked, or driver not loaded"))
    bt = devices("/sys/class/bluetooth/*")
    lines.append(status_line("Bluetooth", "DETECTED" if bt else "NOT DETECTED", "BlueZ system interface; check adapter, firmware and rfkill"))
    input_devices = read("/proc/bus/input/devices")
    lines.append(status_line("Keyboard/input", "INPUT DEVICES PRESENT" if "Handlers=" in input_devices else "NOT CONFIRMED"))
    touch = bool(re.search(r"(?im)^N: Name=.*(?:touchpad|touch pad|trackpad)", input_devices))
    lines.append(status_line("Touchpad", "DETECTED" if touch else "NOT CONFIRMED", "name heuristic; verify gestures and buttons manually"))
    batteries = [p for p in devices("/sys/class/power_supply/*") if read(p + "/type") == "Battery"]
    lines.append(status_line("Battery", "DETECTED" if batteries else "NOT DETECTED", ", ".join(Path(p).name for p in batteries)))
    brightness = devices("/sys/class/backlight/*")
    lines.append(status_line("Brightness control", "INTERFACE DETECTED" if brightness else "NOT DETECTED", ", ".join(Path(p).name for p in brightness)))
    power_states = read("/sys/power/state")
    lines.append(status_line("Suspend", "KERNEL INTERFACE AVAILABLE" if "mem" in power_states.split() else "NOT CONFIRMED", power_states or "no state data"))
    sleep_modes = read("/sys/power/mem_sleep")
    lines.append(status_line("Suspend mode", "AVAILABLE" if sleep_modes else "NOT REPORTED", sleep_modes))
    drm = devices("/sys/class/drm/card*-*")
    connected = [Path(p).name for p in drm if read(p + "/status") == "connected"]
    lines.append(status_line("External display", "CONNECTED DISPLAY DETECTED" if connected else "NO EXTERNAL DISPLAY DETECTED", ", ".join(connected) if connected else "connect a display and rerun"))
    lines += ["", "[THERMAL AND POWER HARDWARE]"]
    cpu_policies = devices("/sys/devices/system/cpu/cpufreq/policy*")
    for policy in cpu_policies[:16]:
        name = Path(policy).name
        governor = read(policy + "/scaling_governor") or "unknown"
        driver = read(policy + "/scaling_driver") or "unknown"
        lines.append(status_line(name, "AVAILABLE", f"driver={driver}; governor={governor}"))
    if not cpu_policies:
        lines.append("CPU frequency scaling: no cpufreq policy interface detected")
    thermal_zones = devices("/sys/class/thermal/thermal_zone*")
    lines.append(status_line("Thermal zones", "DETECTED" if thermal_zones else "NOT DETECTED",
                             ", ".join(read(p + "/type") or Path(p).name for p in thermal_zones[:12])))
    sensor_data = run(["sensors"])
    lines.append("Sensor readings:")
    lines.extend("  " + line for line in sensor_data.splitlines()[:40]) if sensor_data else lines.append("  Not available (lm-sensors may need configuration)")
    rfkill = run(["rfkill", "list"])
    lines.append("Radio block state:")
    lines.extend("  " + line for line in rfkill.splitlines()[:30]) if rfkill else lines.append("  Not available")
    lines += ["", "[DRIVER AND SERVICE CHECKS]"]
    for command, label in [("lspci", "PCI inventory"), ("lsusb", "USB inventory"), ("rfkill", "Radio block state"), ("libinput", "Input diagnostics"), ("sensors", "Thermal sensor diagnostics"), ("glxinfo", "OpenGL renderer diagnostics"), ("fwupdmgr", "Firmware update capability")]:
        lines.append(status_line(label, "AVAILABLE" if shutil.which(command) else "TOOL NOT INSTALLED"))
    lines += ["", "[QUALIFICATION STATUS]",
      "This inventory is not a certification that the laptop is fully supported.",
      "Not proven: graphics acceleration quality, Wi-Fi throughput, Bluetooth pairing, audio output/microphone, touchpad gestures, brightness hotkeys, battery accuracy, suspend/resume reliability, docking or multi-monitor behavior.",
      "Manual tests required: boot live media; verify desktop and GPU acceleration; connect Wi-Fi/Bluetooth; test speakers/microphone; keyboard/touchpad; brightness; battery; suspend/resume; external display; reboot.",
      "", "PRIVACY: no MAC/IP addresses, Wi-Fi network names, disk UUIDs, disk serial numbers, or user files are collected."]
    return "\n".join(lines) + "\n"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-o", "--output", default=str(Path.home() / "zenova-hardware-compatibility.txt"))
    args = parser.parse_args()
    output = Path(args.output).expanduser()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(build_report(), encoding="utf-8")
    output.chmod(0o600)
    print(f"Hardware report saved to: {output}")
    print("Review it before sharing. Hardware model names may still identify a device.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
