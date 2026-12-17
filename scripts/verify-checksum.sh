#!/usr/bin/env bash
# Verify a release artifact against a checksum file obtained from a trusted channel.
set -euo pipefail

if [[ $# -ne 2 ]]; then
  echo "Usage: $0 <SHA256SUMS-file> <artifact>" >&2
  exit 2
fi

sum_file="$1"
artifact="$2"
[[ -f "$sum_file" && -f "$artifact" ]] || {
  echo "Checksum file or artifact not found." >&2
  exit 1
}

# Resolve both paths before changing directory so relative paths keep working.
sum_file="$(cd "$(dirname "$sum_file")" && pwd -P)/$(basename "$sum_file")"
artifact="$(cd "$(dirname "$artifact")" && pwd -P)/$(basename "$artifact")"

grep -Fq -- "  $(basename "$artifact")" "$sum_file" || {
  echo "No checksum entry for artifact." >&2
  exit 1
}

(cd "$(dirname "$artifact")" && sha256sum --check "$sum_file" --ignore-missing)
