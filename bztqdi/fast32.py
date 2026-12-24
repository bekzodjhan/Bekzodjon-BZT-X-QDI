"""BZT-R32 as a kernel: encode/decode/round-trip plus the u-space metric.

`bztqdi.formats.bzt32_encode` is the reference (clear, one `np.where` per step). This module
is the same arithmetic arranged for throughput, and it adds the one quantity the AI and
telemetry measurements need: how many bits of `u = min(x, 1-x)` a stored value kept.

The format is unchanged: bit 31 is the hull side, bits 0..30 hold binary32 of
`d = min(x, 1-x)`. Nothing here may change the bytes -- `test_fast32` compares it against the
reference on 1 M values.
"""
from __future__ import annotations

import numpy as np

SIDE = np.uint32(0x80000000)
MAG = np.uint32(0x7FFFFFFF)
CAP_BITS = 24.0


def encode(x) -> np.ndarray:
    a = np.asarray(x, dtype=np.float64)
    if a.size:
        if not np.all(np.isfinite(a)):
            raise ValueError("BZT-R32 needs finite input")
        if a.min() < 0.0 or a.max() > 1.0:
            raise ValueError("BZT-R32 domain is [0,1]")
    side = a > 0.5
    d = np.where(side, 1.0 - a, a).astype(np.float32)
    codes = d.view(np.uint32) & MAG
    codes |= side.view(np.uint8).astype(np.uint32) << np.uint32(31)
    return codes


def decode(codes) -> np.ndarray:
    c = np.asarray(codes, dtype=np.uint32)
    d = (c & MAG).view(np.float32).astype(np.float64)
    return np.where(c >= SIDE, 1.0 - d, d)


def roundtrip(x) -> np.ndarray:
    return decode(encode(x))


def boundary_distance(x) -> np.ndarray:
    a = np.asarray(x, dtype=np.float64)
    return np.minimum(a, 1.0 - a)


def bits_on_u(x, x_hat, cap: float = CAP_BITS) -> np.ndarray:
    """log2(u / |u_hat - u|) per value, capped at 0 and at the code width."""
    u = boundary_distance(x)
    err = np.abs(boundary_distance(x_hat) - u)
    out = np.zeros_like(u)
    live = u > 0.0
    exact = live & (err == 0.0)
    approx = live & (err > 0.0)
    out[approx] = np.log2(u[approx] / err[approx])
    out[exact] = cap
    return np.clip(out, 0.0, cap)
