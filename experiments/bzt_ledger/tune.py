"""Tuning the hull codec on real telemetry: block search space and container backend.

The ledger's numbers used one configuration for every object: blocks (512...16384) and lzma6.
That is a default, not a tuned choice. This script searches, per object and per error target,
over the block set and the container backend, keeps only configurations that meet the target
(worst error relative to span, verified by decoding), and reports the smallest stream.

Nothing here changes the format: block size is a header field and the backend is chosen per
container by the decoder. This is tuning, and its effect is measured against the ledger's own
default rows and against zfp at zfp's measured worst error.
"""
from __future__ import annotations

import csv
import json
import pathlib
import time

import numpy as np

from bztqdi import container
from experiments.bzt_ledger.datasets import objects

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
LEDGER = RESULTS / "ledger.csv"

BLOCK_SETS = {
    "default": (512, 1024, 2048, 4096, 8192, 16384),
    "small": (64, 128, 256, 512, 1024, 2048, 4096),
    "mixed": (64, 128, 256, 512, 1024, 2048, 4096, 8192, 16384),
}
BACKENDS = ("lzma6", "zlib9") + (("brotli11",) if "brotli11" in container.backends() else ())


def finite_only(obj: dict) -> tuple[dict, int]:
    """OMNI2 carries fill values; the codec refuses them, so they are masked out, not patched."""
    out = {}
    dropped = 0
    for name, values in obj.items():
        keep = np.isfinite(values)
        dropped += int((~keep).sum())
        out[name] = values[keep]
    return out, dropped


def worst_rel_span(rec: dict, obj: dict) -> float:
    worst = 0.0
    for name, values in obj.items():
        span = float(np.ptp(values)) or 1.0
        worst = max(worst, float(np.abs(rec[name] - values).max()) / span)
    return worst


def run_one(obj: dict, tol: float, blocks_name: str, backend: str) -> dict:
    t0 = time.perf_counter()
    blob = container.encode_object(obj, tol, backend=backend, blocks=BLOCK_SETS[blocks_name])
    enc = time.perf_counter() - t0
    t0 = time.perf_counter()
    rec, _meta = container.decode_object(blob)
    dec = time.perf_counter() - t0
    n = sum(v.size for v in obj.values())
    return {"blocks": blocks_name, "backend": backend, "bytes": len(blob),
            "bits_per_value": 8 * len(blob) / n, "worst_err_rel_span": worst_rel_span(rec, obj),
            "encode_s": enc, "decode_s": dec}


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    objs = objects()
    ledger = list(csv.DictReader(LEDGER.open(encoding="utf-8")))
    zfp = {(r["object"], r["param"]): r for r in ledger if r["method"].startswith("zfp")}
    base = {(r["object"], r["param"]): r for r in ledger if r["method"] == "bzt2l"}

    out_path = RESULTS / "tuned.json"
    rows = []
    if out_path.exists():
        rows = json.loads(out_path.read_text(encoding="utf-8")).get("rows", [])
    done = {(r["object"], r["param"]) for r in rows}

    def save() -> None:
        out_path.write_text(json.dumps({"rows": rows}, indent=2), encoding="utf-8")

    for name, raw_obj in objs.items():
        obj, dropped = finite_only(raw_obj)
        for param in ("0.01", "0.001", "0.0001"):
            if (name, param) not in zfp or (name, param) in done:
                continue
            tol = float(param)
            candidates = []
            for blocks_name in BLOCK_SETS:
                for backend in BACKENDS:
                    got = run_one(obj, tol, blocks_name, backend)
                    got["meets_target"] = got["worst_err_rel_span"] <= tol * 1.0000001
                    candidates.append(got)
            ok = [c for c in candidates if c["meets_target"]]
            best = min(ok, key=lambda c: c["bytes"]) if ok else None
            default = next(c for c in candidates
                           if c["blocks"] == "default" and c["backend"] == "lzma6")
            row = {
                "object": name, "param": param,
                "default_bits": default["bits_per_value"],
                "tuned_bits": best["bits_per_value"] if best else None,
                "tuned_blocks": best["blocks"] if best else None,
                "tuned_backend": best["backend"] if best else None,
                "tuned_worst_err": best["worst_err_rel_span"] if best else None,
                "tuned_encode_s": best["encode_s"] if best else None,
                "tuned_decode_s": best["decode_s"] if best else None,
                "zfp_bits": float(zfp[(name, param)]["bits_per_value"]),
                "zfp_worst_err": float(zfp[(name, param)]["worst_err_rel_span"]),
                "nonfinite_dropped": dropped,
                "ledger_bzt2l_bits": float(base[(name, param)]["bits_per_value"])
                if (name, param) in base else None,
            }
            if best:
                row["gain_vs_default"] = row["default_bits"] / row["tuned_bits"]
                row["gain_vs_zfp"] = row["zfp_bits"] / row["tuned_bits"]
            rows.append(row)
            save()
            print(f"  {name:8s} {param:>7s}: default {row['default_bits']:5.2f} -> tuned "
                  f"{row['tuned_bits']:5.2f} bit ({row['tuned_blocks']}/{row['tuned_backend']})"
                  f"  zfp {row['zfp_bits']:5.2f}  gain {row['gain_vs_zfp']:.2f}x", flush=True)

    gains_default = [r["gain_vs_default"] for r in rows if r.get("gain_vs_default")]
    gains_zfp = [r["gain_vs_zfp"] for r in rows if r.get("gain_vs_zfp")]
    summary = {
        "rows": rows,
        "mean_gain_vs_default": float(np.mean(gains_default)),
        "min_gain_vs_default": float(np.min(gains_default)),
        "max_gain_vs_default": float(np.max(gains_default)),
        "min_gain_vs_zfp": float(np.min(gains_zfp)),
        "max_gain_vs_zfp": float(np.max(gains_zfp)),
        "rows_beat_zfp": int(sum(1 for g in gains_zfp if g > 1.0)),
        "rows_total": len(rows),
    }
    (RESULTS / "tuned.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"tuning: {summary['mean_gain_vs_default']:.3f}x fewer bits on average "
          f"({summary['min_gain_vs_default']:.3f} - {summary['max_gain_vs_default']:.3f}); "
          f"versus zfp {summary['min_gain_vs_zfp']:.2f}x - {summary['max_gain_vs_zfp']:.2f}x, "
          f"{summary['rows_beat_zfp']}/{summary['rows_total']} rows")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
