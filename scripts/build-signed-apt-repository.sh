#!/usr/bin/env bash
set -euo pipefail

# Build a signed static APT repository. This script never creates or stores a key.
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
packages_dir="${1:-$root/dist/packages}"
repo_dir="${2:-$root/dist/apt-repository}"
suite="${ZENOVA_APT_SUITE:-stable}"
codename="${ZENOVA_APT_CODENAME:-trixie}"
key_file="${ZENOVA_APT_SIGNING_KEY_FILE:-}"
key_fingerprint="${ZENOVA_APT_SIGNING_FINGERPRINT:-}"
key_passphrase="${ZENOVA_APT_SIGNING_KEY_PASSPHRASE:-}"

[[ -d "$packages_dir" ]] || { echo "Package directory not found: $packages_dir" >&2; exit 1; }
[[ -n "$key_file" && -s "$key_file" ]] || { echo "Set ZENOVA_APT_SIGNING_KEY_FILE to an externally protected private-key export." >&2; exit 1; }
[[ -n "$key_fingerprint" ]] || { echo "Set ZENOVA_APT_SIGNING_FINGERPRINT to the expected signing-key fingerprint." >&2; exit 1; }
[[ -n "$key_passphrase" ]] || { echo "Set ZENOVA_APT_SIGNING_KEY_PASSPHRASE for the encrypted archive key." >&2; exit 1; }
command -v apt-ftparchive >/dev/null
command -v gpg >/dev/null
command -v dpkg-deb >/dev/null

mapfile -t debs < <(find "$packages_dir" -maxdepth 1 -type f -name '*.deb' -print | sort)
(( ${#debs[@]} > 0 )) || { echo "No Debian packages found." >&2; exit 1; }
for package in "${debs[@]}"; do
  dpkg-deb --info "$package" >/dev/null
done

gnupg_home="$(mktemp -d)"
trap 'rm -rf "$gnupg_home"' EXIT
chmod 700 "$gnupg_home"
passphrase_file="$gnupg_home/passphrase"
printf '%s' "$key_passphrase" > "$passphrase_file"
chmod 600 "$passphrase_file"
gpg --batch --homedir "$gnupg_home" --import "$key_file" >/dev/null 2>&1
actual_fingerprint="$(gpg --batch --homedir "$gnupg_home" --with-colons --fingerprint | awk -F: '$1=="fpr" {print $10; exit}')"
[[ "$actual_fingerprint" == "${key_fingerprint// /}" ]] || {
  echo "Imported key fingerprint does not match the approved fingerprint." >&2
  exit 1
}

pool="$repo_dir/pool/$suite/main"
binary="$repo_dir/dists/$suite/main/binary-amd64"
mkdir -p "$pool" "$binary"
install -m 0644 "${debs[@]}" "$pool/"
(
  cd "$repo_dir"
  apt-ftparchive packages "pool/$suite/main" > "$binary/Packages"
  gzip -n -9 -c "$binary/Packages" > "$binary/Packages.gz"
  apt-ftparchive \
    -o APT::FTPArchive::Release::Origin="Zenova" \
    -o APT::FTPArchive::Release::Label="Zenova OS" \
    -o APT::FTPArchive::Release::Suite="$suite" \
    -o APT::FTPArchive::Release::Codename="$codename" \
    -o APT::FTPArchive::Release::Architectures="amd64" \
    -o APT::FTPArchive::Release::Components="main" \
    release "dists/$suite" > "dists/$suite/Release"
  gpg --batch --yes --pinentry-mode loopback --passphrase-file "$passphrase_file" --homedir "$gnupg_home" --local-user "$actual_fingerprint" \
    --digest-algo SHA256 --clearsign --output "dists/$suite/InRelease" "dists/$suite/Release"
  gpg --batch --yes --pinentry-mode loopback --passphrase-file "$passphrase_file" --homedir "$gnupg_home" --local-user "$actual_fingerprint" \
    --digest-algo SHA256 --detach-sign --output "dists/$suite/Release.gpg" "dists/$suite/Release"
)
echo "Created signed $suite APT repository at $repo_dir"
echo "Verify InRelease and Release.gpg with the matching public key before publishing."
