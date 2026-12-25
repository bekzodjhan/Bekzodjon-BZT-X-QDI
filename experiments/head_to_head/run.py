"""Head to head at equal bit width: IEEE float, posit, BZT-R32 and BZT-D on real fractions.

The question this answers is narrow on purpose: *for a number in [0, 1]*, which 16/32/64-bit
code keeps the value, and which keeps the distance to the boundary `u = min(f, 1-f)`?

Two metrics, both reported because they disagree:

    value_err = |f_hat - f|                  what a general-purpose format must minimise
    u_bits    = log2(u / |u_hat - u|)        how many bits of the small quantity survive

`u_bits` alone is not enough: it is symmetric in f and 1-f, so a decoder that loses the hull
side scores perfectly while returning the wrong number. Every row therefore also carries the
fraction of samples whose side flipped, and the sweep checks the value error directly.

Formats, all at the same code width:

    f16 / f32 / f64      numpy IEEE
    posit16/32/64        the vendored reference (es = 2)
    bztr32               1 side bit + binary32 of d            (the WP-2 design)
    bztd16/32/64         1 side bit carried by the posit sign, posit of d  (BZT-D, new)
"""
from __future__ import annotations

import json
import pathlib

import numpy as np

from bztqdi import formats as F
from experiments.bztr32_boundary.fractions import boundary_distance, effective_bits, fraction_channels
from experiments.bzt_ledger.datasets import objects

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
STRIDE = 8
SWEEP = 41


def _ieee(bits: int):
    dtype = {16: np.float16, 32: np.float32, 64: np.float64}[bits]
    return lambda x: np.asarray(x, dtype=np.float64).astype(dtype).astype(np.float64)


FORMATS = {
    "f16": (_ieee(16), 11),
    "f32": (_ieee(32), 24),
    "f64": (_ieee(64), 53),
    "posit16": (lambda x: F.posit_roundtrip(x, 16, 2), 14),
    "posit32": (lambda x: F.posit_roundtrip(x, 32, 2), 30),
    "posit64": (lambda x: F.posit_roundtrip(x, 64, 2), 62),
    "bztr32": (F.bzt32_roundtrip, 24),
    "bztd16": (lambda x: F.bztd_roundtrip(x, 16, 2), 14),
    "bztd32": (lambda x: F.bztd_roundtrip(x, 32, 2), 30),
    "bztd64": (lambda x: F.bztd_roundtrip(x, 64, 2), 62),
}


def measure(f: np.ndarray) -> dict[str, dict]:
    f = np.asarray(f, dtype=np.float64)
    u = boundary_distance(f)
    live = u > 0.0
    out = {}
    for name, (fn, cap) in FORMATS.items():
        fh = np.asarray(fn(f), dtype=np.float64)
        err = np.abs(fh - f)
        uh = boundary_distance(fh)
        bits = effective_bits(u, uh, cap=float(cap))
        out[name] = {
            "value_err_median": float(np.median(err)),
            "value_err_p99": float(np.percentile(err, 99)),
            "u_bits_median": float(np.median(bits[live])) if live.any() else 0.0,
            "u_bits_p10": float(np.percentile(bits[live], 10)) if live.any() else 0.0,
            "side_flip": float(np.mean((fh > 0.5) != (f > 0.5))),
            "max_err": float(np.max(err)),
        }
    return out


def sweep() -> list[dict]:
    """One row per u, both sides of the interval, so the hull side is exercised."""
    rows = []
    for u in np.logspace(-12, -0.05, SWEEP):
        for f in (float(u), 1.0 - float(u)):
            got = measure(np.array([f]))
            row = {"u": float(min(f, 1.0 - f)), "f": f}
            for name in FORMATS:
                row[f"{name}_bits"] = got[name]["u_bits_median"]
                row[f"{name}_err"] = got[name]["value_err_median"]
            rows.append(row)
    return rows


def rational_probe(ks: range = range(54, 81)) -> list[dict]:
    """64-bit formats on exact rationals: float64 inputs cannot separate 53 from 62 bits."""
    from fractions import Fraction

    rows = []
    for k in ks:
        for name, truth in (("near1", Fraction(1) - Fraction(1, 2 ** k)),
                            ("near_half", Fraction(1, 2) + Fraction(1, 2 ** k))):
            u = min(truth, 1 - truth)
            got = {}
            f64 = Fraction(float(truth))
            got["f64"] = abs(f64 - truth)
            got["posit64"] = abs(F.posit_decode_exact(F.posit_encode(truth, 64, 2), 64, 2) - truth)
            side = truth > Fraction(1, 2)
            d = (1 - truth) if side else truth
            code = F.posit_encode(-d if side else d, 64, 2)
            v = F.posit_decode_exact(code, 64, 2)
            got["bztd64"] = abs((1 - abs(v) if v < 0 else abs(v)) - truth)
            rows.append({"k": k, "where": name, "u": float(u),
                         "bits": {n: (float(np.log2(float(u) / float(e))) if e else 62.0)
                                  for n, e in got.items()},
                         "err": {n: float(e) for n, e in got.items()}})
    return rows


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    fr = fraction_channels(objects())
    corpus: dict[str, dict] = {}
    pooled: dict[str, list] = {name: [] for name in FORMATS}
    for obj, chans in fr.items():
        for ch, f in chans.items():
            f = np.asarray(f, dtype=np.float64)
            f = f[np.isfinite(f)][::STRIDE]
            if f.size < 16:
                continue
            got = measure(f)
            corpus[f"{obj}/{ch}"] = {"n": int(f.size), "u_median": float(np.median(boundary_distance(f))),
                                     "formats": got}
            for name in FORMATS:
                pooled[name].append(got[name])
    summary = {
        name: {k: float(np.median([row[k] for row in rows])) for k in rows[0]}
        for name, rows in pooled.items() if rows
    }
    worst = {
        name: {"u_bits_p10": float(np.min([row["u_bits_p10"] for row in rows])),
               "value_err_p99": float(np.max([row["value_err_p99"] for row in rows])),
               "side_flip": float(np.max([row["side_flip"] for row in rows]))}
        for name, rows in pooled.items() if rows
    }
    rat = rational_probe()
    rat_summary = {
        name: {"bits_min": float(np.min([r["bits"][name] for r in rat])),
               "bits_median": float(np.median([r["bits"][name] for r in rat]))}
        for name in ("f64", "posit64", "bztd64")}
    state = {"stride": STRIDE, "sweep_points": SWEEP, "summary": summary, "worst_channel": worst,
             "corpus": corpus, "sweep": sweep(), "rational64": rat, "rational64_summary": rat_summary}
    (RESULTS / "head_to_head.json").write_text(json.dumps(state, indent=2), encoding="utf-8")
    print(json.dumps({"summary": summary, "worst_channel": worst,
                      "rational64_summary": rat_summary}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
