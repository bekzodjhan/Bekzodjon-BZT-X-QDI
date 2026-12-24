"""Measure the vectorised BZT-2L against the reference and against the break-even.

    python3 -m experiments.bzt_fast.run

Outputs results/speed_fast.csv, results/identity.json and results/cost_fast.json.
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

from bztqdi import container, fast2l, twolayer
from experiments.bzt_ledger import cost as C
from experiments.bzt_ledger.datasets import inventory, objects

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
ROOT = HERE.parents[1]
TOLERANCES = (1e-2, 1e-3, 1e-4)
SPEED_TOL = 1e-3


def _finite(obj: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    return {k: v[np.isfinite(v)] for k, v in obj.items()}


def _sha(rel: str) -> str:
    p = ROOT / rel
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else ""


def identity(objs: dict) -> dict:
    """Every channel of every object at three tolerances must be byte-identical."""
    checked = mismatched = 0
    worst_gap = 0.0
    for name, obj in objs.items():
        for ch, x in _finite(obj).items():
            for tol in TOLERANCES:
                a, _ = twolayer.encode_best(x, tol)
                b, _ = fast2l.encode_best(x, tol)
                checked += 1
                if a != b:
                    mismatched += 1
                xa, _ = twolayer.decode(a)
                xb, _ = fast2l.decode(b)
                worst_gap = max(worst_gap, float(np.max(np.abs(xa - xb))))
    return {"configurations": checked, "byte_mismatches": mismatched,
            "decoded_max_abs_gap": worst_gap}


def speed(objs: dict) -> list[dict]:
    rows = []
    for name, obj in objs.items():
        x = _finite(obj)
        mb = sum(v.nbytes for v in x.values()) / 1e6
        n = sum(v.size for v in x.values())
        t0 = time.perf_counter(); ref_blob = container.encode_object(x, SPEED_TOL)
        t_ref = time.perf_counter() - t0
        t0 = time.perf_counter(); fast_blob = container.encode_object(x, SPEED_TOL, fast=True)
        t_fast = time.perf_counter() - t0
        t0 = time.perf_counter(); container.decode_object(ref_blob)
        d_ref = time.perf_counter() - t0
        t0 = time.perf_counter(); container.decode_object(fast_blob)
        d_fast = time.perf_counter() - t0
        rows.append({
            "object": name, "values": n, "payload_mb": round(mb, 4),
            "ref_encode_mb_s": mb / t_ref, "fast_encode_mb_s": mb / t_fast,
            "speedup": t_ref / t_fast,
            "ref_decode_mb_s": mb / d_ref, "fast_decode_mb_s": mb / d_fast,
            "ref_bytes": len(ref_blob), "fast_bytes": len(fast_blob),
            "bytes_delta_percent": 100.0 * (len(fast_blob) / len(ref_blob) - 1.0),
            "ref_bits_per_value": 8 * len(ref_blob) / n,
            "fast_bits_per_value": 8 * len(fast_blob) / n,
        })
    return rows


def cost_block(rows: list[dict]) -> dict:
    """Re-run the ledger's cost model with the measured encoder speed."""
    ref_bits = float(np.median([r["ref_bits_per_value"] for r in rows]))
    fast_bits = float(np.median([r["fast_bits_per_value"] for r in rows]))
    ref_enc = float(np.median([r["ref_encode_mb_s"] for r in rows]))
    fast_enc = float(np.median([r["fast_encode_mb_s"] for r in rows]))
    fast_dec = float(np.median([r["fast_decode_mb_s"] for r in rows]))
    zfp_bits, zfp_enc, zfp_dec = 10.49, 303.0, 294.0        # ledger, same tolerance
    out = {"bits": {"ref": ref_bits, "fast": fast_bits, "zfp": zfp_bits},
           "encode_mb_s": {"ref": ref_enc, "fast": fast_enc, "zfp": zfp_enc},
           "decode_mb_s": {"fast": fast_dec, "zfp": zfp_dec},
           "breakeven_mb_s": C.breakeven_encode_mb_s(fast_bits, zfp_bits, zfp_enc, zfp_dec, fast_dec),
           "workloads": []}
    for w in C.WORKLOADS:
        entry = {"workload": w["name"], "results": {}}
        for label, bits, enc in (("float64_raw", 64.0, 1e9), ("zfp", zfp_bits, zfp_enc),
                                 ("bzt_ref", ref_bits, ref_enc), ("bzt_fast", fast_bits, fast_enc)):
            dec = 1e9 if label == "float64_raw" else (zfp_dec if label == "zfp" else fast_dec)
            entry["results"][label] = C.annual_cost(bits, enc, dec, w)
        entry["saving_vs_zfp_percent"] = 100.0 * (1.0 - entry["results"]["bzt_fast"]["total_usd"]
                                                 / entry["results"]["zfp"]["total_usd"])
        entry["saving_vs_float64_percent"] = 100.0 * (1.0 - entry["results"]["bzt_fast"]["total_usd"]
                                                     / entry["results"]["float64_raw"]["total_usd"])
        out["workloads"].append(entry)
    return out


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    objs = objects()
    ident = identity(objs)
    rows = speed(objs)
    costs = cost_block(rows)

    with (RESULTS / "speed_fast.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    (RESULTS / "identity.json").write_text(json.dumps(ident, indent=2), encoding="utf-8")
    (RESULTS / "cost_fast.json").write_text(json.dumps(costs, indent=2), encoding="utf-8")
    meta = {
        "python": sys.version.split()[0], "numpy": np.__version__,
        "platform": platform.platform(),
        "tolerance": SPEED_TOL,
        "sha256": {"fast2l": _sha("bztqdi/fast2l.py"), "twolayer": _sha("bztqdi/twolayer.py"),
                   "data": [r["sha256"] for r in inventory()][:1]},
        "elapsed_s": round(time.perf_counter() - t0, 1),
        "identity": ident,
    }
    (RESULTS / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    print(f"identity: {ident['configurations']} configurations, "
          f"{ident['byte_mismatches']} byte mismatches, decoded gap {ident['decoded_max_abs_gap']}")
    for r in rows:
        print(f"  {r['object']:<9} ref {r['ref_encode_mb_s']:5.2f} MB/s -> fast "
              f"{r['fast_encode_mb_s']:5.2f} MB/s ({r['speedup']:4.1f}x)  "
              f"bytes {r['bytes_delta_percent']:+5.2f}%  bits {r['fast_bits_per_value']:5.2f}")
    print(f"break-even encoder speed now {costs['breakeven_mb_s']:.3f} MB/s; "
          f"measured {costs['encode_mb_s']['fast']:.2f} MB/s")
    for w in costs["workloads"]:
        print(f"  {w['workload']:<28} zfp {w['results']['zfp']['total_usd']:8.2f}  "
              f"bzt_fast {w['results']['bzt_fast']['total_usd']:8.2f} USD/yr "
              f"({w['saving_vs_zfp_percent']:+5.1f}% vs zfp)")
    print(f"{meta['elapsed_s']}s -> {RESULTS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
