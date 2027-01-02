"""Softmax precision cliff: what survives when a probability is stored near 1.

The question, stated once: with logit margin m = z1 - z0, the target probability is
p = sigma(m) and the residual is q = 1 - p = e^-m/(1+e^-m). A format with u = 2^-s
(spacing near 1) cannot hold q once q is smaller than that spacing, so it returns
p = 1 exactly and the gradient p - 1 collapses to zero. That is the cliff.

This module measures, for every format, four things the literature argues about:

    cliff location      first m where the stored probability is exactly 1.0
    residual fidelity   relative error of q after a store/load round trip
    gradient collapse   first m where the stored gradient (p - 1) is exactly 0.0
    cancellation        the fake residual two nearly-equal probabilities produce

and one thing that is usually not separated: whether the cliff belongs to the format
or to the *representation choice*. Section `residual_representation` stores q itself
instead of p, in the same formats, and shows the cliff move or disappear.
"""
from __future__ import annotations

import math
import time

import numpy as np

from bztqdi import gold
from bztqdi.formats import FORMATS, SIGNIFICAND_BITS

# float64 is the kernel's own precision in every experiment: it isolates the storage
# layer from the exp/log layer, which the report discusses separately.
KERNEL = "float64"

DEFAULT_FORMATS = ("bfloat16", "float32", "bzt32", "posit32", "float64")


# --------------------------------------------------------------------- storage

def store(probabilities, fmt: str) -> np.ndarray:
    """Round-trip an array through one format, returning float64 values."""
    return FORMATS[fmt][0](np.asarray(probabilities, dtype=np.float64))


def probability(m) -> float:
    """Target probability as a float64, i.e. what a float64 kernel hands to storage."""
    return float(gold.sigma(m))


def true_residual(m) -> object:
    return gold.residual(m)


def theory_cliff(fmt: str) -> dict:
    """Where the cliff should be, under two defensible round-to-nearest criteria.

    q < u        -> p rounds to 1 for sure      (m = s ln 2)
    q < u/2      -> p rounds to 1 under RNE     (m = (s+1) ln 2)

    The spacing just above 1 - 2^-1 is 2^-s, so RNE sends p to 1 once q falls below
    half of it. Both numbers are reported because published tables use both.
    """
    s = SIGNIFICAND_BITS.get(fmt)
    if s is None:
        return {"format": fmt, "significand_bits": None,
                "cliff_q_lt_u": None, "cliff_half_ulp": None,
                "note": "variable precision: measured only"}
    return {"format": fmt, "significand_bits": s,
            "cliff_q_lt_u": round(s * math.log(2), 3),
            "cliff_half_ulp": round((s + 1) * math.log(2), 3),
            "note": "p ~ 1 region; u = 2^-s"}


def measured_cliff(fmt: str, lo: float = 0.0, hi: float = 130.0,
                   step: float = 0.01) -> dict:
    """First margin at or above which storage returns exactly 1.0, never to return.

    A single point where rounding happens to give 1.0 is noise; the cliff is the
    first margin whose value *and every larger one* is exactly 1.0.
    """
    margins = np.arange(lo, hi + step / 2, step)
    hit = np.array([store([probability(m)], fmt)[0] == 1.0 for m in margins])
    cliff = None
    if hit.any():
        idx = int(np.argmax(hit))
        if hit[idx:].all():
            cliff = float(margins[idx])
        else:
            tail = np.flatnonzero(~hit)
            cliff = float(margins[tail[-1] + 1]) if tail[-1] + 1 < len(margins) else None
    theory = theory_cliff(fmt)
    prediction = None
    if theory["cliff_half_ulp"] is not None:
        prediction = min(theory["cliff_q_lt_u"], theory["cliff_half_ulp"])
    return {"format": fmt, "measured_cliff": cliff,
            "theory_q_lt_u": theory["cliff_q_lt_u"],
            "theory_half_ulp": theory["cliff_half_ulp"],
            "prediction": prediction,
            "resolved": bool(cliff is not None)}


# ---------------------------------------------------------------- measurements

def residual_table(margins=None, formats=DEFAULT_FORMATS) -> list[dict]:
    """Relative error of q = 1-p after storage, plus the gradient and the loss."""
    if margins is None:
        margins = [0, 5, 10, 15, 16, 17, 18, 20, 25, 30, 35, 36, 37, 38, 40]
    rows = []
    for m in margins:
        p_true, q_true = gold.sigma(m), gold.residual(m)
        p64 = probability(m)
        for fmt in formats:
            p_hat = float(store([p64], fmt)[0])
            q_hat = 1.0 - p_hat
            grad = p_hat - 1.0
            rows.append({
                "margin": m, "format": fmt,
                "p_true": float(p_true),
                "q_true": float(q_true),
                "p_stored": p_hat,
                "q_stored": q_hat,
                "p_is_exactly_one": p_hat == 1.0,
                "q_rel_err": gold.rel_err(q_hat, q_true),
                "gradient": grad,
                "gradient_is_exactly_zero": grad == 0.0,
                "loss_true": float(gold.ce(m)),
                "loss_stored": _loss_from_stored(p_hat),
                "loss_rel_err": gold.rel_err(_loss_from_stored(p_hat), gold.ce(m)),
            })
    return rows


def _loss_from_stored(p_hat: float) -> float:
    """-ln(p) from a stored probability, computed the numerically sane way."""
    if p_hat <= 0.0:
        return float("inf")
    if p_hat >= 1.0:
        return 0.0
    return -math.log1p(-(1.0 - p_hat))


def gradient_collapse(margins=None, formats=DEFAULT_FORMATS) -> list[dict]:
    """First margin where p - 1, the only learning signal, is exactly zero."""
    if margins is None:
        margins = np.arange(0.0, 130.0, 0.01)
    out = []
    for fmt in formats:
        first_zero = None
        for m in margins:
            p_hat = float(store([probability(m)], fmt)[0])
            if p_hat - 1.0 == 0.0:
                first_zero = float(m)
                break
        out.append({"format": fmt, "gradient_collapse_margin": first_zero})
    return out


def sum_to_zero(classes: int = 10, margin: float = 30.0,
                samples: int = 64, formats=DEFAULT_FORMATS) -> list[dict]:
    """Softmax over `classes` logits; sum_i(p_i - y_i) must be zero, exactly.

    Logits come from a van der Corput sequence, so the sample set is identical on
    every machine, and the target is the largest logit with the given margin.
    """
    out = []
    u = gold.van_der_corput(samples)
    targets = [0.0] * classes
    targets[0] = 1.0
    for fmt in formats:
        worst = 0.0
        worst_loss = 0.0
        for base in u:
            logits = np.array([-(i + 1) * base * 4.0 for i in range(classes)], dtype=np.float64)
            logits[0] = logits[1] + margin
            p = _softmax64(logits)
            p_hat = store(p, fmt)
            worst = max(worst, abs(float(np.sum(p_hat - np.array(targets)))))
            worst_loss = max(worst_loss, abs(float(-math.log(max(p_hat[0], 5e-324))) -
                                             float(-math.log(max(p[0], 5e-324)))))
        out.append({"format": fmt, "classes": classes, "margin": margin,
                    "max_abs_sum_violation": worst, "max_abs_loss_shift": worst_loss})
    return out


def _softmax64(logits: np.ndarray) -> np.ndarray:
    z = np.asarray(logits, dtype=np.float64)
    z = z - z.max()
    e = np.exp(z)
    return e / e.sum()


def distillation(margin: float = 20.0, deltas=(1e-2, 1e-4, 1e-6, 1e-8),
                 formats=DEFAULT_FORMATS) -> list[dict]:
    """Softmax cancellation: a student that differs from its teacher by margin delta.

    The signal distillation uses is p_s - p_t = q_t - q_s, which is ~e^-m * delta. Near
    the cliff that signal is far below the storage spacing, so two different models end
    up with identical stored probabilities and the student learns nothing (or learns
    rounding noise). Sign convention: positive means the student is *more* confident.
    """
    rows = []
    for delta in deltas:
        true_delta = gold.residual(margin) - gold.residual(margin + delta)
        for fmt in formats:
            p_t = float(store([probability(margin)], fmt)[0])
            p_s = float(store([probability(margin + delta)], fmt)[0])
            stored = p_s - p_t
            rows.append({
                "margin": margin, "delta": delta, "format": fmt,
                "true_delta": float(true_delta),
                "stored_delta": stored,
                "resolved": stored != 0.0,
                "rel_err": gold.rel_err(stored, true_delta),
            })
    return rows


def distillation_resolution(margins=(10.0, 17.0, 20.0, 25.0),
                            deltas=None, formats=DEFAULT_FORMATS) -> list[dict]:
    """Where, between two grid points, a format stops resolving the teacher signal.

    `smallest_resolved_delta` is a grid point, not a measurement of the resolution.
    The grid is 1e-1 .. 1e-12, so a row reporting 1e-06 only proves that 1e-06
    resolved and 1e-07 did not: the true resolution is somewhere in that bracket and
    this sweep cannot narrow it further. Reporting the grid point alone reads as an
    exact figure and overstates what was measured.

    `bracket_lo`/`bracket_hi` carry the honest interval. When neither is set, no
    tested delta resolved -- which is a statement about the sweep, not a measurement
    of zero resolution.
    """
    if deltas is None:
        deltas = [10.0 ** -k for k in range(1, 13)]
    out = []
    for m in margins:
        for fmt in formats:
            smallest = None
            largest_unresolved = None
            for delta in sorted(deltas):          # ascending: first one that survives
                p_t = float(store([probability(m)], fmt)[0])
                p_s = float(store([probability(m + delta)], fmt)[0])
                if p_s - p_t != 0.0:
                    smallest = delta
                    break
                largest_unresolved = delta
            p_t = float(store([probability(m)], fmt)[0])
            out.append({"margin": m, "format": fmt,
                        "smallest_resolved_delta": smallest,
                        "bracket_lo": largest_unresolved,
                        "bracket_hi": smallest,
                        "noise_floor": abs(p_t - probability(m))})
    return out


def residual_representation(margins=None, formats=DEFAULT_FORMATS) -> list[dict]:
    """Store q instead of p, in the same formats, and watch the cliff move.

    This is the control that separates the format from the representation: the same
    32 bits, applied to `1-p` rather than to `p`, keep the residual all the way down
    to the format's smallest *normal* number instead of its spacing near one.
    """
    if margins is None:
        margins = [20.0, 30.0, 37.0, 38.0, 40.0, 60.0, 80.0]
    rows = []
    for m in margins:
        q_true = gold.residual(m)
        for fmt in formats:
            q_hat = float(store([float(q_true)], fmt)[0])
            rows.append({"margin": m, "format": fmt,
                         "q_rel_err": gold.rel_err(q_hat, q_true),
                         "q_stored_is_zero": q_hat == 0.0})
    return rows


def log_domain_table(margins=None) -> list[dict]:
    """The kernel-side fix: never form 1-p by subtraction.

    With logp = -softplus(-m) available (log_softmax returns exactly this), the residual
    is q = -expm1(logp), which stays accurate at any margin because expm1 resolves small
    arguments, while 1 - p loses q to the spacing near 1. Measured against the Decimal
    reference, this is the difference between a cliff and no cliff.
    """
    if margins is None:
        margins = [5.0, 10.0, 20.0, 30.0, 37.0, 40.0, 60.0, 90.0, 130.0]
    rows = []
    for m in margins:
        p64 = probability(m)
        q_sub = 1.0 - p64
        q_expm1 = -math.expm1(_log_softplus(m))
        rows.append({"margin": m,
                     "q_true": float(gold.residual(m)),
                     "q_via_subtraction": q_sub,
                     "q_via_expm1": q_expm1,
                     "rel_err_subtraction": gold.rel_err(q_sub, gold.residual(m)),
                     "rel_err_expm1": gold.rel_err(q_expm1, gold.residual(m))})
    return rows


def _log_softplus(m: float) -> float:
    """log sigma(m), computed without ever forming sigma near 1."""
    if m >= 0:
        return -math.log1p(math.exp(-m))
    return m - math.log1p(math.exp(m))


def throughput(sizes=(100_000,), formats=DEFAULT_FORMATS) -> list[dict]:
    """Reference-implementation speed. Python loops for posit are honestly slow."""
    out = []
    values = np.linspace(0.0, 1.0, sizes[0])
    for fmt in formats:
        fn = FORMATS[fmt][0]
        t0 = time.perf_counter()
        fn(values)
        dt = time.perf_counter() - t0
        out.append({"format": fmt, "values": sizes[0], "seconds": dt,
                    "values_per_second": sizes[0] / dt if dt else float("inf")})
    return out
