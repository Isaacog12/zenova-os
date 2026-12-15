# Zenova USB Device Security

## Current baseline
- USBGuard tools are included so the device-control layer can be configured and tested.
- The USBGuard daemon is deliberately disabled by default in the initial image. An empty or incorrect allow-list can block keyboards, mice, Wi-Fi adapters, installation media or recovery devices.
- Desktop autorun must remain disabled. Removable media is never executed automatically.
- Users should only connect trusted devices and should scan untrusted files before opening them.

## Qualification before enforcement
1. Boot the image with USBGuard disabled and confirm all internal and external input devices work.
2. Generate an allow-list from a known-good device inventory; do not blindly trust every device present during first boot.
3. Test keyboard, mouse, touchpad, USB storage, USB Ethernet/Wi-Fi, Bluetooth adapters, hubs, docks and recovery media.
4. Verify device removal/reconnection and suspend/resume behavior.
5. Provide a recovery route that can disable the policy without needing the blocked USB keyboard.
6. Only then consider enabling a user-visible USBGuard policy manager with explicit consent.

USBGuard is not a substitute for physical security or malware scanning. Never enable deny-by-default USB policy without a tested recovery path.
