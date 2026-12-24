#!/bin/sh
# Keep Zenova's identity: dpkg-divert stops Debian package upgrades restoring theirs.
set -eu
for f in /usr/lib/os-release /etc/issue /etc/issue.net; do
  dpkg-divert --local --rename --divert "$f.debian" --add "$f" >/dev/null
done
cat > /usr/lib/os-release <<'OS'
NAME="Zenova OS"
PRETTY_NAME="Zenova OS 0.1"
ID=zenova
ID_LIKE=debian
VERSION="0.1"
VERSION_ID="0.1"
VERSION_CODENAME=trixie
DEBIAN_CODENAME=trixie
LOGO=zenova
HOME_URL="https://github.com/Isaacog12/zenova-os"
OS
ln -sf ../usr/lib/os-release /etc/os-release
printf '%s\n' 'Zenova OS 0.1 \n \l' > /etc/issue
echo 'Zenova OS 0.1' > /etc/issue.net
: > /etc/motd
install -Dm644 /usr/share/plymouth/themes/zenova/logo.png /usr/share/pixmaps/zenova.png
if [ -f /etc/gdm3/greeter.dconf-defaults ] && ! grep -q zenova /etc/gdm3/greeter.dconf-defaults; then
  printf "\n[org/gnome/login-screen]\nlogo='/usr/share/pixmaps/zenova.png'\n" >> /etc/gdm3/greeter.dconf-defaults
fi
