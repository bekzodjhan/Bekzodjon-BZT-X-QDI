"""Re-check every prior-art URL. Network-dependent, so the test suite only checks shape.

Run this by hand when the table is edited:

    python3 -m experiments.prior_art.check_sources            # fetch each URL
    python3 -m experiments.prior_art.check_sources --offline  # shape only
"""
from __future__ import annotations

import json
import pathlib
import sys
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
SOURCES = HERE / "sources.json"
REQUIRED = {"id", "title", "url", "verified", "covers", "ours", "verdict"}
VERDICTS = {"KNOWN", "PARTLY NEW", "NEW"}


def load() -> list[dict]:
    return json.loads(SOURCES.read_text(encoding="utf-8"))["sources"]


def check_shape(sources: list[dict]) -> list[str]:
    problems = []
    seen = set()
    for row in sources:
        missing = REQUIRED - set(row)
        if missing:
            problems.append(f"{row.get('id', '?')}: missing {sorted(missing)}")
        if row.get("verdict") not in VERDICTS:
            problems.append(f"{row.get('id', '?')}: verdict {row.get('verdict')!r} not in {VERDICTS}")
        if not str(row.get("url", "")).startswith("https://"):
            problems.append(f"{row.get('id', '?')}: url is not https")
        if row.get("id") in seen:
            problems.append(f"duplicate id {row.get('id')}")
        seen.add(row.get("id"))
    return problems


def fetch(url: str) -> tuple[int | None, str]:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=25) as response:
            return response.status, response.headers.get("content-type", "")
    except Exception as exc:                      # noqa: BLE001 - reported, not raised
        return None, f"{type(exc).__name__}: {exc}"


def main(argv: list[str]) -> int:
    sources = load()
    problems = check_shape(sources)
    if problems:
        for problem in problems:
            print("SHAPE", problem)
        return 1
    print(f"{len(sources)} sources, shape ok")
    if "--offline" in argv:
        return 0
    bad = 0
    for row in sources:
        status, kind = fetch(row["url"])
        ok = status in (200, 202)
        bad += not ok
        print(f"  {'OK ' if ok else 'BAD'} {status} {row['id']:26s} {kind[:40]}")
    print("all sources resolve" if not bad else f"{bad} sources did not resolve")
    return 0 if not bad else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
