"""KV-cache stores compared on identical data, with the bytes a real cache would pay.

    bf16           16 bits per value
    int8/int6/int4 per-channel symmetric integers + one float32 scale per channel
    bzt            the shipped hull codec (BZT-2L), tolerance absolute in the channel span
    flat           the block-uniform mode (`bztqdi.flat`), tolerance absolute per block
    flat+qalloc    flat with per-dimension tolerances from the model's own queries

No store keeps a float copy: every value the model sees has been through the round trip.
"""
from __future__ import annotations

import numpy as np

from bztqdi import flat
from experiments.kv_squeeze import variants as V


def _int_roundtrip(x: np.ndarray, levels: int) -> tuple[np.ndarray, int]:
    amax = np.abs(x).max(axis=0)
    amax = np.where(amax == 0, 1.0, amax)
    scale = amax / (levels - 1)
    q = np.round(x / scale).clip(-(levels - 1), levels - 1)
    bits = {256: 8, 64: 6, 16: 4}[levels]
    return q * scale, (bits * x.size + 7) // 8 + 4 * x.shape[1]


def _bf16(x: np.ndarray) -> tuple[np.ndarray, int]:
    b = x.astype(np.float32).view(np.uint32)
    rounded = (b + 0x7FFF + ((b >> 16) & 1)) & 0xFFFF0000
    return rounded.view(np.float32).astype(np.float64), 2 * x.size


def _flat_weighted(x: np.ndarray, tol: float, weights: np.ndarray | None) -> tuple[np.ndarray, int]:
    """flat mode per channel, optionally with a per-channel tolerance multiplier."""
    out = np.empty_like(x)
    total = 0
    for i in range(x.shape[1]):
        t_i = tol if weights is None else float(tol * weights[i])
        blob = flat.encode_channel(np.ascontiguousarray(x[:, i]), t_i)
        out[:, i] = flat.decode_channel(blob)
        total += len(blob)
    return out, total


def store_for(name: str, tol: float = 1e-2, qweights: np.ndarray | None = None):
    """name: bf16 | int8 | int6 | int4 | bzt | flat | flat+qalloc. Returns (kv_store, stats)."""
    stats = {"bytes": 0, "values": 0, "per_layer": []}

    def one(matrix: np.ndarray, head: int, kind: str):
        if name == "bzt":
            return V.encode_variant(matrix, tol, "base")
        if name == "flat":
            return _flat_weighted(matrix, tol, None)
        if name == "flat+qalloc":
            use = qweights[head] if (kind == "k" and qweights is not None) else None
            return _flat_weighted(matrix, tol, use)
        if name == "int8":
            return _int_roundtrip(matrix, 256)
        if name == "int6":
            return _int_roundtrip(matrix, 64)
        if name == "int4":
            return _int_roundtrip(matrix, 16)
        if name == "bf16":
            return _bf16(matrix)
        raise ValueError(f"unknown store {name!r}")

    def store(k: np.ndarray, v: np.ndarray, layer: int):
        kh = np.empty_like(k)
        vh = np.empty_like(v)
        before = stats["bytes"]
        for h in range(k.shape[0]):
            kh[h], nb1 = one(k[h], h, "k")
            vh[h], nb2 = one(v[h], h, "v")
            stats["bytes"] += nb1 + nb2
            stats["values"] += k[h].size + v[h].size
        stats["per_layer"].append({"layer": layer, "bits": 8 * (stats["bytes"] - before)
                                   / (2 * k.size)})
        return kh, vh

    return store, stats
