"""Allocating bits by the Bekzodjon bound: the tail earns them, not the head.

The bound (`bztqdi/distance_bound.py`) says a row's KL costs `sum_i delta_i^2/(2 p_i)`. A store that
keeps `b_i` bits of *relative* precision on the distance `d_i = 1 - p_i` has `delta_i <= d_i 2^-b_i`,
so its cost is

    cost(b) = sum_i c_i 2^(-2 b_i),        c_i = d_i^2 / (2 p_i).

Minimising that under a budget `sum_i b_i = B` is water filling and has a closed form:

    b_i = 1/2 log2(c_i) + const,           const = B/n - mean(1/2 log2 c_i)

Two consequences worth measuring:

  * bits go with `log(d_i^2/p_i) = 2 log d_i - log p_i`. The head of the row (`p -> 1`, `d -> 0`)
    needs *few* bits because its `d` is already tiny; the tail (`p -> 0`, `d -> 1`) needs *many*,
    because a KL is paid per unit of mass. This is the opposite of the usual "protect the largest
    values" rule that an amax scale implements.
  * the currency is `c_i = d_i^2/(2p_i)`, not the variance that the earlier allocator used.

The mixed-precision KV cache itself is prior art (KIVI, KVQuant -- `docs/PRIOR_ART.md`); what is
claimed here is the allocation rule and its measurement, not the idea of spending bits unevenly.
"""
from __future__ import annotations

import numpy as np


def cost_coefficient(p) -> np.ndarray:
    """c_i = d_i^2/(2 p_i), the per-element weight of the bound."""
    p = np.asarray(p, dtype=np.float64)
    d = 1.0 - p
    with np.errstate(divide="ignore", invalid="ignore"):
        c = np.where(p > 0, d ** 2 / (2.0 * p), 0.0)
    return c


def predicted_cost(p, bits) -> np.ndarray:
    """sum_i c_i 2^(-2 b_i) per row: what the bound promises for that allocation."""
    c = cost_coefficient(p)
    bits = np.broadcast_to(np.asarray(bits, dtype=np.float64), c.shape)
    return np.sum(c * 2.0 ** (-2.0 * bits), axis=-1)


def optimal_bits(p, budget: float, b_min: int = 4, b_max: int = 24) -> np.ndarray:
    """Water filling with integer bits and a floor/ceiling, `mean(b) == budget` as close as possible."""
    c = cost_coefficient(p)
    c = np.where(c > 0, c, np.nanmin(np.where(c > 0, c, np.nan)) if np.any(c > 0) else 1.0)
    half = 0.5 * np.log2(c)
    bits = half + (budget - half.mean())
    bits = np.clip(np.round(bits), b_min, b_max)
    # fix the mean exactly: hand out the remaining bits to the largest marginal gains
    n = bits.size
    target = int(round(budget * n))
    for _ in range(64):
        diff = target - int(bits.sum())
        if diff == 0:
            break
        flat = bits.ravel()
        order = np.argsort(-c.ravel() * 2.0 ** (-2.0 * flat)) if diff > 0 else \
            np.argsort(c.ravel() * 2.0 ** (-2.0 * flat))
        step = 1 if diff > 0 else -1
        moved = 0
        for idx in order:
            if diff == 0:
                break
            new = flat[idx] + step
            if b_min <= new <= b_max:
                flat[idx] = new
                diff -= step
                moved += 1
        if moved == 0:
            break
    return bits.astype(np.int64)


def uniform_bits(p, budget: int) -> np.ndarray:
    return np.full(np.shape(p), budget, dtype=np.int64)


def head_protect_bits(p, budget: float, head: int = 16, share: float = 0.01) -> np.ndarray:
    """The usual heuristic: spend the extra bits on the largest values, floor the rest."""
    p = np.asarray(p, dtype=np.float64)
    n = p.shape[-1]
    k = max(1, int(round(share * n)))
    rest = int(round((budget - share * head) / (1 - share)))
    idx = np.argsort(-p, axis=-1)[:, :k]
    bits = np.full(p.shape, rest, dtype=np.int64)
    np.put_along_axis(bits, idx, head, axis=-1)
    return bits


def store_relative(d, bits) -> np.ndarray:
    """Quantise the distance to `bits` of relative precision: exactly what a posit of that width does."""
    d = np.asarray(d, dtype=np.float64)
    bits = np.broadcast_to(np.asarray(bits, dtype=np.int64), d.shape)
    out = np.zeros_like(d)
    live = d > 0
    if not np.any(live):
        return out
    e = np.floor(np.log2(np.where(live, d, 1.0)))
    m = np.where(live, d / 2.0 ** e, 0.0)
    scale = 2.0 ** bits
    m_hat = np.round(m * scale) / scale
    out = np.where(live, m_hat * 2.0 ** e, 0.0)
    return out


def round_trip_row(p, bits, floor: float = 1e-12) -> np.ndarray:
    """Store the row's distances at `bits`, rebuild the probabilities, floor, renormalise.

    The floor is applied to every store identically: a row with a 1e-30 tail gives an infinite KL
    to any finite store (a positive mass stored as zero), and an infinite number cannot be ranked.
    """
    p = np.asarray(p, dtype=np.float64)
    d_hat = store_relative(1.0 - p, bits)
    q = np.clip(1.0 - d_hat, 0.0, 1.0)
    q = np.maximum(q, floor)
    s = q.sum(-1, keepdims=True)
    return q / s


def store_relative_signed(x, bits) -> np.ndarray:
    """Signed relative quantiser: keeps the sign, rounds |x| to `bits` of relative precision."""
    x = np.asarray(x, dtype=np.float64)
    sign = np.sign(x)
    mag = np.abs(x)
    return sign * store_relative(mag, bits)
