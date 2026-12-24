"""KV-cache quantisation with the shipped codec, measured inside the real model.

The cache of one layer is a (T, 768) key matrix and a (T, 768) value matrix. Each of the
768 dimensions is a channel of T values, so the container codec applies without a new
format: `encode_object` per layer, tolerance absolute in the channel's span.
"""
from __future__ import annotations

import numpy as np

from bztqdi import fast2l


def quantise_block(x: np.ndarray, tol: float, blocks=None) -> tuple[np.ndarray, int]:
    """x: (T, C) -> (x_hat, bytes); every column is one channel of T values at `tol`."""
    T, C = x.shape
    if blocks is None:
        blocks = tuple(b for b in (32, 64, 128, 256, 512, 1024, 2048, 4096, 8192, 16384) if b <= T)
    out = np.empty_like(x)
    total = 0
    for i in range(C):
        blob, _ = fast2l.encode_best(np.ascontiguousarray(x[:, i]), tol, blocks=blocks)
        rec, _ = fast2l.decode(blob)
        out[:, i] = rec
        total += len(blob)
    return out, total


def make_store(tol: float):
    """A `kv_store` callback for GPT2.forward plus the book-keeping it accumulates."""
    stats = {"bytes": 0, "values": 0, "per_layer": []}

    def store(k: np.ndarray, v: np.ndarray, layer: int):
        # k, v arrive as (heads, T, head_dim); quantise every (head, dim) channel
        kh = np.empty_like(k)
        vh = np.empty_like(v)
        nbytes = 0
        for h in range(k.shape[0]):
            kh[h], nb = quantise_block(k[h], tol)
            vh[h], nb2 = quantise_block(v[h], tol)
            nbytes += nb + nb2
        stats["bytes"] += nbytes
        stats["values"] += k.size + v.size
        stats["per_layer"].append({"layer": layer, "bytes": nbytes,
                                   "values": int(k.size + v.size),
                                   "bits_per_value": 8 * nbytes / (k.size + v.size)})
        return kh, vh

    return store, stats


def error(x: np.ndarray, x_hat: np.ndarray) -> dict:
    denom = float(np.linalg.norm(x))
    return {"rel_frobenius": float(np.linalg.norm(x - x_hat) / denom) if denom else 0.0,
            "max_abs": float(np.max(np.abs(x - x_hat))),
            "span": float(np.ptp(x))}
