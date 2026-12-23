#!/usr/bin/env python3
"""Pre-publication check: flag personal data patterns in tracked files.

Looks for real-looking email addresses, absolute home-directory paths and
IBANs in every file tracked by Git. Exits 1 if any are found. It never prints
the full match, only the file, line and kind of finding, so the CI log does not
repeat the data it warns about.
"""
from __future__ import annotations

import re
import subprocess
import sys

ALLOWED_EMAIL_DOMAINS = (
    "example.com", "example.org", "example.nl",
    "users.noreply.github.com", "anthropic.com",
)
PATTERNS = {
    "email address": re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+\.)+[A-Za-z]{2,}"),
    "home directory path": re.compile(r"(/Users/|/home/)(?!runner/|user/|<)[A-Za-z0-9._-]+/"),
    "IBAN": re.compile(r"\b[A-Z]{2}\d{2}[A-Z]{4}\d{10}\b"),
}
SKIP_SUFFIXES = (".png", ".jpg", ".ico", ".woff", ".woff2", ".ttf", ".otf")


def tracked_files() -> list[str]:
    out = subprocess.run(["git", "ls-files"], capture_output=True, text=True, check=True)
    return [f for f in out.stdout.splitlines() if not f.endswith(SKIP_SUFFIXES)]


def scan(path: str) -> list[tuple[int, str]]:
    findings = []
    try:
        lines = open(path, encoding="utf-8").read().splitlines()
    except (UnicodeDecodeError, FileNotFoundError):
        return findings
    for n, line in enumerate(lines, 1):
        for kind, rx in PATTERNS.items():
            for m in rx.finditer(line):
                if kind == "email address" and m.group(0).lower().endswith(ALLOWED_EMAIL_DOMAINS):
                    continue
                findings.append((n, kind))
    return findings


def main() -> int:
    total = 0
    for path in tracked_files():
        for line, kind in scan(path):
            print(f"{path}:{line}: possible {kind}")
            total += 1
    if total:
        print(f"\n{total} possible personal-data finding(s). Remove them, or use example values.")
        return 1
    print("No personal-data patterns found in tracked files.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
