# Zenova performance policy

## Design goals

- Keep the default labwc Wayland desktop lightweight.
- Avoid enabling optional background services without a user-facing feature.
- Preserve AppArmor, firewalld, auditd and APT signature verification; never disable security to improve benchmark scores.
- Include zram through Debian's zram-tools policy, but tune compression and size only from measured low-memory results.
- Use power-profiles-daemon for supported power modes. Do not force a CPU governor globally; modern AMD/Intel drivers and firmware manage frequency scaling.
- Keep compositor effects modest and respect reduced-motion preferences.

## Hardware and performance diagnostics

Run:

```bash
zenova-performance-report
```

or:

```bash
python3 scripts/zenova-performance-report.py
```

The snapshot reports systemd boot timing, memory and swap, zram devices, slow units, the boot critical chain, running services, active power profile, CPU frequency driver/governor, thermal-zone readings and root filesystem capacity. It is a point-in-time diagnostic, not a benchmark and not a promise of battery life or responsiveness.

## Controlled performance qualification

Use the same ISO checksum, VM host, vCPU count, virtual disk, display and test procedure in disposable VMs with 4 GiB, 8 GiB and 16 GiB RAM. Repeat each measurement at least three times after clean boots.

| Measurement | Method |
|---|---|
| Boot time | `systemd-analyze time`; separate firmware/VM time where available |
| Idle memory | `MemAvailable`, total RAM and swap after five minutes idle |
| Services | `systemd-analyze blame` and active service inventory |
| App launch | Seven runs; report median/range; measure GUI-ready separately |
| Rendering | Repeatable window movement, workspace switch and scrolling; record jank/frame time |
| Thermal | Record sensors at idle and under the same sustained workload |
| Battery | Same laptop, brightness, radio and workload over a fixed interval |

Do not invent targets or mark RAM tiers passed until results exist. Record raw measurements, medians, machine details and regressions.

## Service policy

Do not mask or disable services solely because they appear in `systemd-analyze blame`. Check dependencies first. Preserve networking, audio, portals, power management, firmware and security services. Optional printing, modem discovery and remote access should only be enabled when selected.

## Release qualification

- [ ] Clean boot measured three times
- [ ] Five-minute idle memory captured three times
- [ ] 4 GiB VM completes desktop, browser and file-manager smoke tests without OOM
- [ ] 8 GiB and 16 GiB comparisons recorded
- [ ] GUI-ready app latency measured with repeatable automation
- [ ] Desktop rendering and multi-monitor behavior measured
- [ ] Thermal behavior recorded under repeatable load
- [ ] Battery test completed on physical laptops
- [ ] Security controls remain enabled
