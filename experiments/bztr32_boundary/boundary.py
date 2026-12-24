"""Measure how well each 32-bit format keeps u = min(f, 1 - f) on real fractions."""
from __future__ import annotations

import math

import numpy as np

from bztqdi.formats import bf16_roundtrip, bzt32_roundtrip, f32_roundtrip, f64_roundtrip, posit32_roundtrip

from .fractions import boundary_distance, effective_bits

STRIDE = 4                      # every 4th sample: keeps posit32 (pure Python) affordable
FORMATS = {
    "bf16": bf16_roundtrip,
    "f32": f32_roundtrip,
    "posit32": posit32_roundtrip,
    "bztr32": bzt32_roundtrip,
    "f64": f64_roundtrip,
}
BITS = {"bf16": 16, "f32": 32, "posit32": 32, "bztr32": 32, "f64": 64}
# significand bits each format can hold: 8, 24, ~30, 24, 53
CAP = {"bf16": 8.0, "f32": 24.0, "posit32": 30.0, "bztr32": 24.0, "f64": 53.0}


def rows(fractions: dict[str, dict[str, np.ndarray]]) -> list[dict]:
    out = []
    for obj, chans in fractions.items():
        for ch, f in chans.items():
            f = np.asarray(f, dtype=np.float64)
            f = f[np.isfinite(f)][::STRIDE]
            if f.size == 0:
                continue
            u = boundary_distance(f)
            row = {"object": obj, "channel": ch, "n": int(f.size),
                   "u_median": float(np.median(u)),
                   "u_p10": float(np.percentile(u, 10)),
                   "frac_u_below_1e4": float(np.mean(u < 1e-4))}
            for name, fn in FORMATS.items():
                f_hat = np.asarray(fn(f), dtype=np.float64)
                u_hat = boundary_distance(f_hat)
                bits = effective_bits(u, u_hat, cap=CAP[name])
                live = u > 0
                row[f"{name}_bits_median"] = float(np.median(bits[live])) if live.any() else 0.0
                row[f"{name}_bits_p01"] = float(np.percentile(bits[live], 1)) if live.any() else 0.0
                row[f"{name}_lost"] = float(np.mean(bits[live] == 0.0)) if live.any() else 0.0
                row[f"{name}_f_maxerr"] = float(np.max(np.abs(f_hat - f)))
            out.append(row)
    return out


def median_bits(rows_: list[dict], fmt: str) -> float:
    vals = [r[f"{fmt}_bits_median"] for r in rows_ if r["n"] > 0]
    return float(np.median(vals)) if vals else 0.0


def theory_bits(fmt: str, u: np.ndarray) -> np.ndarray:
    """One-ulp bound on the bits of u a format can keep.

    binary32/bfloat16/posit32 store f at its own magnitude, so the error is one unit in the
    last place *at magnitude 1* and the bits left on u fall one-for-one as u shrinks:
    u/ulp, i.e. log2(u) + p with p the precision in bits (8, 24, 30). Measured values sit
    1-2 bits above the bound because rounding usually lands nearer than one ulp.
    BZT-R32 stores d = min(f, 1-f) itself, so the error is one ulp of *d* and the bound is
    flat at 24 bits at every u down to the float32 exponent floor.
    """
    u = np.asarray(u, dtype=np.float64)
    if fmt in ("f32", "bf16", "posit32"):
        precision = {"f32": 24.0, "bf16": 8.0, "posit32": 30.0}[fmt]
        return np.clip(np.log2(np.maximum(u, 1e-300)) + precision, 0.0, CAP[fmt])
    return np.full_like(u, CAP["bztr32"])


def sweep(n: int = 61, lo: float = -9.0, hi: float = -0.2) -> list[dict]:
    """Deterministic geometric sweep of u, one row per point: the format's own behaviour."""
    out = []
    for u in np.logspace(lo, hi, n):
        f = np.array([1.0 - float(u)])                # the side BZT-R32 was built for
        u_true = 1.0 - f[0]                           # exact in float64 by Sterbenz
        row = {"u": float(u_true)}
        for name, fn in FORMATS.items():
            f_hat = float(np.asarray(fn(f)).ravel()[0])
            row[name] = float(effective_bits(np.array([u_true]),
                                             np.array([1.0 - f_hat]), cap=CAP[name])[0])
        out.append(row)
    return out


def headline(rows_: list[dict]) -> dict:
    near = [r for r in rows_ if r["u_median"] < 0.05]
    mid = [r for r in rows_ if r["u_median"] >= 0.05]
    def med(rs, fmt):
        v = [r[f"{fmt}_bits_median"] for r in rs]
        return float(np.median(v)) if v else math.nan
    return {
        "channels": len(rows_),
        "near_boundary_channels": len(near),
        "mid_range_channels": len(mid),
        "near": {f: med(near, f) for f in FORMATS},
        "mid": {f: med(mid, f) for f in FORMATS},
    }
