"""Arithmetic in distance coordinates: the formulas that survive near the boundary.

A probability near 1 is stored badly by every value-first format, because the information lives in
`1 - p`. BZT-D stores that difference itself: `d = min(p, 1-p)`, with the side in a flag. This
module carries the *formulas* that go with the representation.

Theorem (distance form of the Bernoulli KL). For p, q in (0, 1) with distances
d_p = min(p, 1-p) and d_q = min(q, 1-q):

    KL(p || q) = d_p * log(d_p / d_q) + (1 - d_p) * log((1 - d_p) / (1 - d_q))

The right-hand side contains no `p` or `q` at all. Two consequences:

  1. KL(p || q) = KL(1-p || 1-q): the divergence is a function of the two distances.
  2. Evaluating it needs `log1p(-d)` rather than `log(1 - d)`, and `log1p(-d)` is accurate for the
     small d that the value-first formula destroys. For p, q close to 1 the f-space expression
     `p log(p/q) + (1-p) log((1-p)/(1-q))` subtracts two nearly equal logarithms and loses every
     significant digit of the first term; the distance form does not subtract them at all.

The same rewrite applies to the other functions that appear next to a softmax:

    -log(1 - p)  = -log1p(-d)          surprisal of the complement
    logit(p)     = log1p(-d) - log(d)
    p / (1 - p)  = (1 - d) / d
    1 - p        = d                   exact: it is a flag flip

Every function here takes a `(side, d)` pair, where `side` is 1 when the value is `1 - d` and 0
when it is `d`. `split`/`join` convert. Nothing in this module uses randomness.
"""
from __future__ import annotations

import numpy as np


def split(f) -> tuple[np.ndarray, np.ndarray]:
    """Value -> (side, d): side 1 means f = 1 - d, side 0 means f = d."""
    a = np.asarray(f, dtype=np.float64)
    side = (a > 0.5).astype(np.int8)
    return side, np.where(side == 1, 1.0 - a, a)


def join(side, d) -> np.ndarray:
    """(side, d) -> value. `1 - d` is exact in float64 for every d this module produces."""
    side = np.asarray(side, dtype=np.int8)
    d = np.asarray(d, dtype=np.float64)
    return np.where(side == 1, 1.0 - d, d)


def complement(side, d) -> tuple[np.ndarray, np.ndarray]:
    """1 - f, exactly: only the flag changes."""
    return (1 - np.asarray(side, dtype=np.int8)), np.asarray(d, dtype=np.float64)


def union(p_side, p_d, q_side, q_d) -> tuple[np.ndarray, np.ndarray]:
    """p + q - p q, returned as `(side, d)`.

    The product form is `1 - (p|q) = (1-p)(1-q)`, so the complement of the union is a product of
    two small numbers when both inputs are near 1 -- no subtraction of near-equal values at all.
    """
    ps = np.asarray(p_side, dtype=np.int8)
    qs = np.asarray(q_side, dtype=np.int8)
    pd = np.asarray(p_d, dtype=np.float64)
    qd = np.asarray(q_d, dtype=np.float64)
    both_one = (ps == 1) & (qs == 1)
    both_zero = (ps == 0) & (qs == 0)
    side = np.where(both_zero, np.int8(0), np.int8(1))
    d = np.where(both_one, pd * qd,
                 np.where(both_zero, pd + qd - pd * qd, pd * (1.0 - qd)))
    # a mixed pair gives 1 - pd(1-qd); if that leaves the upper half, flip the side
    flip = (side == 1) & (d > 0.5)
    return np.where(flip, np.int8(0), side), np.where(flip, 1.0 - d, d)


def surprisal(side, d) -> np.ndarray:
    """-log(f), with `log1p` used whenever f = 1 - d."""
    side = np.asarray(side, dtype=np.int8)
    d = np.asarray(d, dtype=np.float64)
    return np.where(side == 1, -np.log1p(-d), -np.log(d))


def logit(side, d) -> np.ndarray:
    """log(f / (1 - f)) with a single logarithm.

    `log1p(-d) - log(d)` is two roundings; `log((1-d)/d)` is one, and the ratio is safe because
    `1 - d` is exact for every d this representation produces and `(1-d)/d <= 2**121` stays inside
    binary32's range. The two-log form is kept as `logit_two_logs` for the measurement.
    """
    side = np.asarray(side, dtype=np.int8)
    d = np.asarray(d, dtype=np.float64)
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio = np.where(side == 1, (1.0 - d) / d, d / (1.0 - d))
        return np.log(ratio)


def logit_two_logs(side, d) -> np.ndarray:
    """The first version: correct, but it pays two logarithm roundings instead of one."""
    side = np.asarray(side, dtype=np.int8)
    d = np.asarray(d, dtype=np.float64)
    return np.where(side == 1, np.log1p(-d) - np.log(d), np.log(d) - np.log1p(-d))


def odds(side, d) -> np.ndarray:
    """f / (1 - f) without ever forming 1 - f for f near 1."""
    side = np.asarray(side, dtype=np.int8)
    d = np.asarray(d, dtype=np.float64)
    return np.where(side == 1, (1.0 - d) / d, d / (1.0 - d))


def kl_bernoulli(p_side, p_d, q_side, q_d) -> np.ndarray:
    """KL(p || q) in distance form. The sides are accepted and ignored on purpose: the divergence
    depends only on the distances (see the module docstring), and this signature documents that."""
    p_d = np.asarray(p_d, dtype=np.float64)
    q_d = np.asarray(q_d, dtype=np.float64)
    with np.errstate(divide="ignore", invalid="ignore"):
        small = np.where(p_d > 0.0, p_d * (np.log(p_d) - np.log(q_d)), 0.0)
        large = np.where(p_d < 1.0, (1.0 - p_d) * (np.log1p(-p_d) - np.log1p(-q_d)), 0.0)
    return small + large


def kl_f(p, q) -> np.ndarray:
    """The value-first KL, kept here so the experiment can compare the two forms."""
    p = np.asarray(p, dtype=np.float64)
    q = np.asarray(q, dtype=np.float64)
    with np.errstate(divide="ignore", invalid="ignore"):
        a = np.where(p > 0.0, p * (np.log(p) - np.log(q)), 0.0)
        b = np.where(p < 1.0, (1.0 - p) * (np.log(1.0 - p) - np.log(1.0 - q)), 0.0)
    return a + b


def midpoint(p_side, p_d, q_side, q_d) -> tuple[np.ndarray, np.ndarray]:
    """The midpoint of two probabilities, as `(side, d)`.

    When both inputs are on the same side the distance of the midpoint is the plain average
    `(d_p + d_q)/2` -- exact, with no cancellation at all. For mixed sides the value is
    `(1 - d_p + d_q)/2`, one subtraction of small quantities, and the result may cross 1/2, so the
    side is recomputed. `docs/BZTD_ARITHMETIC.md` measures both branches.
    """
    p_side = np.asarray(p_side, dtype=np.int8)
    q_side = np.asarray(q_side, dtype=np.int8)
    p_d = np.asarray(p_d, dtype=np.float64)
    q_d = np.asarray(q_d, dtype=np.float64)
    same = p_side == q_side
    d_same = 0.5 * (p_d + q_d)
    value = 0.5 * ((1.0 - p_d) + q_d)          # only reached when the sides differ
    mixed_side = (value > 0.5).astype(np.int8)
    mixed_d = np.where(mixed_side == 1, 1.0 - value, value)
    return np.where(same, p_side, mixed_side), np.where(same, d_same, mixed_d)


def js_bernoulli(p_side, p_d, q_side, q_d) -> np.ndarray:
    """Jensen-Shannon in distance form, with the exact midpoint of `midpoint`."""
    m_side, m_d = midpoint(p_side, p_d, q_side, q_d)
    return 0.5 * kl_bernoulli(p_side, p_d, m_side, m_d) + 0.5 * kl_bernoulli(q_side, q_d, m_side, m_d)


def cross_entropy(p_side, p_d, q_side, q_d) -> np.ndarray:
    """-p log q - (1-p) log(1-q). The p weights are exact; only q's distance enters the logs."""
    p_side = np.asarray(p_side, dtype=np.int8)
    q_side = np.asarray(q_side, dtype=np.int8)
    p_d = np.asarray(p_d, dtype=np.float64)
    q_d = np.asarray(q_d, dtype=np.float64)
    w_q = np.where(p_side == 1, 1.0 - p_d, p_d)          # weight on log(q)
    w_1mq = np.where(p_side == 1, p_d, 1.0 - p_d)        # weight on log(1-q)
    with np.errstate(divide="ignore", invalid="ignore"):
        log_q = np.where(q_side == 1, np.log1p(-q_d), np.log(q_d))
        log_1mq = np.where(q_side == 1, np.log(q_d), np.log1p(-q_d))
        return -(w_q * log_q + w_1mq * log_1mq)


def softmax(logits) -> np.ndarray:
    """Deterministic softmax; the subtract-max step is part of the definition, not a trick."""
    z = np.asarray(logits, dtype=np.float64)
    e = np.exp(z - np.max(z))
    return e / e.sum()


def exact_kl(p, q) -> float:
    """Reference value at 60 decimal digits, used by the tests and the experiment."""
    from decimal import Decimal, getcontext

    getcontext().prec = 60
    P, Q = Decimal(repr(float(p))), Decimal(repr(float(q)))
    out = Decimal(0)
    if P > 0:
        out += P * (P.ln() - Q.ln())
    if P < 1:
        out += (1 - P) * ((1 - P).ln() - (1 - Q).ln())
    return float(out)


def exact_surprisal(p) -> float:
    from decimal import Decimal, getcontext

    getcontext().prec = 60
    return float(-Decimal(repr(float(p))).ln())


def exact_logit(p) -> float:
    from decimal import Decimal, getcontext

    getcontext().prec = 60
    P = Decimal(repr(float(p)))
    return float((P / (1 - P)).ln())


def exact_odds(p) -> float:
    from decimal import Decimal, getcontext

    getcontext().prec = 60
    P = Decimal(repr(float(p)))
    return float(P / (1 - P))


def relative_error(got: float, truth: float) -> float:
    """|got - truth| / |truth|, with an absolute fallback when the truth is zero."""
    if truth == 0.0:
        return abs(got)
    return abs(got - truth) / abs(truth)


def exact_ce(p, q) -> float:
    """Reference cross-entropy at 60 decimal digits."""
    from decimal import Decimal, getcontext

    getcontext().prec = 60
    P, Q = Decimal(repr(float(p))), Decimal(repr(float(q)))
    out = Decimal(0)
    if P > 0:
        out -= P * Q.ln()
    if P < 1:
        out -= (1 - P) * (1 - Q).ln()
    return float(out)


def exact_js(p, q) -> float:
    from decimal import Decimal, getcontext

    getcontext().prec = 60
    P, Q = Decimal(repr(float(p))), Decimal(repr(float(q)))
    M_ = (P + Q) / 2

    def kl(a, b):
        out = Decimal(0)
        if a > 0:
            out += a * (a.ln() - b.ln())
        if a < 1:
            out += (1 - a) * ((1 - a).ln() - (1 - b).ln())
        return out

    return float((kl(P, M_) + kl(Q, M_)) / 2)


def exact_log_probability(margin: float) -> float:
    """log sigmoid(margin) at 60 digits: the quantity a softmax loss needs for the top class."""
    from decimal import Decimal, getcontext

    getcontext().prec = 60
    m = Decimal(repr(float(margin)))
    return float(-(1 + (-m).exp()).ln())
