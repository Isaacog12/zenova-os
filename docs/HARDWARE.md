# Hardware Qualification

## Minimum target
- x86-64 CPU.
- 4 GB RAM.
- 20 GB free disk space recommended for a basic installation; more for applications and snapshots.
- Integrated graphics supported through available kernel/Mesa drivers; dedicated GPU is optional.
- UEFI firmware recommended.

## Required test matrix
- 4 GB RAM + integrated Intel graphics.
- 4 GB RAM + integrated AMD graphics.
- 4 GB RAM + supported NVIDIA graphics.
- 8 GB RAM + integrated graphics.
- 8 GB RAM + hybrid graphics.
- Software-rendering fallback without hardware acceleration.
- Wi-Fi, Bluetooth, audio, webcam, touchpad, suspend/resume and external display.

## Performance qualification
Targets are measured on reference hardware and are not guarantees for every laptop:
- Keep idle memory as low as practical; aim below 1.2 GB for the base desktop session.
- No mandatory heavyweight services in the 4 GB profile.
- Maintain basic desktop responsiveness under memory pressure.
- Record boot and application-launch timings in repeatable tests.
- Measure battery drain against a reference OS on the same hardware and workload.
