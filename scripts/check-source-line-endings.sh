#!/usr/bin/env bash
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT" || exit 1

failures=0
while IFS= read -r -d "" file; do
  if LC_ALL=C grep -n $'\r' "$file" >/tmp/zenova-crlf-check.$$ 2>/dev/null; then
    echo "FAIL: CRLF line ending(s) in $file"
    cat /tmp/zenova-crlf-check.$$
    failures=$((failures + 1))
  fi
  case "$file" in
    ./.github/workflows/*.yml|./.github/workflows/*.yaml)
      if LC_ALL=C grep -nE '\\[[:blank:]]+$|^[[:space:]]*\\[[:space:]]*$' "$file" >/tmp/zenova-backslash-check.$$ 2>/dev/null; then
        echo "FAIL: whitespace after a trailing backslash or standalone backslash line in $file"
        cat /tmp/zenova-backslash-check.$$
        failures=$((failures + 1))
      fi
      ;;
  esac
  case "$file" in
    *.py|*.sh)
      if LC_ALL=C grep -nE '\\\\$' "$file" >/tmp/zenova-double-backslash-check.$$ 2>/dev/null; then
        echo "FAIL: doubled backslash at end of line in $file"
        cat /tmp/zenova-double-backslash-check.$$
        failures=$((failures + 1))
      fi
      ;;
  esac
done < <(find . -type f \( -name "*.sh" -o -name "*.yml" -o -name "*.yaml" -o -name "*.py" \) -not -path "./.git/*" -print0)
rm -f /tmp/zenova-crlf-check.$$ /tmp/zenova-backslash-check.$$ /tmp/zenova-double-backslash-check.$$
if (( failures )); then
  echo "Source line-ending/continuation check failed: $failures file(s) need correction." >&2
  exit 1
fi
echo "PASS: source files use LF; no doubled trailing backslashes or unsafe workflow continuations."
