"""Probabilities you can subtract: the log-space recipe, shipped.

`1 - p` in binary32 returns exactly zero once p is one, and from there the gradient
(`p - 1`) is zero too — the softmax cliff. The fix is not a new format, it is a choice of what
to store: keep the *log* of the small probability, which stays perfectly representable, and
recover the value with `expm1` only at the point of use.

    log_p, log_q = binary_from_margin(m)      # both exact in float64
    q = residual_from_margin(m)               # uses expm1: no cancellation
    stored = np.float32(log_q)                # this is what a cache holds
    q_hat = float(np.expm1(np.float64(stored)))

`log_q = -m - log1p(-e^-m)`, so a float32 store keeps `q` to a relative accuracy of about
`|log_q| * 1.2e-7` — 1.6e-5 at margin 130, where storing `p` in float32 loses `q` completely.
"""
from __future__ import annotations

import numpy as np


def log1mexp(x):
    """log(1 - e^x) for x <= 0, evaluated without cancellation."""
    x = np.asarray(x, dtype=np.float64)
    out = np.empty_like(x)
    big = x < -0.6931471805599453
    out[big] = np.log1p(-np.exp(x[big]))
    out[~big] = np.log(-np.expm1(x[~big]))
    return out


def log_softmax(z, axis: int = -1):
    z = np.asarray(z, dtype=np.float64)
    shifted = z - z.max(axis=axis, keepdims=True)
    return shifted - np.log(np.exp(shifted).sum(axis=axis, keepdims=True))


def softmax(z, axis: int = -1):
    return np.exp(log_softmax(z, axis=axis))


def binary_from_margin(m):
    """Two-class case: log p and log q for margin m = z1 - z0, without cancellation."""
    m = np.asarray(m, dtype=np.float64)
    log_q = -np.logaddexp(0.0, m)
    log_p = -np.logaddexp(0.0, -m)
    return log_p, log_q


def residual_from_margin(m):
    """q = 1 - sigma(m) = 1 / (1 + e^m), evaluated in the log domain."""
    m = np.asarray(m, dtype=np.float64)
    return np.exp(-np.logaddexp(0.0, m))


def prob_from_log_q(log_q):
    """p = 1 - q from the stored log q; expm1 keeps the last bits of p when q is tiny."""
    return -np.expm1(np.asarray(log_q, dtype=np.float64))


def residual_from_log_q(log_q):
    """q from the stored log q: a plain exp, no subtraction anywhere."""
    return np.exp(np.asarray(log_q, dtype=np.float64))


def gradient_from_margin(m):
    """d sigma / d m = p (1 - p) = p q, again without cancellation."""
    log_p, log_q = binary_from_margin(m)
    return np.exp(log_p + log_q)


def roundtrip_residual(m, dtype=np.float32):
    """Store log q in `dtype`, return (q_hat, relative error of q)."""
    m = np.asarray(m, dtype=np.float64)
    _, log_q = binary_from_margin(m)
    stored = np.asarray(log_q, dtype=dtype).astype(np.float64)
    q_hat = residual_from_log_q(stored)
    exact = residual_from_margin(m)
    return q_hat, np.abs(q_hat - exact) / np.abs(exact)


def naive_residual(m, dtype=np.float32):
    """What `1 - p` does: p stored in `dtype`, then subtracted."""
    m = np.asarray(m, dtype=np.float64)
    p = np.asarray(1.0 / (1.0 + np.exp(-m)), dtype=dtype).astype(np.float64)
    return 1.0 - p
