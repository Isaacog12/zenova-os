# Hardware support and test policy

## Initial target
- x86-64 laptops with 4 GB RAM or more.
- Integrated graphics are sufficient; a discrete GPU is not required.
- UEFI systems are the primary target. Legacy BIOS support is a later compatibility task.
- 20 GiB free disk space is the minimum development installation target; more is recommended.

## Graphics
Zenova's initial desktop uses labwc on Wayland with Mesa. The live image includes
open-source Mesa drivers and permits wlroots software-renderer fallback where
hardware acceleration is unavailable. Software rendering is a compatibility
fallback, not a performance guarantee. Some systems with broken firmware,
unsupported display controllers or no usable DRM device may still need a
separate X11 recovery session.

## Required test matrix
- Intel integrated graphics, including older supported generations.
- AMD integrated graphics and Radeon laptops.
- NVIDIA systems using the available open drivers; proprietary driver support is
  not assumed for the initial release.
- llvmpipe/software-rendering fallback.
- Wi-Fi, Bluetooth, audio, webcam, touchpad, keyboard, suspend/resume, battery
  reporting, external displays and multiple display scaling settings.

## Memory and performance
The 4 GiB target requires measuring idle RAM, boot time, application launch time,
and responsiveness on actual devices. The proposed idle memory target is not
verified yet. Firefox and Android/Windows compatibility runtimes may use
substantial additional memory; optional runtimes will not be enabled by default.

## Release gate
No device is declared supported until a repeatable boot, desktop, networking,
suspend/resume and recovery test has been recorded for that hardware class.

## Diagnostic report

After booting a development image, run `bash scripts/zenova-hardware-report.sh` to create a local hardware report. Review it before sharing. The report avoids MAC addresses, IP addresses, Wi-Fi names, disk UUIDs and disk serial numbers, but hardware model names may still be identifying.
