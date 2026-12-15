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
unset password
