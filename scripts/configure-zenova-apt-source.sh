#!/usr/bin/env bash
set -euo pipefail

# Embed the public trust anchor and APT source into a live image before
# live-build runs. The private signing key is never used by this script.
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
key_b64="${ZENOVA_APT_PUBLIC_KEY_B64:-}"
repo_url="${ZENOVA_APT_REPOSITORY_URL:-}"
expected_fingerprint="${ZENOVA_APT_SIGNING_FINGERPRINT:-}"

[[ -n "$key_b64" && -n "$repo_url" && -n "$expected_fingerprint" ]] || {
  echo "Set ZENOVA_APT_PUBLIC_KEY_B64, ZENOVA_APT_REPOSITORY_URL and ZENOVA_APT_SIGNING_FINGERPRINT." >&2
  exit 1
}
[[ "$repo_url" == https://* && "$repo_url" != *[[:space:]]* ]] || {
  echo "The Zenova APT repository URL must be an HTTPS URL without whitespace." >&2
  exit 1
}
command -v gpg >/dev/null 2>&1 || { echo "gpg is required." >&2; exit 1; }

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
printf '%s' "$key_b64" | base64 --decode > "$tmp/public-key.asc"
[[ -s "$tmp/public-key.asc" ]] || { echo "Decoded public key is empty." >&2; exit 1; }
actual="$(gpg --batch --show-keys --with-colons --fingerprint "$tmp/public-key.asc" |
  awk -F: '$1 == "fpr" { print toupper($10); exit }')"
expected="$(printf '%s' "$expected_fingerprint" | tr -d '[:space:]' | tr '[:lower:]' '[:upper:]')"
[[ -n "$actual" && "$actual" == "$expected" ]] || {
  echo "Public key fingerprint does not match ZENOVA_APT_SIGNING_FINGERPRINT." >&2
  exit 1
}

includes="$root/config/includes.chroot"
install -d "$includes/usr/share/keyrings" "$includes/etc/apt/sources.list.d"
gpg --batch --yes --dearmor --output "$includes/usr/share/keyrings/zenova-archive-keyring.gpg" "$tmp/public-key.asc"
chmod 0644 "$includes/usr/share/keyrings/zenova-archive-keyring.gpg"
printf 'deb [arch=amd64 signed-by=/usr/share/keyrings/zenova-archive-keyring.gpg] %s stable main\n' "$repo_url" \
  > "$includes/etc/apt/sources.list.d/zenova.list"
chmod 0644 "$includes/etc/apt/sources.list.d/zenova.list"
echo "Embedded verified Zenova APT public key and source: $repo_url"
