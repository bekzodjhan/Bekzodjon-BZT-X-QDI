"""Run the boundary experiment: real fractions -> results/boundary.{csv,json}.

    python3 -m experiments.bztr32_boundary.run
"""
from __future__ import annotations

import csv
import hashlib
import json
import pathlib
import platform
import sys
import time

import numpy as np

from experiments.bzt_ledger.datasets import objects

from . import boundary as B
from .fractions import fraction_channels

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"


def _sha(rel: str) -> str:
    p = HERE.parents[1] / rel
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else ""


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    fr = fraction_channels(objects())
    rows = B.rows(fr)
    curve = B.sweep()
    head = B.headline(rows)

    with (RESULTS / "boundary.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    with (RESULTS / "sweep.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(curve[0]))
        w.writeheader()
        w.writerows(curve)

    meta = {
        "python": sys.version.split()[0],
        "numpy": np.__version__,
        "platform": platform.platform(),
        "stride": B.STRIDE,
        "cap": B.CAP,
        "python_source_sha256": _sha("bztqdi/formats.py"),
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "headline": head,
    }
    (RESULTS / "boundary.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    print(f"channels {head['channels']}: {head['near_boundary_channels']} near the boundary, "
          f"{head['mid_range_channels']} mid-range")
    for group in ("near", "mid"):
        cells = "  ".join(f"{k} {v:5.1f}" for k, v in head[group].items())
        print(f"  {group:4s} bits on u: {cells}")
    print(f"{meta['elapsed_s']}s -> {RESULTS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
