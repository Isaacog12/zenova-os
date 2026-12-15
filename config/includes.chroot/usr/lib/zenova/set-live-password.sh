#!/bin/sh
# Replace Debian Live's shared password with a per-boot random credential.
set -eu
umask 077

if ! id zenova >/dev/null 2>&1; then
  echo "Zenova live user does not exist; refusing to start the greeter." >&2
  exit 1
fi
if ! getent passwd _greetd >/dev/null 2>&1; then
  echo "greetd service account is missing; refusing to expose a live password." >&2
  exit 1
fi

password="$(od -An -N24 -tx1 /dev/urandom | tr -d ' \n')"
if [ "${#password}" -ne 48 ]; then
  echo "Could not generate a strong live-session password." >&2
  exit 1
fi

printf 'zenova:%s\n' "$password" | chpasswd --crypt-method YESCRYPT
install -d -o root -g _greetd -m 0750 /run/zenova-greetd
install -o root -g _greetd -m 0640 /dev/null /run/zenova-greetd/password
printf '%s\n' "$password" > /run/zenova-greetd/password
# Show the one-boot credential on the graphical greeter background. The
# password remains readable only by root and the greetd group in /run.
cat > /run/zenova-greetd/credential.svg <<SVG
<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080" viewBox="0 0 1920 1080">
  <defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#090d19"/><stop offset="0.55" stop-color="#171b38"/><stop offset="1" stop-color="#241b4d"/></linearGradient></defs>
  <rect width="1920" height="1080" fill="url(#bg)"/>
  <circle cx="1600" cy="220" r="360" fill="#7868ff" opacity=".12"/>
  <circle cx="260" cy="900" r="420" fill="#39b8e8" opacity=".08"/>
  <g font-family="Noto Sans, sans-serif" text-anchor="middle" fill="#f4f5ff">
    <text x="960" y="330" font-size="28" letter-spacing="9" fill="#b8b1ff">A NEW ERA OF COMPUTING</text>
    <text x="960" y="425" font-size="76" font-weight="700">Welcome to Zenova</text>
    <text x="960" y="855" font-size="28" fill="#c7cbe3">Temporary Live USB sign-in password</text>
    <text x="960" y="925" font-size="42" font-weight="600" letter-spacing="5">$password</text>
    <text x="960" y="985" font-size="22" fill="#aeb5d4">Sign in as zenova. This password is regenerated at every Live boot.</text>
  </g>
</svg>
SVG
if ! command -v rsvg-convert >/dev/null 2>&1; then
  echo "rsvg-convert is required to render the graphical Live credential screen." >&2
  exit 1
fi
rsvg-convert --output /run/zenova-greetd/credential.png /run/zenova-greetd/credential.svg
cat > /run/zenova-greetd/greeter.css <<'CSS'
window {
  background-image: url("file:///run/zenova-greetd/credential.png");
  background-size: cover;
  background-position: center;
}
box#body {
  background-color: rgba(9, 13, 25, 0.88);
  border-radius: 18px;
  padding: 30px;
}
CSS
chown root:_greetd /run/zenova-greetd/credential.svg /run/zenova-greetd/credential.png /run/zenova-greetd/greeter.css
chmod 0640 /run/zenova-greetd/credential.svg /run/zenova-greetd/credential.png /run/zenova-greetd/greeter.css
unset password
