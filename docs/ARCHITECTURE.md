# Zenova Architecture

## Platform
- Target: x86-64 UEFI systems; legacy BIOS support evaluated separately.
- Base: Debian 13 (Trixie), tracking Debian security updates.
- Kernel: Debian-supported kernel initially; newer hardware-enablement kernels only after qualification.
- Init: systemd.
- Graphics: Wayland with XWayland compatibility.
- Desktop: custom Zenova shell assembled from lightweight components; avoid heavyweight dependencies on 4 GB systems.

## Memory profiles
### 4 GB profile
- No Android container by default.
- No always-on file indexer by default.
- Minimize startup services and desktop effects.
- Enable and test zram.
- Use low-memory application defaults where possible.

### 8 GB and above
- Offer optional desktop conveniences and compatibility tools.
- Android runtime remains opt-in because it can consume substantial memory.

## Graphics
- Boot with software rendering when hardware acceleration is unavailable.
- Prefer open-source kernel and Mesa drivers.
- Detect supported Intel, AMD and NVIDIA devices.
- Do not require a discrete GPU.
- Disable expensive blur, animations and compositing effects on weak hardware.

## Application compatibility
- Linux: Debian packages, Flatpak and AppImage.
- Windows: optional Wine/Proton; not every application, driver or anti-cheat system will work.
- Android: optional Waydroid or maintained alternative; availability is hardware- and kernel-dependent.

## Updates
- Authenticated Debian repositories only.
- Zenova repository metadata and release artifacts must be signed.
- Verify updates before applying; maintain a recovery path.
- Never disable package signature verification to work around repository errors.
