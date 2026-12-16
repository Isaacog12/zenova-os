# Zenova human qualification tests

These tests require physical hardware and cannot be truthfully completed by CI or a virtual machine. Keep corresponding checklist items marked BLOCKED-HUMAN until performed and evidence is recorded.

## AMD laptop qualification

Target currently identified: AMD PRO A10-8700B (R6 integrated graphics), 8 GB RAM, x86-64 laptop. Exact Wi-Fi, Bluetooth, audio codec, touchpad and firmware identifiers must be recorded during testing.

### Before testing
1. Back up important files to separate storage and verify the backup opens.
2. Do not install Zenova or run partitioning against the laptop's internal disk during initial qualification.
3. Use a spare USB drive. Verify the downloaded ISO SHA256 against the release manifest before writing it.
4. Verify the written USB by reading it back and comparing it with the ISO where supported.
5. Boot the live environment in UEFI mode first. Photograph the boot result and desktop; record errors.

### Live hardware checks
1. Confirm display resolution, graphics acceleration and absence of visual corruption.
2. Record `lspci -nnk`, `lsusb`, `rfkill list`, `ip link`, `aplay -l`, `pactl info`, `libinput list-devices` and `journalctl -b -p warning`.
3. Test Wi-Fi connect/disconnect and Bluetooth pairing with a noncritical device.
4. Test speakers, headphone output, microphone and volume keys.
5. Test touchpad pointer, tap-to-click, physical click, two-finger scrolling and supported gestures.
6. Test brightness keys and verify brightness changes.
7. Test suspend and resume at least three times on AC power, then once on battery.
8. Record battery detection, charge state, idle drain over a measured 30-minute interval and thermal/fan behavior.
9. Test external display output if available.
10. Record boot time, idle RAM after five minutes, and crashes or warnings.

### Installation qualification
Only after VM installer/dual-boot gates pass and a verified backup exists:
1. Prefer a spare drive for the first physical installation.
2. Never select the main Windows disk unless intentionally testing dual boot with a verified full backup.
3. Photograph partition selection and exact erase/format summary before confirming.
4. Verify Windows boot and files remain intact after any dual-boot test.
5. Verify Zenova boot, networking, audio, graphics, suspend/resume and update behavior.

### Evidence to return
Provide the Zenova release SHA256, laptop model, firmware mode, photographs of desktop and installer, hardware inventory output, journal warnings, measured boot/RAM/battery results, and pass/fail for each test. Redact serial numbers, MAC addresses and usernames before sharing logs.
