#!/usr/bin/env bash
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

failures=0
while IFS= read -r -d "" file; do
  if LC_ALL=C grep -n $'\\r' "$file" >/tmp/zenova-crlf-check.$$ 2>/dev/null; then
    echo "FAIL: CRLF line ending(s) in $file"
    cat /tmp/zenova-crlf-check.$$
    failures=$((failures + 1))
  fi
  if LC_ALL=C grep -nE '\\[[:blank:]]+ "$file" >/tmp/zenova-backslash-check.$$ 2>/dev/null; then
    echo "FAIL: backslash at end of line (including a standalone backslash or whitespace after it) in $file"
    cat /tmp/zenova-backslash-check.$$
    failures=$((failures + 1))
  fi
done < <(find . -type f \( -name "*.sh" -o -name "*.yml" -o -name "*.yaml" -o -name "*.py" \) -not -path "./.git/*" -print0)
rm -f /tmp/zenova-crlf-check.$$ /tmp/zenova-backslash-check.$$

if (( failures )); then
  echo "Source line-ending/continuation check failed: $failures file(s) need correction." >&2
  exit 1
fi
echo "PASS: all shell, YAML and Python files use LF and contain no trailing/standalone backslash continuations."
 "$file" >/tmp/zenova-backslash-check.$$ 2>/dev/null; then
    echo "FAIL: backslash at end of line (including a standalone backslash or whitespace after it) in $file"
    cat /tmp/zenova-backslash-check.$$
    failures=$((failures + 1))
  fi
done < <(find . -type f \( -name "*.sh" -o -name "*.yml" -o -name "*.yaml" -o -name "*.py" \) -not -path "./.git/*" -print0)
rm -f /tmp/zenova-crlf-check.$$ /tmp/zenova-backslash-check.$$

if (( failures )); then
  echo "Source line-ending/continuation check failed: $failures file(s) need correction." >&2
  exit 1
fi
echo "PASS: all shell, YAML and Python files use LF and contain no trailing/standalone backslash continuations."
