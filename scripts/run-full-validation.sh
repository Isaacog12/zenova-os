#!/usr/bin/env bash
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT" || exit 1
mkdir -p artifacts/full-validation
: > artifacts/full-validation/summary-rows.md
: > artifacts/full-validation/failure-rows.md
summary="${GITHUB_STEP_SUMMARY:-/dev/null}"
failures=0
run_check() {
  local label="$1" logfile="$2"; shift 2
  printf '\n===== %s =====\n' "$label"
  if "$@" >"artifacts/full-validation/$logfile" 2>&1; then
    cat "artifacts/full-validation/$logfile"
    printf 'PASS: %s\n' "$label"
    echo "| $label | PASS | artifacts/full-validation/$logfile |" >> "artifacts/full-validation/summary-rows.md"
  else
    local status=$?
    cat "artifacts/full-validation/$logfile"
    printf 'FAIL: %s (exit %s)\n' "$label" "$status" >&2
    echo "| $label | FAIL (exit $status) | artifacts/full-validation/$logfile |" >> "artifacts/full-validation/summary-rows.md"
    echo "| $label | FAIL | $status | artifacts/full-validation/$logfile |" >> "artifacts/full-validation/failure-rows.md"
    failures=$((failures + 1))
  fi
}
run_tool_check() {
  local label="$1" executable="$2" logfile="$3"
  shift 3
  if ! command -v "$executable" >/dev/null 2>&1; then
    printf 'MISSING TOOL: %s (%s is not installed)\n' "$label" "$executable" | tee "artifacts/full-validation/$logfile"
    echo "| $label | MISSING TOOL ($executable) | artifacts/full-validation/$logfile |" >> "artifacts/full-validation/summary-rows.md"
    echo "| $label | MISSING TOOL ($executable) | N/A | artifacts/full-validation/$logfile |" >> "artifacts/full-validation/failure-rows.md"
    failures=$((failures + 1))
    return
  fi
  run_check "$label" "$logfile" "$@"
}
run_check "Source line endings and shell continuations" line-endings.log bash scripts/check-source-line-endings.sh
run_tool_check "ShellCheck" shellcheck shellcheck.log bash -c 'find scripts config installer tests -type f \( -name "*.sh" -o -name "*.bash" -o -name "*.hook.chroot" \) -print0 | xargs -0 -r shellcheck'
run_tool_check "Pyflakes" pyflakes3 pyflakes.log bash -c 'find installer scripts config/includes.chroot tests -type f -name "*.py" -print0 | xargs -0 -r pyflakes3'
run_tool_check "Yamllint" yamllint yamllint.log bash -c 'find . -type f \( -name "*.yml" -o -name "*.yaml" \) -not -path "./.git/*" -print0 | xargs -0 -r yamllint -s'
run_tool_check "actionlint" actionlint actionlint.log bash -c 'find .github/workflows -type f -name "*.yml" -print0 | xargs -0 -r actionlint -color'
run_tool_check "xmllint" xmllint xmllint.log bash -c 'find config tests -type f -name "*.xml" -print0 | xargs -0 -r -n1 xmllint --noout'
run_tool_check "desktop-file-validate" desktop-file-validate desktop-files.log bash -c 'find config/includes.chroot/usr/share/applications -type f -name "*.desktop" -print0 | xargs -0 -r -n1 desktop-file-validate'
# The script body is single-quoted intentionally so its variables expand in the child shell.
# shellcheck disable=SC2016
run_tool_check "glib-compile-schemas" glib-compile-schemas glib-schemas.log bash -c '
  set -euo pipefail
  count=0
  while IFS= read -r -d "" schema_file; do
    schema_dir="$(dirname "$schema_file")"
    temp="$(mktemp -d)"
    cp -a "$schema_dir"/. "$temp"/
    glib-compile-schemas --strict "$temp"
    rm -rf "$temp"
    count=$((count + 1))
    echo "PASS: $schema_dir"
  done < <(find config -type f -name "*.gschema.xml" -print0)
  if (( count == 0 )); then
    temp="$(mktemp -d)"
    cat > "$temp/org.zenova.ci.gschema.xml" <<SCHEMA
<schemalist>
  <schema id="org.zenova.ci" path="/org/zenova/ci/">
    <key name="enabled" type="b"><default>true</default></key>
  </schema>
</schemalist>
SCHEMA
    glib-compile-schemas --strict "$temp"
    rm -rf "$temp"
    echo "PASS: glib-compile-schemas compiler smoke test (no source GSettings schemas are checked into this branch)"
  fi
'
run_tool_check "Python unit tests" python3 python-tests.log python3 -m unittest discover -s tests -v
run_tool_check "Existing Zenova source validators" bash zenova-validators.log bash scripts/validate-ci.sh
{
  echo "# Zenova full validation results"
  echo
  echo "## Failed or missing checks"
  echo
  echo "| Check | Status | Exit code | Log file |"
  echo "|---|---|---:|---|"
  if [[ -s artifacts/full-validation/failure-rows.md ]]; then
    cat artifacts/full-validation/failure-rows.md
  else
    echo "| None | PASS | 0 | — |"
  fi
  echo
  echo "## All check results"
  echo
  echo "| Check | Result | Log |"
  echo "|---|---|---|"
  cat "artifacts/full-validation/summary-rows.md" 2>/dev/null || true
  echo
  echo "**Result:** $failures failing or missing check(s)."
} >> "$summary"
if (( failures )); then
  echo "Full validation failed: $failures check(s) failed or tools were missing. Failed/missing checks:" >&2
  cat artifacts/full-validation/failure-rows.md >&2
  echo "Inspect the listed log files under artifacts/full-validation/." >&2
  exit 1
fi
echo "All requested validators and Python tests passed."
