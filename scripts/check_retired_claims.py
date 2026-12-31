#!/usr/bin/env python3
"""Fail when a retired claim is quoted without its retraction marker (audit finding P1-2).

The v0.30 strike withdrew the "5.25 bits beats int8" headline, but the v0.29 section twenty lines
below still sold it. Prose alone is not a gate: this check makes the retraction structural. A line
that contains a retired phrase must also contain a marker (`superseded`, `withdrawn`, `bekor`), or
the build fails.

    python3 scripts/check_retired_claims.py      # exit 0 = clean, 1 = a bare quote exists
"""
from __future__ import annotations

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]

# Phrases that only appear in a retracted claim. Keep them specific enough that legitimate
# wording elsewhere does not trip the check.
RETIRED = (
    r"beats int8",
    r"above int8",
    r"35\s?%\s?less memory",
    r"yaxshiroq.{0,40}35\s?%",
    r"\+0\.9 points",
)
MARKERS = ("superseded", "withdrawn", "bekor", "retracted", "C-Q03", "C-Q04")

SKIP_DIRS = {".git", ".venv", "node_modules", "__pycache__", "experiments"}


def documents() -> list[pathlib.Path]:
    out = []
    for p in ROOT.rglob("*.md"):
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        out.append(p)
    return sorted(out)


def main() -> int:
    bad = []
    for path in documents():
        lines = path.read_text(encoding="utf-8").splitlines()
        for i, line in enumerate(lines):
            if not any(re.search(pat, line, re.IGNORECASE) for pat in RETIRED):
                continue
            # the marker may be on the quoted line or in the retraction that follows it
            window = " ".join(lines[i:i + 3]).lower()
            if not any(m.lower() in window for m in MARKERS):
                bad.append(f"{path.relative_to(ROOT)}:{i + 1}: {line.strip()[:120]}")
    if bad:
        print("retired claim quoted without a marker (add `superseded by v0.30` or link CLAIMS.md):")
        print("\n".join(bad))
        return 1
    print(f"retired-claim check: clean ({len(documents())} documents)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
