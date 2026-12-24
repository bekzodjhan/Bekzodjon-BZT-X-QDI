"""A flat (block-floating-point) mode for the codec: the same bound, a lower bit floor.

The hull code pays one side bit, five exponent bits and at least three mantissa bits per value,
so it cannot go below ~9 bits/value however coarse the tolerance gets. That is a structural
floor, not a tuning problem, and it is why the codec loses to int8 on a KV cache.

This module is the missing configuration, kept deliberately simple: each channel is cut into
blocks of `BLOCK` values, every block stores its own min and max (two float32) and quantises
its values uniformly between them at `bits` bits chosen from the tolerance:

    bits = clamp(ceil(log2(span / tol)), 1, 16)

so the error bound is `span / 2**bits <= tol` and the cost is `bits + 64 / BLOCK` per value.
A block whose values are all equal costs zero payload bits. Nothing is trained and no state is
carried between blocks, so decoding is exact reverse arithmetic.
"""
from __future__ import annotations

import numpy as np

BLOCK = 64
HEADER_BYTES = 8          # two float32: min and max


def _bits_for(span: float, tol: float) -> int:
    if span <= 0.0:
        return 0
    return int(min(16, max(1, np.ceil(np.log2(span / tol)))))


def encode_channel(x: np.ndarray, tol: float) -> tuple[np.ndarray, int]:
    """x: (T,) -> (x_hat, bytes). Block-wise uniform, bit width from the tolerance."""
    n = x.size
    out = np.empty_like(x)
    total = 0
    for start in range(0, n, BLOCK):
        blk = x[start:start + BLOCK]
        lo = float(blk.min())
        span = float(blk.max()) - lo
        bits = _bits_for(span, tol)
        if bits == 0:
            out[start:start + BLOCK] = lo
            total += HEADER_BYTES
            continue
        levels = float(2 ** bits - 1)
        q = np.rint((blk - lo) / span * levels).clip(0, levels)
        out[start:start + BLOCK] = lo + q / levels * span
        total += HEADER_BYTES + int(np.ceil(bits * blk.size / 8))
    return out, total


def encode_matrix(x: np.ndarray, tol: float) -> tuple[np.ndarray, int]:
    """x: (T, C) -> (x_hat, bytes), one independent channel per column."""
    out = np.empty_like(x)
    total = 0
    for i in range(x.shape[1]):
        out[:, i], nb = encode_channel(np.ascontiguousarray(x[:, i]), tol)
        total += nb
    return out, total
