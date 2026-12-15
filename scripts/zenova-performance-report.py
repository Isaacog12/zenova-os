#!/usr/bin/env python3
"""Capture a local Zenova startup, memory, thermal and service snapshot."""
import argparse
import glob
import re
import shutil
import subprocess
from pathlib import Path


def run(args):
    if not shutil.which(args[0]):
        return ""
    try:
        result = subprocess.run(args, capture_output=True, text=True, timeout=15, check=False)
        return result.stdout.strip() or result.stderr.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def read(path):
    try:
        return Path(path).read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def meminfo():
    values = {}
    for line in read("/proc/meminfo").splitlines():
        match = re.match(r"^(\w+):\s+(\d+)", line)
        if match:
            values[match.group(1)] = int(match.group(2))
    return values


def build_report():
    memory = meminfo()
    total = memory.get("MemTotal", 0)
    available = memory.get("MemAvailable", 0)
    lines = [
        "ZENOVA PERFORMANCE SNAPSHOT", "",
        "[BOOT TIME]", run(["systemd-analyze", "time"]) or "systemd-analyze unavailable", "",
        "[MEMORY]", f"Total RAM: {total / 1024:.0f} MiB",
        f"Available RAM: {available / 1024:.0f} MiB",
        f"Used estimate: {(total - available) / 1024:.0f} MiB",
        f"Swap total: {memory.get('SwapTotal', 0) / 1024:.0f} MiB",
        f"Swap free: {memory.get('SwapFree', 0) / 1024:.0f} MiB",
        "", "[ACTIVE SWAP]", read("/proc/swaps") or "Unavailable",
        "", "[SLOWEST SYSTEMD UNITS]",
        run(["systemd-analyze", "blame", "--no-pager"]) or "Unavailable",
        "", "[BOOT CRITICAL CHAIN]",
        run(["systemd-analyze", "critical-chain", "--no-pager"]) or "Unavailable",
        "", "[ACTIVE SERVICES]",
        run(["systemctl", "list-units", "--type=service", "--state=running",
             "--no-pager", "--no-legend"]) or "Unavailable",
        "", "[POWER PROFILE]", run(["powerprofilesctl", "get"]) or "Utility unavailable",
        "", "[CPU FREQUENCY POLICIES]",
    ]
    policies = sorted(glob.glob("/sys/devices/system/cpu/cpufreq/policy*"))
    if policies:
        for policy in policies[:32]:
            path = Path(policy)
            governor = read(path / "scaling_governor") or "unknown"
            driver = read(path / "scaling_driver") or "unknown"
            current = read(path / "scaling_cur_freq") or "unknown"
            lines.append(f"{path.name}: driver={driver}; governor={governor}; current_kHz={current}")
    else:
        lines.append("No cpufreq policy interface detected.")

    lines += ["", "[THERMAL ZONES]"]
    zones = sorted(glob.glob("/sys/class/thermal/thermal_zone*"))
    if zones:
        for zone in zones[:24]:
            path = Path(zone)
            name = read(path / "type") or path.name
            temp = read(path / "temp") or "unknown"
            lines.append(f"{name}: {temp}")
    else:
        lines.append("No thermal zones reported.")

    lines += [
        "", "[ZRAM DEVICES]", run(["zramctl"]) or "No zramctl data",
        "", "[ROOT FILESYSTEM]", run(["df", "-hT", "/"]) or "Unavailable",
        "", "[LIMITATIONS]",
        "Point-in-time snapshot, not a controlled benchmark. Boot timing requires a completed systemd boot.",
        "Compare MemAvailable as well as used memory; Linux caches are often reclaimable.",
        "Thermal zone values use kernel units, usually millidegrees Celsius.",
        "Use the documented identical 4/8/16 GiB VM matrix for comparable results.",
    ]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-o", "--output", default=str(Path.home() / "zenova-performance-report.txt"))
    args = parser.parse_args()
    output = Path(args.output).expanduser()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(build_report(), encoding="utf-8")
    output.chmod(0o600)
    print(f"Performance snapshot saved to: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
