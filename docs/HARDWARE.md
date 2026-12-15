# Hardware support and test policy

## Initial target
- x86-64 laptops with 4 GiB RAM or more.
- Integrated graphics are sufficient; a discrete GPU is not required.
- UEFI systems are the primary target. Legacy BIOS support is a practical compatibility goal, subject to bootloader and installer testing.
- 20 GiB free disk space is the minimum development installation target; more is recommended.

## Graphics
Zenova uses labwc on Wayland with Mesa. Intel and AMD integrated graphics use in-kernel drivers and Mesa, with required firmware included where available. NVIDIA is best-effort initially; the open driver path is the default and proprietary driver support is not guaranteed. Software rendering is a fallback, not a performance guarantee.

## Firmware and peripheral coverage
The image includes common AMD, Intel and NVIDIA graphics firmware; Intel, Atheros, Broadcom, MediaTek, Realtek and TI wireless firmware; and common Intel audio DSP firmware. Actual support remains chipset- and kernel-dependent. PipeWire/WirePlumber provide audio; BlueZ provides Bluetooth; UPower and power-profiles-daemon provide power integration; brightnessctl exposes supported backlight controls.

## Diagnostic report
After booting a development image, run:
```bash
python3 scripts/zenova-hardware-compat.py
```
The report is saved as `~/zenova-hardware-compatibility.txt`. It inventories CPU/RAM, PCI graphics/network/audio controllers, kernel driver bindings, Wi-Fi, Bluetooth, input devices, battery, brightness, suspend interfaces, external displays and UEFI/legacy boot mode. It reports observations rather than claiming a device is supported. The older `scripts/zenova-hardware-report.sh` remains available as a simpler inventory.
The report avoids MAC/IP addresses, Wi-Fi network names, disk UUIDs and disk serial numbers. Hardware model names may still identify a device. Review it before sharing.

## Qualification matrix
Maintain a device-by-device test record with exact laptop model, CPU, GPU, Wi-Fi chipset, kernel version, firmware versions, test date and pass/fail notes. A detected device is not a passed test. Required manual tests include repeatable boot, graphics acceleration, Wi-Fi, Bluetooth, audio input/output, keyboard, touchpad gestures, brightness hotkeys, battery reporting, suspend/resume, external displays, docking and recovery.

## Release gate
No device is declared supported until repeatable boot, desktop, networking, suspend/resume and recovery tests have been recorded for that hardware class. The 4 GiB target requires measuring idle RAM, boot time, application launch time and responsiveness on actual devices. Firefox and compatibility runtimes may require substantially more memory.