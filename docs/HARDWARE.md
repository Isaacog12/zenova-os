# Hardware support and compatibility

## Target hardware

- Primary architecture: x86-64 laptops.
- Initial memory target: 4 GiB RAM or more; 8 GiB or more is recommended for browser-heavy workloads and compatibility layers.
- UEFI is the primary firmware target. Legacy BIOS is best-effort until installation is qualified.
- Integrated Intel and AMD graphics are the baseline. NVIDIA is best-effort; proprietary driver support is not guaranteed.

## Kernel, firmware and device coverage

The live image includes the Debian amd64 kernel metapackage, AMD and Intel microcode, common AMD/Intel/NVIDIA graphics firmware, and common Intel, Atheros, Broadcom, MediaTek, Realtek and TI wireless firmware. The desktop profile includes PipeWire/WirePlumber, BlueZ, UPower, power-profiles-daemon, brightnessctl, fwupd, bolt, iio-sensor-proxy, lm-sensors, NVMe and SMART diagnostic utilities, and PCI/USB/input inventory tools.

Hardware support remains dependent on the exact chipset, kernel version, firmware availability, laptop vendor implementation and BIOS settings. Package presence is not proof that a specific device works. Secure Boot, proprietary NVIDIA drivers, fingerprint readers, WWAN modems, unusual hybrid graphics, advanced docking and suspend variants may need additional device-specific work.

## Hardware diagnostics

Run:

```bash
zenova-hardware-compat
```

or:

```bash
python3 scripts/zenova-hardware-compat.py
```

The report inventories CPU/RAM, PCI controllers and bound drivers, GPU renderer information when a graphical session is available, USB topology, Wi-Fi/Bluetooth and radio block state, input devices, battery, brightness, suspend interfaces, thermal zones, CPU frequency policies, sensor readings and firmware-tool availability.

The report is observational, not a compatibility certification. It avoids MAC/IP addresses, Wi-Fi network names, disk UUIDs, disk serial numbers and user files. Hardware model names and sensor values can still identify a device or reveal usage conditions; review before sharing.

## Qualification policy

A device is not declared supported just because Linux detects it. Each device record must include laptop model, CPU, GPU, Wi-Fi chipset, kernel and firmware versions, test date and pass/fail evidence.

Required tests include cold boot, graphics acceleration, Wi-Fi throughput/reconnect, Bluetooth pairing, speakers/microphone, keyboard, touchpad buttons/gestures, brightness hotkeys, battery reporting, suspend/resume over repeated cycles, external displays/docking, shutdown and recovery. No broad laptop compatibility guarantee is made until representative devices pass these tests.
