"""Four ways to make the same codec cheaper on a KV cache, all measured the same way.

The codec is unchanged (`bztqdi.fast2l`); what changes is what is handed to it:

    base       the (T, 64) matrix of one head, one channel per head dimension
    hadamard   the same matrix multiplied by a 64x64 normalised Hadamard matrix, which spreads
               each channel's range over all channels and makes the error isotropic
    delta      the first difference along the token axis: keys across positions are smooth,
               so the differences have a smaller span than the values themselves
    rel        per-channel tolerance proportional to the channel's own standard deviation,
               so every channel gets the same *relative* accuracy instead of the same share
               of its own range

Nothing here is trained: the transform is exact, the allocation rule is closed-form, and the
comparison is made at equal achieved error and at equal NLL, not at equal tolerance.
"""
from __future__ import annotations

import numpy as np

from bztqdi import fast2l

BLOCKS = (32, 64, 128, 256, 512, 1024, 2048)


def hadamard(n: int) -> np.ndarray:
    """Normalised Hadamard matrix, symmetric and orthogonal: H @ H.T == I."""
    h = np.ones((1, 1))
    while h.shape[0] < n:
        h = np.block([[h, h], [h, -h]])
    if h.shape[0] != n:
        raise ValueError("Hadamard size must be a power of two")
    return h / np.sqrt(n)


def _encode_channels(x: np.ndarray, tol, weights=None) -> tuple[np.ndarray, int]:
    """Encode every column of x (T, C) as one channel; `weights` scales each column's tolerance."""
    T, C = x.shape
    blocks = tuple(b for b in BLOCKS if b <= T)
    out = np.empty_like(x)
    total = 0
    for i in range(C):
        t_i = tol if weights is None else float(tol * weights[i])
        blob, _ = fast2l.encode_best(np.ascontiguousarray(x[:, i]), t_i, blocks=blocks)
        rec, _ = fast2l.decode(blob)
        out[:, i] = rec
        total += len(blob)
    return out, total


def encode_variant(x: np.ndarray, tol: float, variant: str) -> tuple[np.ndarray, int]:
    """x: (T, C) -> (x_hat, bytes). Deterministic; the inverse is applied after decoding."""
    if variant == "base":
        return _encode_channels(x, tol)
    if variant == "hadamard":
        h = hadamard(x.shape[1])
        y, nbytes = _encode_channels(x @ h, tol)
        return y @ h.T, nbytes
    if variant == "delta":
        d = np.diff(x, axis=0, prepend=x[:1])
        y, nbytes = _encode_channels(d, tol)
        return np.cumsum(y, axis=0), nbytes
    if variant == "rel":
        std = x.std(axis=0)
        med = float(np.median(std)) or 1.0
        return _encode_channels(x, tol, weights=std / med)
    if variant == "qalloc":
        raise ValueError("qalloc needs the query statistics; use encode_with_weights")
    if variant == "hadamard+rel":
        h = hadamard(x.shape[1])
        y = x @ h
        std = y.std(axis=0)
        med = float(np.median(std)) or 1.0
        z, nbytes = _encode_channels(y, tol, weights=std / med)
        return z @ h.T, nbytes
    raise ValueError(f"unknown variant {variant!r}")


def sensitivity_weights(q: np.ndarray) -> np.ndarray:
    """Per-dimension key sensitivity: the key error only enters through q . (k_hat - k).

    A dimension whose query coefficient is small can be stored coarsely; the weights below
    hand every dimension the same share of the score error. They come from the model's own
    queries on the measurement text, which is what makes this a *measured* allocation.
    """
    s = q.std(axis=0)
    med = float(np.median(s)) or 1.0
    return s / med


def value_weights(probs: np.ndarray) -> np.ndarray:
    """Per-dimension value sensitivity: the output is P V, so column d of P scales delta_d."""
    s = np.linalg.norm(probs, axis=0)
    med = float(np.median(s)) or 1.0
    return s / med


def encode_with_weights(x: np.ndarray, tol: float, weights: np.ndarray) -> tuple[np.ndarray, int]:
    return _encode_channels(x, tol, weights=weights)


def score(x: np.ndarray, x_hat: np.ndarray, nbytes: int) -> dict:
    denom = float(np.linalg.norm(x)) or 1.0
    return {"bits_per_value": 8 * nbytes / x.size,
            "rel_frobenius": float(np.linalg.norm(x - x_hat) / denom),
            "max_abs": float(np.max(np.abs(x - x_hat)))}
