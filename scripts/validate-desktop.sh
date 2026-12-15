#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
packages="$root/config/package-lists/zenova-desktop.list.chroot"
[[ -s "$packages" ]]
base_packages="$root/config/package-lists/zenova-base.list.chroot"
grep -qx "udisks2" "$base_packages" || { echo "Missing base package: udisks2" >&2; exit 1; }
for package in labwc waybar wtype libglib2.0-bin gsettings-desktop-schemas wofi foot thunar greetd wlgreet swaybg librsvg2-bin lxpolkit pkexec procps pipewire wireplumber wlogout swaylock swayidle brightnessctl python3-gi gir1.2-gtk4layershell-1.0 zenity libnotify-bin gnome-software gnome-software-plugin-deb gnome-software-plugin-flatpak; do
  grep -qx "$package" "$packages" || { echo "Missing desktop package: $package" >&2; exit 1; }
done
for file in \
  "$root/config/includes.chroot/etc/skel/.config/labwc/rc.xml" \
  "$root/config/includes.chroot/etc/skel/.config/labwc/menu.xml" \
  "$root/config/includes.chroot/etc/skel/.config/waybar/config" \
  "$root/config/includes.chroot/etc/skel/.config/waybar/style.css" \
  "$root/config/includes.chroot/etc/skel/.config/labwc/autostart" \
  "$root/config/includes.chroot/etc/greetd/config.toml" \
  "$root/config/includes.chroot/etc/zenova/wlgreet.toml" \
  "$root/config/includes.chroot/usr/lib/zenova/wlogout-layout" \
  "$root/config/includes.chroot/usr/lib/zenova/wlogout-style.css" \
  "$root/config/includes.chroot/usr/bin/zenova-live-greeter" \
  "$root/config/includes.chroot/usr/bin/zenova-live-wlgreet-session" \
  "$root/config/includes.chroot/usr/lib/zenova/live_welcome.py" \
  "$root/config/includes.chroot/usr/share/applications/zenova-live-welcome.desktop" \
  "$root/config/includes.chroot/usr/lib/zenova/dock.py" \
  "$root/config/includes.chroot/usr/lib/zenova/launcher.py" \
  "$root/config/includes.chroot/usr/lib/zenova/workspace_switcher.py" \
  "$root/config/includes.chroot/usr/lib/zenova/settings.py" \
  "$root/config/includes.chroot/usr/lib/zenova/control_center.py" \
  "$root/config/includes.chroot/usr/lib/zenova/first_run.py" \
  "$root/config/includes.chroot/usr/lib/zenova/update_manager.py" \
  "$root/config/includes.chroot/usr/lib/zenova/installer_setup.py" \
  "$root/config/includes.chroot/usr/lib/zenova/wallpaper.py" \
  "$root/config/includes.chroot/etc/skel/.config/mako/config" \
  "$root/config/includes.chroot/usr/lib/zenova/setup_wizard.py" \
  "$root/config/includes.chroot/usr/lib/zenova/recovery.py" \
  "$root/config/includes.chroot/usr/lib/zenova/recovery_center.py" \
  "$root/config/includes.chroot/usr/lib/zenova/security_center.py" \
  "$root/config/includes.chroot/usr/lib/zenova/user_config_migrate.py" \
  "$root/config/includes.chroot/usr/lib/systemd/user/zenova-config-migrate.service" \
  "$root/config/includes.chroot/usr/bin/zenova-windows-app" \
  "$root/config/includes.chroot/usr/bin/zenova-winetricks" \
  "$root/config/includes.chroot/usr/bin/zenova-update-notify" \
  "$root/config/includes.chroot/usr/lib/systemd/user/zenova-update-notify.service" \
  "$root/config/includes.chroot/usr/lib/systemd/user/zenova-update-notify.timer" \
  "$root/config/includes.chroot/usr/share/applications/zenova-windows-installer.desktop" \
  "$root/config/includes.chroot/usr/share/applications/zenova-winetricks.desktop" \
  "$root/config/includes.chroot/usr/share/applications/zenova-setup.desktop" \
  "$root/config/includes.chroot/usr/share/applications/zenova-control-center.desktop" \
  "$root/config/includes.chroot/usr/share/applications/zenova-launcher.desktop" \
  "$root/config/includes.chroot/usr/share/applications/zenova-workspaces.desktop" \
  "$root/config/includes.chroot/usr/share/applications/zenova-recovery.desktop" \
  "$root/config/includes.chroot/usr/share/applications/zenova-security-center.desktop" \
  "$root/config/includes.chroot/usr/share/applications/zenova-update-manager.desktop" \
  "$root/config/includes.chroot/etc/zenova/defaults.json"; do
  test -s "$file" || { echo "Missing desktop file: $file" >&2; exit 1; }
done
waybar_config="$root/config/includes.chroot/etc/skel/.config/waybar/config"
labwc_config="$root/config/includes.chroot/etc/skel/.config/labwc/rc.xml"
autostart="$root/config/includes.chroot/etc/skel/.config/labwc/autostart"
grep -Fq 'python3 /usr/lib/zenova/launcher.py' "$waybar_config"
grep -Fq 'python3 /usr/lib/zenova/launcher.py' "$labwc_config"
grep -Fq '/usr/lib/zenova/dock.py' "$autostart"
grep -Fq 'refresh_running_indicators' "$root/config/includes.chroot/usr/lib/zenova/dock.py"
grep -Fq 'makoctl", "history"' "$root/config/includes.chroot/usr/lib/zenova/control_center.py"
grep -Fq '"high_contrast"' "$root/config/includes.chroot/usr/lib/zenova/settings.py"
grep -Fq '"text_scale"' "$root/config/includes.chroot/usr/lib/zenova/settings.py"
grep -Fq 'workspace_switcher.py' "$waybar_config"
grep -Fq 'zenova-update-notify.timer' "$autostart"
grep -Fq 'live_welcome.py' "$autostart"
grep -Fq 'custom/power' "$waybar_config"
grep -Fq 'wlogout' "$waybar_config"
grep -Fq 'Power options' "$root/config/includes.chroot/etc/skel/.config/labwc/menu.xml"
grep -Fq 'systemctl suspend' "$root/config/includes.chroot/usr/lib/zenova/wlogout-layout"
grep -Fq 'systemctl reboot' "$root/config/includes.chroot/usr/lib/zenova/wlogout-layout"
grep -Fq 'systemctl poweroff' "$root/config/includes.chroot/usr/lib/zenova/wlogout-layout"
grep -Fq 'labwc --session' "$root/config/includes.chroot/usr/bin/zenova-live-greeter"
grep -Fq 'zenova-live-wlgreet-session' "$root/config/includes.chroot/usr/bin/zenova-live-greeter"
grep -Fq 'wlgreet' "$root/config/includes.chroot/usr/bin/zenova-live-wlgreet-session"
grep -Fq 'usermod -aG video _greetd' "$root/config/hooks/normal/010-enable-greetd.hook.chroot"
grep -Fq 'usermod -aG video _greetd' "$root/scripts/build-zenova-deb.sh"
grep -Fq '/usr/sbin/wlgreet' "$root/config/includes.chroot/usr/bin/zenova-live-wlgreet-session"
grep -Fq '/etc/zenova/wlgreet.toml' "$root/config/includes.chroot/usr/bin/zenova-live-wlgreet-session"
python3 - "$root" <<'PY'
import json, pathlib, sys, tomllib, xml.etree.ElementTree as ET
root = pathlib.Path(sys.argv[1])
json.loads((root / "config/includes.chroot/etc/skel/.config/waybar/config").read_text())
tomllib.loads((root / "config/includes.chroot/etc/zenova/wlgreet.toml").read_text())
layout = (root / "config/includes.chroot/usr/lib/zenova/wlogout-layout").read_text()
decoder = json.JSONDecoder()
index = 0
buttons = []
while index < len(layout):
    while index < len(layout) and layout[index].isspace():
        index += 1
    if index >= len(layout):
        break
    item, index = decoder.raw_decode(layout, index)
    buttons.append(item)
assert {item["label"] for item in buttons} == {"lock", "logout", "suspend", "hibernate", "reboot", "shutdown"}, "Power menu actions are incomplete"
json.loads((root / "config/includes.chroot/etc/zenova/defaults.json").read_text())
rc = ET.parse(root / "config/includes.chroot/etc/skel/.config/labwc/rc.xml")
ET.parse(root / "config/includes.chroot/etc/skel/.config/labwc/menu.xml")
root_context = rc.find("./mouse/context[@name='Root']")
assert root_context is not None, "Root mouse context missing"
left = root_context.find("./mousebind[@button='Left'][@action='Press']")
right = root_context.find("./mousebind[@button='Right'][@action='Press']")
assert left is not None and len(left) == 0, "Desktop left-click must not open a menu"
assert right is not None and right.find("./action[@name='ShowMenu']") is not None, "Desktop right-click must retain context menu"
assert rc.find("./desktops[@number='4']") is not None, "Four Zenova workspaces must be configured"
assert rc.find(".//keybind[@key='W-4']") is not None, "Workspace shortcut Super+4 is missing"
print("Zenova desktop configuration syntax and pointer bindings: OK")
PY
bash -n "$autostart"
bash -n "$root/scripts/validate-desktop.sh"
bash -n "$root/scripts/build-signed-apt-repository.sh"
bash -n "$root/config/includes.chroot/usr/bin/zenova-windows-app"
bash -n "$root/config/includes.chroot/usr/bin/zenova-live-greeter"
bash -n "$root/config/includes.chroot/usr/bin/zenova-live-wlgreet-session"
bash -n "$root/config/includes.chroot/usr/lib/zenova/set-live-password.sh"
bash -n "$root/config/includes.chroot/usr/bin/zenova-winetricks"
bash -n "$root/config/includes.chroot/usr/bin/zenova-update-notify"
python3 -m py_compile \
  "$root/config/includes.chroot/usr/lib/zenova/dock.py" \
  "$root/config/includes.chroot/usr/lib/zenova/launcher.py" \
  "$root/config/includes.chroot/usr/lib/zenova/workspace_switcher.py" \
  "$root/config/includes.chroot/usr/lib/zenova/settings.py" \
  "$root/config/includes.chroot/usr/lib/zenova/control_center.py" \
  "$root/config/includes.chroot/usr/lib/zenova/first_run.py" \
  "$root/config/includes.chroot/usr/lib/zenova/update_manager.py" \
  "$root/config/includes.chroot/usr/lib/zenova/installer_setup.py" \
  "$root/config/includes.chroot/usr/lib/zenova/wallpaper.py" \
  "$root/config/includes.chroot/usr/lib/zenova/setup_wizard.py" \
  "$root/config/includes.chroot/usr/lib/zenova/recovery.py" \
  "$root/config/includes.chroot/usr/lib/zenova/recovery_center.py" \
  "$root/config/includes.chroot/usr/lib/zenova/security_center.py" \
  "$root/config/includes.chroot/usr/lib/zenova/live_welcome.py" \
  "$root/config/includes.chroot/usr/lib/zenova/user_config_migrate.py"

PYTHONPATH="$root/config/includes.chroot/usr/lib/zenova" python3 - <<'PY'
import tempfile
from pathlib import Path
import settings

with tempfile.TemporaryDirectory() as directory:
    settings.USER_SETTINGS = Path(directory) / "zenova" / "settings.json"
    settings.SYSTEM_DEFAULTS = Path(directory) / "system-defaults.json"
    initial = settings.load_settings()
    assert initial["dock"]["position"] == "bottom"
    saved = settings.save_settings({"dock": {"position": "left", "icon_size": 48}})
    assert saved["dock"]["position"] == "left"
    assert saved["dock"]["icon_size"] == 48
    reloaded = settings.load_settings()
    assert reloaded["dock"]["position"] == "left"
    assert reloaded["dock"]["icon_size"] == 48
    try:
        settings.save_settings({"dock": {"position": "invalid"}})
    except ValueError:
        pass
    else:
        raise AssertionError("Invalid preference was accepted")
    assert settings.load_settings()["dock"]["position"] == "left"
print("Zenova user preference persistence and validation: OK")
PY
