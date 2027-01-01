#!/usr/bin/env python3
"""Fail when LICENSE is not the canonical MIT text, or when NOTICE is missing.

GitHub reports a repository licence by fingerprinting LICENSE. Anything appended
after the MIT paragraph -- a third-party data sentence, for instance -- moves the
fingerprint off MIT and the repository shows up as `NOASSERTION`. The sentence is
worth keeping; it just belongs in NOTICE, where GitHub does not look for it.

So: LICENSE is exactly the MIT text and nothing else. NOTICE carries the
third-party terms, and it must name every source the repository actually
references.

Usage:
    python3 scripts/check_license.py
"""
from __future__ import annotations

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MIT_LINES = 21

REQUIRED = [
    "MIT License",
    "Permission is hereby granted, free of charge, to any person obtaining a copy",
    'THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR',
    "SOFTWARE.",
]

# (needle in NOTICE, regexes that count as a reference in the tree)
SOURCES = [
    ("JPL", re.compile(r"\bJPL\b|Horizons", re.IGNORECASE)),
    ("OMNI2", re.compile(r"\bOMNI2\b", re.IGNORECASE)),
    ("TLE", re.compile(r"\bTLE\b|two-line element|NORAD", re.IGNORECASE)),
]

SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "build", "dist"}
SKIP_SUFFIX = {".pdf", ".zip", ".png", ".jpg", ".webp", ".so", ".pyc", ".png"}
SKIP_NAMES = {"LICENSE", "NOTICE", "CHANGELOG.md", "package-lock.json"}


def _referenced(needle_pattern: re.Pattern[str]) -> list[str]:
    hits: list[str] = []
    for p in ROOT.rglob("*"):
        if not p.is_file() or p.suffix in SKIP_SUFFIX or p.name in SKIP_NAMES:
            continue
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        # Notices about notices are not references to the data.
        if "keeps its own terms" in text or "carries no warranty from this project" in text:
            continue
        if needle_pattern.search(text):
            hits.append(str(p.relative_to(ROOT)))
    return hits


def main() -> int:
    problems: list[str] = []

    lic = ROOT / "LICENSE"
    if not lic.exists():
        print("LICENSE is missing", file=sys.stderr)
        return 1
    body = lic.read_text(encoding="utf-8")
    lines = body.splitlines()

    if len(lines) != MIT_LINES:
        problems.append(
            f"LICENSE has {len(lines)} lines, expected {MIT_LINES} "
            "(extra text after the MIT paragraph makes GitHub report NOASSERTION)"
        )
    for needle in REQUIRED:
        if needle not in body:
            problems.append(f"LICENSE is missing the required line: {needle[:50]}")
    if lines and lines[-1].strip() != "SOFTWARE.":
        problems.append(f"LICENSE last line is {lines[-1]!r}, expected 'SOFTWARE.'")

    notice = ROOT / "NOTICE"
    notice_text = notice.read_text(encoding="utf-8") if notice.exists() else ""

    for label, pattern in SOURCES:
        hits = _referenced(pattern)
        notified = label in notice_text
        if hits and not notice.exists():
            problems.append(
                f"{label} is referenced by {len(hits)} file(s) (e.g. {hits[0]}) "
                "but NOTICE does not exist"
            )
        elif hits and not notified:
            problems.append(f"{label} is referenced by {len(hits)} file(s) but NOTICE does not name it")
        elif not hits and notified:
            problems.append(
                f"NOTICE names {label} but no file in the tree references it "
                "-- a notice for data that is not here is not a safeguard"
            )

    if problems:
        print("licence check FAILED", file=sys.stderr)
        for p in problems:
            print(f"  - {p}", file=sys.stderr)
        return 1

    named = [label for label, _ in SOURCES if label in notice_text]
    print(
        f"licence check OK: LICENSE is the {MIT_LINES}-line MIT text; "
        + (f"NOTICE covers {', '.join(named)}" if named else "no third-party dataset referenced")
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
