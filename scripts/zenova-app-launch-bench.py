#!/usr/bin/env python3
"""Measure process creation latency, not full GUI-ready time."""
import argparse, statistics, subprocess, time

def measure(command, runs, hold):
    samples = []
    for _ in range(runs):
        start = time.perf_counter()
        process = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        samples.append((time.perf_counter() - start) * 1000)
        try: time.sleep(hold)
        finally:
            if process.poll() is None:
                process.terminate()
                try: process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=2)
    return samples

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--runs", type=int, default=5)
    p.add_argument("--hold-seconds", type=float, default=2.0)
    p.add_argument("command", nargs=argparse.REMAINDER)
    a = p.parse_args()
    command = a.command[1:] if a.command[:1] == ["--"] else a.command
    if not command or a.runs < 1 or a.hold_seconds < 0: p.error("provide a command, positive runs and non-negative hold time")
    samples = measure(command, a.runs, a.hold_seconds)
    print("ZENOVA PROCESS START LATENCY")
    print("Command:", " ".join(command))
    print("Samples (ms):", ", ".join(f"{x:.1f}" for x in samples))
    print(f"Median: {statistics.median(samples):.1f} ms")
    print(f"Mean: {statistics.mean(samples):.1f} ms")
    print("This measures process creation only, not when a GUI is fully rendered or interactive.")
    return 0

if __name__ == "__main__": raise SystemExit(main())
