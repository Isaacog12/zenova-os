#!/usr/bin/env bash
# Produce a compact handoff from a saved CI log and test report.
set -Eeuo pipefail
if [[ $# -lt 1 || $# -gt 2 ]]; then
  echo "Usage: scripts/collect-failure.sh JOB-LOG [TEST-REPORT]" >&2
  echo "Example: scripts/collect-failure.sh failed-job.log artifacts/test-report.txt" >&2
  exit 2
fi
log="$1"
report="${2:-}"
[[ -f "$log" ]] || { echo "ERROR: job log not found: $log (argument 1)" >&2; exit 2; }
if [[ -n "$report" && ! -f "$report" ]]; then
  echo "ERROR: test report not found: $report (argument 2)" >&2; exit 2
fi
echo "===== LAST 200 CI LOG LINES: $log ====="
tail -n 200 "$log"
if [[ -n "$report" ]]; then
  echo
  echo "===== TEST REPORT: $report ====="
  cat "$report"
fi
