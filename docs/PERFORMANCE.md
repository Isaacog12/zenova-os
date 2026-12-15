# Zenova performance plan

## Design goals
- Keep the default desktop lightweight and avoid enabling optional services without a clear feature.
- Preserve AppArmor, firewalld and auditd; never disable security to improve benchmark scores.
- Use zram as compressed-memory fallback on low-memory systems; it does not replace RAM.
- Use power-profiles-daemon for supported power profiles; do not force a CPU governor globally.
- Keep compositor effects modest and respect reduced-motion preferences.

## Local diagnostics
Capture a snapshot after boot and again after five minutes idle:
```bash
python3 scripts/zenova-performance-report.py
```
Output: `~/zenova-performance-report.txt`. It records systemd boot timing, memory, swap/zram, slow units, critical chain and running services.
Measure process creation latency:
```bash
python3 scripts/zenova-app-launch-bench.py --runs 7 -- firefox-esr
```
This measures process creation, not full GUI rendering or interactive readiness. GUI-ready timing needs repeatable graphical automation.

## Controlled RAM test matrix
Use the same ISO checksum, VM host, vCPU count, virtual disk, display and procedure in disposable VMs with 4 GiB, 8 GiB and 16 GiB RAM. Repeat each test at least three times after clean boots.

| Measurement | Method |
|---|---|
| Boot time | `systemd-analyze time`; separate firmware/VM time where available |
| Idle memory | `MemAvailable`, total RAM and swap after five minutes idle |
| Services | `systemd-analyze blame` and active service inventory |
| App launch | Seven runs; report median/range; measure GUI-ready separately |
| Rendering | Repeatable window movement, workspace switch and scrolling; record jank/frame time |
| Battery | Same laptop, brightness, radio and workload over fixed interval |

Do not invent targets or mark RAM tiers passed until results exist. Record raw measurements, medians, machine details and regressions.

## Service policy
Do not mask or disable services solely because they appear in `systemd-analyze blame`. Check feature dependencies first. Preserve networking, audio, portals, power management, firmware and security services. Optional printing, modem discovery and remote access should only be enabled when selected.

## Release qualification
- [ ] Clean boot measured three times
- [ ] Five-minute idle memory captured three times
- [ ] 4 GiB VM completes desktop, browser and file-manager smoke tests without OOM
- [ ] 8 GiB and 16 GiB comparisons recorded
- [ ] GUI-ready app latency measured with repeatable automation
- [ ] Desktop rendering and multi-monitor behavior measured
- [ ] Battery test completed on physical laptops
- [ ] Security controls remain enabled