#!/usr/bin/env python3
"""Capture a local Zenova startup, memory and service performance snapshot."""
import argparse, re, shutil, subprocess
from pathlib import Path

def run(args):
    if not shutil.which(args[0]): return ""
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=15, check=False)
        return r.stdout.strip() or r.stderr.strip()
    except (OSError, subprocess.TimeoutExpired): return ""

def read(path):
    try: return Path(path).read_text(encoding="utf-8").strip()
    except OSError: return ""

def meminfo():
    values = {}
    for line in read("/proc/meminfo").splitlines():
        match = re.match(r"^(\w+):\s+(\d+)", line)
        if match: values[match.group(1)] = int(match.group(2))
    return values

def build_report():
    m = meminfo()
    total, available = m.get("MemTotal", 0), m.get("MemAvailable", 0)
    lines = ["ZENOVA PERFORMANCE SNAPSHOT", "", "[BOOT TIME]",
             run(["systemd-analyze", "time"]) or "systemd-analyze unavailable", "",
             "[MEMORY]", f"Total RAM: {total / 1024:.0f} MiB",
             f"Available RAM: {available / 1024:.0f} MiB",
             f"Used estimate: {(total - available) / 1024:.0f} MiB",
             f"Swap total: {m.get('SwapTotal', 0) / 1024:.0f} MiB",
             f"Swap free: {m.get('SwapFree', 0) / 1024:.0f} MiB",
             "", "[ACTIVE SWAP]", read("/proc/swaps") or "Unavailable",
             "", "[SLOWEST SYSTEMD UNITS]",
             run(["systemd-analyze", "blame", "--no-pager"]) or "Unavailable",
             "", "[BOOT CRITICAL CHAIN]",
             run(["systemd-analyze", "critical-chain", "--no-pager"]) or "Unavailable",
             "", "[ACTIVE SERVICES]",
             run(["systemctl", "list-units", "--type=service", "--state=running", "--no-pager", "--no-legend"]) or "Unavailable",
             "", "[POWER PROFILE]", run(["powerprofilesctl", "get"]) or "Utility unavailable",
             "", "[LIMITATIONS]",
             "Point-in-time snapshot, not a controlled benchmark. Boot timing requires a completed systemd boot.",
             "Compare MemAvailable as well as used memory; Linux caches are often reclaimable.",
             "Use the documented identical 4/8/16 GiB VM matrix for comparable results."]
    return "\n".join(lines) + "\n"

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("-o", "--output", default=str(Path.home() / "zenova-performance-report.txt"))
    a = p.parse_args()
    out = Path(a.output).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build_report(), encoding="utf-8")
    out.chmod(0o600)
    print(f"Performance snapshot saved to: {out}")
    return 0

if __name__ == "__main__": raise SystemExit(main())
