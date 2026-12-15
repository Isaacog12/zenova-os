# Zenova application ecosystem

Zenova presents a consistent first-party application layer on top of well-maintained Linux components. The App Store uses GNOME Software for the catalogue and provides an explicit, user-level Flathub opt-in; it does not silently add third-party sources. The first release focuses on reliable, clearly branded entry points rather than forking mature applications unnecessarily.

| Zenova application | Implementation in this development branch |
|---|---|
| App Store | GNOME Software with Debian and Flatpak support |
| File Manager | Thunar with a Zenova launcher |
| Settings | New Zenova GTK4 Settings hub linking display, sound, network, Bluetooth, power, hardware, security and updates |
| Control Center | Existing GTK4 Zenova Control Center |
| Update Manager | Existing user-approved Zenova updater |
| Security Center | Existing Zenova security dashboard |
| Terminal | Foot terminal with a Zenova launcher |
| Software Installer | Zenova GTK4 local `.deb` inspection and install confirmation |
| System Monitor | GNOME System Monitor |
| Hardware Manager | New Zenova GTK4 hardware inventory/report UI |
| Backup and Recovery | Déjà Dup backup UI plus read-only Zenova Recovery Center |
| Welcome | New Zenova GTK4 welcome and quick-start screen |
| Zenova Share | LocalSend integration for nearby iPhone, Android and desktop transfers |

## Zenova Share and phone interoperability

Zenova Share uses LocalSend as its transfer engine. LocalSend is available for Linux, iOS and Android, uses the local network, and encrypts transfers. Both devices need the app installed and open on the same reachable local network. iOS Local Network permission must be granted. Guest Wi-Fi/client isolation or VPN policies can prevent discovery.

This is an AirDrop-like cross-platform experience; it is not Apple's proprietary AirDrop protocol and does not make Zenova devices appear in Apple's native AirDrop UI. LocalSend's default inbound communication uses TCP and UDP port 53317. The Zenova firewall remains default-deny. When the user explicitly requests sharing, the Zenova Share app can ask for administrator approval to add temporary rich rules limited to the active local IPv4 subnet; the rules expire after one hour and are not persisted. The helper refuses to open ports if the active route is a tunnel or virtual interface. This still needs runtime tests with real Wi-Fi networks and firewalld.

LocalSend is optional and installed per-user from the Flathub remote after explicit user action. The OS does not silently add a third-party remote or install it in the background.

## Safety and maturity

- The local `.deb` installer checks package metadata, asks for confirmation and delegates installation to APT with administrator authentication. Users should only install packages from trusted sources.
- Déjà Dup handles personal-file backups. Users must select a separate destination and perform restore tests.
- The current recovery centre is read-only for supported filesystems; it is not a full system-image restore or disk-repair tool.
- Hardware detection reports inventory and driver bindings; it does not certify compatibility.
- Existing GTK applications are being branded and integrated, not represented as fully original Zenova-written code.
- All applications still require build, startup, usability, security and live-ISO runtime testing before release.