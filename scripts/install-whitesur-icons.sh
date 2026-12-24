#!/usr/bin/env bash
set -Eeuo pipefail
ICON_URL="https://sourceforge.net/projects/whitesur-icon-theme.mirror/files/2026-09-10/2026-09-10%20source%20code.tar.gz/download"
ICON_SHA256="4138dbfcaed118b2d5550e22a24a2b36eca51ab3573bcf178449ebf9f4ce1f85"
CURSOR_COMMIT="e190baf618ed95ee217d2fd45589bd309b37672b"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
for cmd in curl sha256sum tar git gtk-update-icon-cache; do command -v "$cmd" >/dev/null; done
curl --fail --silent --show-error --location "$ICON_URL" -o "$WORK/icons.tar.gz"
printf '%s  %s\n' "$ICON_SHA256" "$WORK/icons.tar.gz" | sha256sum --check --status
tar -xzf "$WORK/icons.tar.gz" -C "$WORK"
ICON_ROOT="$(find "$WORK" -mindepth 1 -maxdepth 2 -type f -name install.sh -printf '%h\n' | head -n1)"
test -n "$ICON_ROOT" && test -s "$ICON_ROOT/COPYING"
grep -q "GNU GENERAL PUBLIC LICENSE" "$ICON_ROOT/COPYING"
bash "$ICON_ROOT/install.sh" --dest /usr/share/icons --name WhiteSur --theme default --alternative --kde-plasma
git clone --quiet --filter=blob:none --no-checkout https://github.com/vinceliuice/WhiteSur-cursors.git "$WORK/cursors"
git -C "$WORK/cursors" checkout --quiet "$CURSOR_COMMIT"
test "$(git -C "$WORK/cursors" rev-parse HEAD)" = "$CURSOR_COMMIT"
test -d "$WORK/cursors/dist" && test -s "$WORK/cursors/LICENSE"
install -d /usr/share/icons/WhiteSur-cursors
cp -a "$WORK/cursors/dist/." /usr/share/icons/WhiteSur-cursors/
install -D -m 0644 "$WORK/cursors/LICENSE" /usr/share/doc/whitesur-cursors/copyright
install -D -m 0644 "$ICON_ROOT/COPYING" /usr/share/doc/whitesur-icon-theme/copyright
install -D -m 0644 "$ICON_ROOT/README.md" /usr/share/doc/whitesur-icon-theme/README.upstream

write_app_icon() {
  local path="$1" glyph="$2"
  cat > "$path" <<SVG
<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128">
 <defs>
  <linearGradient id="zenova" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#69b7ff"/><stop offset=".52" stop-color="#6677f5"/><stop offset="1" stop-color="#9a62e8"/></linearGradient>
  <filter id="shadow" x="-30%" y="-30%" width="160%" height="170%"><feGaussianBlur in="SourceAlpha" stdDeviation="4"/><feOffset dy="4"/><feComponentTransfer><feFuncA type="linear" slope=".25"/></feComponentTransfer><feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter>
 </defs>
 <rect x="9" y="8" width="110" height="110" rx="27" fill="url(#zenova)" filter="url(#shadow)"/>
 <path d="$glyph" fill="none" stroke="#fff" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
SVG
}
ensure_alias() {
  local theme="$1" name="$2" custom="$3"
  if find -L "$theme/apps" \( -type f -o -type l \) -name "$name.*" -print -quit | grep -q .; then return 0; fi
  ln -sfn "$custom.svg" "$theme/apps/scalable/$name.svg"
}
for theme in /usr/share/icons/WhiteSur /usr/share/icons/WhiteSur-dark /usr/share/icons/WhiteSur-light; do
  [[ -d "$theme" ]] || continue
  install -d "$theme/apps/scalable" "$theme/places/scalable" "$theme/status/symbolic"
  write_app_icon "$theme/apps/scalable/zenova-files.svg" "M28 48h29l9 10h34v34H28z M28 48V39h29l9 9"
  write_app_icon "$theme/apps/scalable/zenova-browser.svg" "M64 27a37 37 0 1 0 0 74a37 37 0 1 0 0-74 M27 64h74 M64 27c-19 18-19 56 0 74 M64 27c19 18 19 56 0 74"
  write_app_icon "$theme/apps/scalable/zenova-terminal.svg" "M34 43l20 17-20 17 M62 80h31"
  write_app_icon "$theme/apps/scalable/zenova-settings.svg" "M64 30v10 M64 88v10 M30 64h10 M88 64h10 M40 40l8 8 M80 80l8 8 M88 40l-8 8 M48 80l-8 8 M64 48a16 16 0 1 0 0 32a16 16 0 1 0 0-32"
  write_app_icon "$theme/apps/scalable/zenova-software.svg" "M39 48h50l-5 49H44z M48 48c0-22 32-22 32 0 M64 62v20 M54 72h20"
  write_app_icon "$theme/apps/scalable/zenova-launchpad.svg" "M35 35h17v17H35z M56 35h17v17H56z M77 35h17v17H77z M35 56h17v17H35z M56 56h17v17H56z M77 56h17v17H77z M35 77h17v17H35z M56 77h17v17H56z M77 77h17v17H77z"
  write_app_icon "$theme/apps/scalable/zenova-installer.svg" "M34 42h60v47H34z M45 42V32h38v10 M52 57h24 M52 70h24 M64 89v12 M51 101h26"
  write_app_icon "$theme/apps/scalable/zenova-control-center.svg" "M32 42h64 M32 64h64 M32 86h64 M50 42a7 7 0 1 0 0 .1 M78 64a7 7 0 1 0 0 .1 M58 86a7 7 0 1 0 0 .1"
  write_app_icon "$theme/apps/scalable/zenova-trash-empty.svg" "M39 43h50l-4 54H43z M34 34h60 M51 34v-7h26v7 M53 53v31 M75 53v31"
  write_app_icon "$theme/apps/scalable/zenova-trash-full.svg" "M39 43h50l-4 54H43z M34 34h60 M51 34v-7h26v7 M53 53v31 M75 53v31 M48 64h32"
  ensure_alias "$theme" org.gnome.Nautilus zenova-files
  ensure_alias "$theme" org.gnome.Files zenova-files
  ensure_alias "$theme" nautilus zenova-files
  ensure_alias "$theme" firefox-esr zenova-browser
  ensure_alias "$theme" firefox zenova-browser
  ensure_alias "$theme" org.gnome.Terminal zenova-terminal
  ensure_alias "$theme" gnome-terminal zenova-terminal
  ensure_alias "$theme" org.gnome.Settings zenova-settings
  ensure_alias "$theme" gnome-control-center zenova-settings
  ensure_alias "$theme" org.gnome.Software zenova-software
  ensure_alias "$theme" gnome-software zenova-software
  ensure_alias "$theme" zenova-launchpad zenova-launchpad
  ensure_alias "$theme" zenova-control-center zenova-control-center
  ensure_alias "$theme" zenova-installer zenova-settings
  for start_dir in "$theme/apps/scalable" "$theme/apps/symbolic" "$theme/places/scalable" "$theme/places/symbolic"; do
    [[ -d "$start_dir" ]] || continue
    ln -sfn "$theme/apps/scalable/zenova-launchpad.svg" "$start_dir/start-here.svg"
    ln -sfn "$theme/apps/scalable/zenova-launchpad.svg" "$start_dir/start-here-symbolic.svg"
  done
  [[ -e "$theme/places/scalable/user-trash.svg" ]] || ln -sfn zenova-trash-empty.svg "$theme/places/scalable/user-trash.svg"
  [[ -e "$theme/places/scalable/user-trash-full.svg" ]] || ln -sfn zenova-trash-full.svg "$theme/places/scalable/user-trash-full.svg"
  write_status_if_missing() {
    local path="$1"
    if [[ -s "$path" ]]; then cat >/dev/null; else cat > "$path"; fi
  }
  write_status_if_missing "$theme/status/symbolic/network-wireless-signal-excellent-symbolic.svg" <<'SVG'
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill="currentColor" d="M1 9.2C7.1 3.8 16.9 3.8 23 9.2L21.2 11C16.1 6.5 7.9 6.5 2.8 11zM5 13.2c4-3.5 10-3.5 14 0l-1.8 1.8c-3-2.6-7.4-2.6-10.4 0zM9 17.1c1.7-1.4 4.3-1.4 6 0L12 21z"/></svg>
SVG
  write_status_if_missing "$theme/status/symbolic/battery-level-100-symbolic.svg" <<'SVG'
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill="currentColor" d="M16 4V2h-8v2H4v18h16V4zm2 16H6V6h12z"/><path fill="currentColor" d="M8 8h8v12H8z"/></svg>
SVG
  write_status_if_missing "$theme/status/symbolic/audio-volume-high-symbolic.svg" <<'SVG'
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill="currentColor" d="M3 9v6h4l5 4V5L7 9zm12-1.5v9a5.5 5.5 0 0 0 0-9zm0-4v2a9 9 0 0 1 0 13v2a11 11 0 0 0 0-17z"/></svg>
SVG
  write_status_if_missing "$theme/status/symbolic/audio-volume-muted-symbolic.svg" <<'SVG'
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill="currentColor" d="M3 9v6h4l5 4V5L7 9zm13.6 0L15.2 10.4 17.8 13l-2.6 2.6 1.4 1.4 2.6-2.6 2.6 2.6 1.4-1.4-2.6-2.6 2.6-2.6-1.4-1.4-2.6 2.6z"/></svg>
SVG
  write_status_if_missing "$theme/status/symbolic/settings-symbolic.svg" <<'SVG'
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill="currentColor" d="M19.4 13a7.8 7.8 0 0 0 0-2l2-1.5-2-3.4-2.4 1a7.8 7.8 0 0 0-1.7-1L15 3h-4l-.4 3.1a7.8 7.8 0 0 0-1.7 1l-2.4-1-2 3.4 2 1.5a7.8 7.8 0 0 0 0 2l-2 1.5 2 3.4 2.4-1a7.8 7.8 0 0 0 1.7 1L11 21h4l.4-3.1a7.8 7.8 0 0 0 1.7-1l2.4 1 2-3.4zM13 15.5a3.5 3.5 0 1 1 0-7 3.5 3.5 0 0 1 0 7"/></svg>
SVG
  write_status_if_missing "$theme/status/symbolic/bluetooth-active-symbolic.svg" <<'SVG'
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill="currentColor" d="M17.7 7.7 12 2v8L7.7 5.7 6.3 7.1 11.2 12l-4.9 4.9 1.4 1.4L12 14v8l5.7-5.7-4.3-4.3zm-3.7-.9 1.6 1.6L14 10zm1.6 8.8L14 17.2V14z"/></svg>
SVG
  write_status_if_missing "$theme/status/symbolic/airplane-mode-symbolic.svg" <<'SVG'
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill="currentColor" d="M21 16v-2l-8-5V3.5a1.5 1.5 0 0 0-3 0V9l-8 5v2l8-2.5V20l-2 1.5V23l3.5-1 3.5 1v-1.5L13 20v-6.5z"/></svg>
SVG
  write_status_if_missing "$theme/status/symbolic/night-light-symbolic.svg" <<'SVG'
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path fill="currentColor" d="M12 2a9 9 0 1 0 10 12A8 8 0 0 1 12 2zm-1 4a6 6 0 0 0 7 10 7 7 0 1 1-7-10z"/></svg>
SVG
  find "$theme" \( -type f -o -type l \) \( -iname '*apple*' -o -iname '*safari*' -o -iname '*facetime*' -o -iname '*imessage*' -o -iname '*itunes*' -o -iname '*keynote*' -o -iname '*garageband*' -o -iname '*imovie*' -o -iname '*photobooth*' \) -delete
  while IFS= read -r -d '' file; do
    if grep -Eiq 'Apple Inc\.|Apple Computer|Safari Browser|FaceTime|iMessage' "$file"; then rm -f "$file"; fi
  done < <(find "$theme" -type f -name '*.svg' -print0)
  # Zenova apps wear the matching WhiteSur icon.
  for pair in Store:softwarecenter Files:file-manager Browser:web-browser \
    Notes:accessories-text-editor Gallery:org.gnome.Loupe Music:gnome-music Battery:org.gnome.PowerStats \
    DataSaver:utilities-system-monitor Recovery:deja-dup ControlCenter:preferences-system \
    LockScreen:lock-screen MissionControl:preferences-system-windows \
    DesktopWidgets:preferences-system-time; do
    source="$(find -L "$theme/apps" -name "${pair#*:}.svg" -print -quit)"
    if [[ -n "$source" ]]; then
      # shellcheck disable=SC2001
      low="$(echo "${pair%:*}" | sed 's/[A-Z]/-\L&/g')"
      for name in "name.zenova.${pair%:*}" "zenova${low}"; do
        cp -L --remove-destination "$source" "$theme/apps/scalable/$name.svg"
      done
    else
      echo "note: no WhiteSur icon for ${pair%:*}"
    fi
  done
  sed -i 's/^Inherits=.*/Inherits=Adwaita,hicolor/' "$theme/index.theme"
  gtk-update-icon-cache -f "$theme"
done

# Python's upstream desktop file uses an absolute pixmap path. Keep the
# original icon, but also register the same artwork in the permitted hicolor
# theme so the ISO audit can verify theme resolution without changing packages.
PYTHON_ICON=/usr/share/pixmaps/python3.13.xpm
if [[ -s "$PYTHON_ICON" ]]; then
  install -D -m 0644 "$PYTHON_ICON" \
    /usr/share/icons/hicolor/apps/scalable/python3.13.xpm
else
  echo "Required Python desktop icon is missing: $PYTHON_ICON" >&2
  exit 1
fi

test -d /usr/share/icons/WhiteSur-cursors/cursors
install -d /usr/share/icons/default
cat > /usr/share/icons/default/index.theme <<'EOF'
[Icon Theme]
Name=Default
Comment=WhiteSur cursor theme
Inherits=WhiteSur-cursors
EOF
echo "Pinned WhiteSur icon theme, Zenova custom artwork, and WhiteSur cursors installed."
