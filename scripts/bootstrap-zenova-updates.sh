#!/usr/bin/env bash
set -euo pipefail

repo_url="${1:-}"
expected_fingerprint="${2:-}"
if [[ "$EUID" -ne 0 ]]; then
  echo "Run this bootstrap with administrator privileges: sudo bash $0 <repo-url> <fingerprint>" >&2
  exit 1
fi
[[ "$repo_url" == https://* && "$repo_url" != *[[:space:]]* ]] || {
  echo "Provide the official HTTPS Zenova APT repository URL." >&2
  exit 1
}
[[ -n "$expected_fingerprint" ]] || {
  echo "Provide the independently confirmed Zenova archive-key fingerprint." >&2
  exit 1
}
for command in curl gpg apt-get; do
  command -v "$command" >/dev/null 2>&1 || {
    echo "Required command is missing: $command" >&2
    exit 1
  }
done

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
curl --fail --show-error --location --proto '=https' --tlsv1.2 \
  "$repo_url/zenova-archive-keyring.asc" -o "$tmp/zenova-archive-keyring.asc"
actual="$(gpg --batch --show-keys --with-colons --fingerprint "$tmp/zenova-archive-keyring.asc" |
  awk -F: '$1 == "fpr" { print toupper($10); exit }')"
expected="$(printf '%s' "$expected_fingerprint" | tr -d '[:space:]' | tr '[:lower:]' '[:upper:]')"
[[ -n "$actual" && "$actual" == "$expected" ]] || {
  echo "The downloaded Zenova key does not match the independently confirmed fingerprint." >&2
  exit 1
}

install -d -m 0755 /usr/share/keyrings /etc/apt/sources.list.d
gpg --batch --yes --dearmor --output /usr/share/keyrings/zenova-archive-keyring.gpg "$tmp/zenova-archive-keyring.asc"
chmod 0644 /usr/share/keyrings/zenova-archive-keyring.gpg
printf 'deb [arch=amd64 signed-by=/usr/share/keyrings/zenova-archive-keyring.gpg] %s stable main\n' "$repo_url" \
  > /etc/apt/sources.list.d/zenova.list
chmod 0644 /etc/apt/sources.list.d/zenova.list

echo "Refreshing APT metadata. APT will reject unsigned or invalid Zenova repository metadata."
apt-get update
echo "Installing the updateable Zenova desktop package. Review and confirm the APT transaction."
apt-get -o Dpkg::Options::=--force-confold install --no-install-recommends zenova-desktop
echo "Zenova update bootstrap completed. Open Zenova Software Updates to check for future releases."
