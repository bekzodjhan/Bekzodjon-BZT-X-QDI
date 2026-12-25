"""The Bekzodjon bound: what a quantised attention row costs, and why a value bound mis-orders stores.

For a categorical row `p` (the attention row) and its stored copy `q`, put `d_i = 1 - p_i`,
`d'_i = 1 - q_i` and `delta_i = d'_i - d_i = p_i - q_i`. Expanding the exact KL,

    KL(p || q) = sum_i (1 - d_i) * [ -log(1 - delta_i/(1 - d_i)) ]
               = sum_i delta_i + sum_i delta_i^2/(2 p_i) + sum_i delta_i^3/(3 p_i^2) + ...

The first sum is zero because both rows are normalised (`sum_i delta_i = 0`). That cancellation is
the point: the *linear* term of every per-value error bound disappears, and what is left is a
mass-weighted quadratic form,

    KL(p || q) = sum_i (p_i - q_i)^2 / (2 p_i) + O(delta^3),

and, strictly, for `|p_i - q_i| <= p_i/2`,

    KL(p || q) <= sum_i (p_i - q_i)^2 / p_i.

The leading term is the classical chi-square relation `KL = 1/2 chi^2 + O(delta^3)`; it is not new
and is not claimed as new (`docs/PRIOR_ART.md`). What this module adds is the consequence that the
repo's earlier claim needed:

  * an *absolute* promise `|p_i - q_i| <= u` on every element promises `KL <= u^2 sum 1/(2 p_i)`,
    which is unbounded as `p_i -> 0`. An absolute per-value bound therefore cannot promise a KL at
    all, and ranking stores by it is meaningless;
  * a *relative distance* promise on the dominant mass (`|p_i - q_i| <= rho (1 - p_i)`, which is
    what BZT-D gives for `p_i -> 1`) costs `rho^2 (1-p_i)^2/(2 p_i) -> 0` on that mass.

So the currency of a store's guarantee is `delta^2 / p`, not `delta`. `docs/BEKZODJON_BOUND.md`
carries the derivation and the measurement on 73 728 real attention rows. Named after
Xudoyberdiyev Bekzodjon Xamroqul o'g'li, who asked for the corrected ordering.
"""
from __future__ import annotations

import numpy as np


def _parts(p, q):
    p = np.asarray(p, dtype=np.float64)
    q = np.asarray(q, dtype=np.float64)
    return p, q, p - q


def leading_term(p, q) -> np.ndarray:
    """sum_i (p_i - q_i)^2/(2 p_i) per row: the leading term of the KL after the linear cancels."""
    p, _, delta = _parts(p, q)
    with np.errstate(divide="ignore", invalid="ignore"):
        term = np.where(p > 0, delta ** 2 / (2.0 * p), 0.0)
    return np.sum(term, axis=-1)


def strict_bound(p, q) -> np.ndarray:
    """sum_i (p_i - q_i)^2/p_i per row, valid while |p_i - q_i| <= p_i/2 for every i."""
    p, _, delta = _parts(p, q)
    with np.errstate(divide="ignore", invalid="ignore"):
        term = np.where(p > 0, delta ** 2 / p, 0.0)
    return np.sum(term, axis=-1)


def absolute_promise(p, u: float) -> np.ndarray:
    """What an absolute per-value promise `u` can say about the KL: u^2 sum 1/(2 p_i)."""
    p = np.asarray(p, dtype=np.float64)
    with np.errstate(divide="ignore", invalid="ignore"):
        return u ** 2 * np.sum(np.where(p > 0, 1.0 / (2.0 * p), 0.0), axis=-1)


def relative_promise(p, rho: float) -> np.ndarray:
    """What a relative distance promise `rho` on every element can say: rho^2 sum (1-p)^2/(2p)."""
    p = np.asarray(p, dtype=np.float64)
    with np.errstate(divide="ignore", invalid="ignore"):
        return rho ** 2 * np.sum(np.where(p > 0, (1.0 - p) ** 2 / (2.0 * p), 0.0), axis=-1)


def dominant_share(p) -> np.ndarray:
    """The KL weight carried by the largest element, `(1-p_max)^2/(2 p_max)` normalised by the row."""
    p = np.asarray(p, dtype=np.float64)
    with np.errstate(divide="ignore", invalid="ignore"):
        w = np.where(p > 0, (1.0 - p) ** 2 / (2.0 * p), 0.0)
    total = np.sum(w, axis=-1)
    return np.where(total > 0, np.max(w, axis=-1) / total, 0.0)


def kl_categorical(p, q) -> np.ndarray:
    """KL(p||q) per row, each element evaluated where its coordinate is accurate.

    For `p_i >= 1/2` the distance `1 - p_i` carries the information, so the term is
    `(1-d)(log1p(-d) - log1p(-d'))`. For `p_i < 1/2` the value does, and the plain
    `p_i (log p_i - log q_i)` is exact. Using one coordinate for both halves is what makes a
    naive implementation return `-inf - -inf = nan` on a tail of 1e-20.
    """
    p = np.asarray(p, dtype=np.float64)
    q = np.asarray(q, dtype=np.float64)
    d, d_hat = 1.0 - p, 1.0 - q
    with np.errstate(divide="ignore", invalid="ignore"):
        big = (1.0 - d) * (np.log1p(-d) - np.log1p(-d_hat))
        small = p * (np.log(p) - np.log(q))
        term = np.where(p >= 0.5, big, small)
        term = np.where(p > 0, term, 0.0)
    return np.nansum(np.where(np.isfinite(term), term, 0.0), axis=-1)


def gross_error(p, q) -> np.ndarray:
    """sum_i |p_i - q_i| per row: the currency a per-value bound speaks, and the wrong one."""
    p, q, delta = _parts(p, q)
    return np.sum(np.abs(delta), axis=-1)


def dominant_error(p, q) -> np.ndarray:
    """Signed error of the largest element: the single term that decides the row's KL."""
    p = np.asarray(p, dtype=np.float64)
    q = np.asarray(q, dtype=np.float64)
    idx = np.argmax(p, axis=-1)
    p_max = np.take_along_axis(p, idx[:, None], axis=-1)[:, 0]
    q_max = np.take_along_axis(q, idx[:, None], axis=-1)[:, 0]
    return p_max - q_max


def bound_holds(p, q, kl) -> bool:
    """The strict bound's hypothesis and its conclusion, checked on one row batch."""
    p, _, delta = _parts(p, q)
    live = p > 0
    ok = bool(np.all(np.abs(delta[live]) <= p[live] / 2.0))
    return bool(ok and np.all(np.asarray(kl) <= strict_bound(p, q) * 1.000001 + 1e-300))
