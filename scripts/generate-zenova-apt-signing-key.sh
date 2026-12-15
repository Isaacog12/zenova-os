#!/usr/bin/env bash
set -euo pipefail
umask 077

identity="Zenova OS Archive Signing <archive-signing@zenova.invalid>"
output_dir="${1:-$PWD/zenova-signing-material}"

command -v gpg >/dev/null 2>&1 || {
  echo "Install GnuPG before generating the archive key." >&2
  exit 1
}
command -v base64 >/dev/null 2>&1 || {
  echo "base64 is required." >&2
  exit 1
}
if [[ -e "$output_dir" ]]; then
  echo "Refusing to reuse existing output directory: $output_dir" >&2
  echo "Choose a new empty path or securely move the existing key material first." >&2
  exit 1
fi

mkdir -m 0700 -p "$output_dir"
echo "Creating a dedicated RSA-4096 signing key with a two-year expiry."
echo "GnuPG will prompt you to protect the private key with a strong passphrase."
gpg --quick-generate-key "$identity" rsa4096 sign 2y

fingerprint="$(gpg --batch --with-colons --list-secret-keys "$identity" |
  awk -F: '$1 == "fpr" { print toupper($10); exit }')"
[[ -n "$fingerprint" ]] || { echo "Could not read the generated key fingerprint." >&2; exit 1; }

gpg --armor --export-secret-keys "$fingerprint" > "$output_dir/private-key.asc"
gpg --armor --export "$fingerprint" > "$output_dir/public-key.asc"
[[ -s "$output_dir/private-key.asc" && -s "$output_dir/public-key.asc" ]] || {
  echo "Key export failed; do not configure CI with incomplete key material." >&2
  exit 1
}
base64 -w0 "$output_dir/private-key.asc" > "$output_dir/private-key.b64"
base64 -w0 "$output_dir/public-key.asc" > "$output_dir/public-key.b64"
chmod 0600 "$output_dir/private-key.asc" "$output_dir/private-key.b64"
chmod 0644 "$output_dir/public-key.asc" "$output_dir/public-key.b64"
printf '%s\n' "$fingerprint" > "$output_dir/fingerprint.txt"
chmod 0644 "$output_dir/fingerprint.txt"

echo
echo "Zenova archive signing material created."
echo "Fingerprint: $fingerprint"
echo "Private-key base64: $output_dir/private-key.b64 (SECRET; upload only as a protected GitHub Actions secret or equivalent protected CI secret store)"
echo "Private-key passphrase: the one you entered in GnuPG (store it securely; never commit it)"
echo "Public-key base64: $output_dir/public-key.b64 (public)"
echo "Fingerprint file: $output_dir/fingerprint.txt (public)"
echo
echo "Never commit this directory, share the private key in chat, or include it in an ISO."
