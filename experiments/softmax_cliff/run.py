"""Run the whole softmax-cliff experiment and write raw results.

    python3 -m experiments.softmax_cliff.run

Writes results/*.json and results/*.csv - the raw data every number in the report comes
from - plus results/meta.json with the exact environment. Deterministic: the sample sets
are van der Corput sequences and the gold values are Decimal, so there is no seed to fix.
"""
from __future__ import annotations

import csv
import json
import pathlib
import platform
import sys

import numpy as np

from experiments.softmax_cliff import softmax as S

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"


def _csv(path: pathlib.Path, rows: list[dict]) -> None:
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _json(path: pathlib.Path, payload) -> None:
    path.write_text(json.dumps(payload, indent=1, sort_keys=False), encoding="utf-8")


def main() -> int:
    RESULTS.mkdir(exist_ok=True)

    _json(RESULTS / "meta.json", {
        "python": sys.version.split()[0],
        "numpy": np.__version__,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "deterministic": True,
        "randomness": "none - van der Corput samples and Decimal gold values",
        "kernel_precision": S.KERNEL,
        "formats": list(S.DEFAULT_FORMATS),
    })

    cliffs = [S.measured_cliff(fmt) for fmt in S.DEFAULT_FORMATS]
    _json(RESULTS / "cliff.json", cliffs)

    residuals = S.residual_table()
    _csv(RESULTS / "residual.csv", residuals)

    collapse = S.gradient_collapse()
    _json(RESULTS / "gradient_collapse.json", collapse)

    _json(RESULTS / "sum_to_zero.json", S.sum_to_zero())

    _csv(RESULTS / "distillation.csv", S.distillation())
    _csv(RESULTS / "distillation_resolution.csv", S.distillation_resolution())

    _csv(RESULTS / "log_domain.csv", S.log_domain_table())
    _csv(RESULTS / "residual_representation.csv", S.residual_representation())
    _json(RESULTS / "throughput.json", S.throughput())

    print(f"{'format':<10}{'cliff':>8}{'theory':>9}   collapse   noise floor (m=20)")
    collapse_map = {c["format"]: c["gradient_collapse_margin"] for c in collapse}
    noise = {r["format"]: r["noise_floor"] for r in S.distillation_resolution(
        margins=(20.0,))}
    for c in cliffs:
        theory = c["theory_half_ulp"]
        print(f"{c['format']:<10}{str(c['measured_cliff']):>8}{str(theory):>9}   "
              f"{str(collapse_map[c['format']]):>8}   {noise[c['format']]:.1e}")
    print(f"\nresults -> {RESULTS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
