#!/usr/bin/env python3
"""Fail when the three places that state a version disagree.

`pyproject.toml` reads the version from `bztqdi.__version__`, so those two
cannot drift. `README.md` is prose and can, which is how the package sat at
0.1.0 while the README announced v0.30.0.

Run from the repository root:

    python3 tools/verify/check_version_sync.py
"""
from __future__ import annotations

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import bztqdi  # noqa: E402


def pyproject_version(text: str) -> str | None:
    if re.search(r'^dynamic\s*=\s*\[[^\]]*"version"', text, re.M):
        m = re.search(r'^version\s*=\s*\{\s*attr\s*=\s*"([^"]+)"\s*\}', text, re.M)
        if m is None:
            return None                     # dynamic, read from the module below
        return None
    m = re.search(r'^version\s*=\s*"([^"]+)"', text, re.M)
    return m.group(1) if m else None


def readme_version(text: str) -> str | None:
    m = re.search(r"\bv(\d+\.\d+\.\d+)\b", text)
    return m.group(1) if m else None


def main() -> int:
    module = bztqdi.__version__
    declared = pyproject_version((ROOT / "pyproject.toml").read_text())
    stated = readme_version((ROOT / "README.md").read_text())

    problems: list[str] = []
    if declared is not None and declared != module:
        problems.append(f"pyproject.toml says {declared}, bztqdi.__version__ is {module}")
    if stated is None:
        problems.append("README.md states no vX.Y.Z version")
    elif stated != module:
        problems.append(f"README.md says v{stated}, bztqdi.__version__ is {module}")

    if problems:
        print("version mismatch", file=sys.stderr)
        for p in problems:
            print(f"  - {p}", file=sys.stderr)
        return 1

    source = "dynamic" if declared is None else "static"
    print(f"version OK: {module} (pyproject {source}, README, module)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
