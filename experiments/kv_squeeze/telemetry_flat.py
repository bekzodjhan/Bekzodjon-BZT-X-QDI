"""Strike 5: flat v1 on real telemetry, against zfp at the *same* measured worst error.

The ledger compares BZT-2L with zfp at matched worst error and shows a 45.9 % saving. Flat v1 is
the format the cache line produced; the question this script answers is whether it is worth
anything on the data where the programme already wins. Every row calibrates flat's tolerance so
that the *measured* worst error, relative to the object's span, is no worse than zfp's own
measured worst error at the same ledger parameter.
"""
from __future__ import annotations

import csv
import json
import pathlib

import numpy as np

from bztqdi import flat
from experiments.bzt_ledger.datasets import objects

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
LEDGER = HERE.parent / "bzt_ledger" / "results" / "ledger.csv"
BLOCKS = (64, 192)


def flat_object(obj: dict, tol: float, block: int) -> tuple[int, float]:
    total = 0
    worst = 0.0
    for values in obj.values():
        span = float(np.ptp(values)) or 1.0
        for start in range(0, values.size, block):
            chunk = np.ascontiguousarray(values[start:start + block])
            blob = flat.encode_channel(chunk, tol, block=block)
            out = flat.decode_channel(blob)
            total += len(blob)
            worst = max(worst, float(np.abs(out - chunk).max()) / span)
    return total, worst


def fit(obj: dict, target: float, block: int) -> tuple[int, float, float]:
    lo, hi = 1e-6, 0.2
    for _ in range(20):
        mid = np.sqrt(lo * hi)
        _, worst = flat_object(obj, mid, block)
        if worst > target:
            lo = mid
        else:
            hi = mid
    tol = float(np.sqrt(lo * hi))
    total, worst = flat_object(obj, tol, block)
    return total, tol, worst


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    objs = objects()
    ledger = list(csv.DictReader(LEDGER.open(encoding="utf-8")))
    zfp = {(r["object"], r["param"]): r for r in ledger if r["method"].startswith("zfp")}
    bzt = {(r["object"], r["param"]): r for r in ledger if r["method"] == "bzt2l"}

    rows = []
    for name in ("GOES16", "ISS", "OMNI2"):
        obj = objs[name]
        values = sum(v.size for v in obj.values())
        for param in ("0.01", "0.001", "0.0001"):
            ref = zfp.get((name, param))
            if ref is None:
                continue
            target = float(ref["worst_err_rel_span"])
            for block in BLOCKS:
                total, tol, worst = fit(obj, target, block)
                row = {
                    "object": name, "param": param, "block": block,
                    "target_worst_err": target, "flat_worst_err": worst,
                    "flat_tolerance": tol, "flat_bits": 8 * total / values,
                    "zfp_bits": float(ref["bits_per_value"]),
                    "bzt2l_bits": float(bzt[(name, param)]["bits_per_value"])
                    if (name, param) in bzt else None,
                }
                row["flat_vs_zfp"] = row["zfp_bits"] / row["flat_bits"]
                row["flat_vs_bzt2l"] = (row["bzt2l_bits"] / row["flat_bits"]
                                        if row["bzt2l_bits"] else None)
                rows.append(row)
                print(f"  {name:8s} err<={target:.1e} block {block:3d}: flat "
                      f"{row['flat_bits']:5.2f} bit  zfp {row['zfp_bits']:5.2f}  "
                      f"bzt2l {row['bzt2l_bits']:5.2f}  -> flat/zfp {row['flat_vs_zfp']:.2f}x",
                      flush=True)

    wins = sum(1 for r in rows if r["flat_vs_zfp"] > 1.0)
    (RESULTS / "telemetry_flat.json").write_text(
        json.dumps({"rows": rows, "flat_beats_zfp": wins, "rows_total": len(rows)}, indent=2),
        encoding="utf-8")
    print(f"flat beats zfp at matched worst error in {wins}/{len(rows)} rows")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
