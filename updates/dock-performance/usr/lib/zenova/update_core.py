#!/usr/bin/python3
"""Pure helpers for Zenova's verified component update path."""
from __future__ import annotations

import hashlib
import json
import subprocess
import urllib.request


def is_newer_version(candidate: str, installed: str) -> bool:
    """Return True when candidate is newer under Debian version ordering."""
    result = subprocess.run(
        ["dpkg", "--compare-versions", candidate, "gt", installed],
        capture_output=True, text=True, timeout=10, check=False,
    )
    if result.returncode not in (0, 1):
        raise RuntimeError(result.stderr.strip() or "dpkg version comparison failed")
    return result.returncode == 0


def verify_sha256(payload: bytes, expected: str) -> bool:
    """Verify bytes against a raw SHA-256 digest or a sha256: prefixed digest."""
    expected = expected.strip().lower()
    if expected.startswith("sha256:"):
        expected = expected.split(":", 1)[1]
    if len(expected) != 64 or any(ch not in "0123456789abcdef" for ch in expected):
        return False
    return hashlib.sha256(payload).hexdigest() == expected


def fetch_release_json(request: urllib.request.Request) -> dict:
    """Fetch and decode a bounded GitHub release response."""
    with urllib.request.urlopen(request, timeout=25) as response:
        payload = response.read(1_000_001)
    if len(payload) > 1_000_000:
        raise ValueError("GitHub release metadata exceeds the 1 MiB safety limit.")
    value = json.loads(payload.decode("utf-8"))
    if not isinstance(value, dict):
        raise ValueError("GitHub release metadata has an unexpected format.")
    return value
