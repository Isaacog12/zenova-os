#!/usr/bin/env python3
"""Lightweight repository secret scanner for accidental credential commits."""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", ".venv", "node_modules", "dist", "build", "__pycache__"}
MAX_FILE_BYTES = 5 * 1024 * 1024
PATTERNS = (
    ("private-key", re.compile(r"-----BEGIN (?:ENCRYPTED |RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----")),
    ("pgp-private-key", re.compile(r"-----BEGIN PGP " + r"PRIVATE KEY BLOCK-----")),
    ("github-token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}\b")),
    ("github-pat", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{40,}\b")),
    ("aws-access-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("slack-token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
)


def scan_tree(root: Path) -> list[tuple[str, str]]:
    findings: list[tuple[str, str]] = []
    for path in root.rglob("*"):
        if not path.is_file() or path.is_symlink():
            continue
        if any(part in SKIP_DIRS for part in path.parts) or path.stat().st_size > MAX_FILE_BYTES:
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for label, pattern in PATTERNS:
            if pattern.search(content):
                findings.append((str(path.relative_to(root)), label))
    return findings


def main() -> int:
    findings = scan_tree(ROOT)
    if findings:
        for path, kind in findings:
            print(f"Possible {kind} detected in {path}", file=sys.stderr)
        print("Secret scan failed. Remove the credential and rotate it immediately.", file=sys.stderr)
        return 1
    print("Repository secret scan: no supported credential patterns found.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
