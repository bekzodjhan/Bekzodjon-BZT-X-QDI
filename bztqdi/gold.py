"""High-precision reference values for the softmax-cliff measurements.

Everything here is computed with `decimal` at 60 significant digits, so a "true"
residual of 4e-18 is still a number with 60 digits of it, and not zero. That matters:
the whole point of the experiment is what happens to quantities far below the spacing
of the format under test, so the reference cannot itself live in 64 bits.

Two-class softmax with logit margin m = z1 - z0:

    p = sigma(m)      = 1 / (1 + exp(-m))          (target-class probability)
    q = 1 - p         = exp(-m) / (1 + exp(-m))    (the residual, "1 - p")
    L = -ln(p)        = ln(1 + exp(-m)) = softplus(-m)

No randomness: the sample values used elsewhere are a van der Corput sequence, so a
rerun on another machine produces the same bits.
"""
from __future__ import annotations

from decimal import Decimal, getcontext

getcontext().prec = 60

_ONE = Decimal(1)


def sigma(m) -> Decimal:
    """Target-class probability of a two-class softmax, exactly rounded to 60 digits."""
    m = Decimal(m)
    if m >= 0:
        return _ONE / (_ONE + (-m).exp())
    e = m.exp()
    return e / (_ONE + e)


def residual(m) -> Decimal:
    """q = 1 - p. Computed in closed form, never as a subtraction of two Decimals."""
    m = Decimal(m)
    if m >= 0:
        return (-m).exp() / (_ONE + (-m).exp())
    return _ONE / (_ONE + m.exp())


def ce(m) -> Decimal:
    """Cross-entropy of the target class: -ln(p) = softplus(-m)."""
    m = Decimal(m)
    if m >= 0:
        return (_ONE + (-m).exp()).ln()
    return (-m) + (_ONE + m.exp()).ln()


def rel_err(measured, truth) -> float:
    """|measured - truth| / |truth|, evaluated in Decimal and returned as a float."""
    measured = Decimal(measured)
    truth = Decimal(truth)
    if truth == 0:
        return 0.0 if measured == 0 else float("inf")
    return float(abs(measured - truth) / abs(truth))


def van_der_corput(n: int, base: int = 2) -> list[float]:
    """Deterministic low-discrepancy sequence in (0, 1): no RNG anywhere."""
    out = []
    for i in range(1, n + 1):
        x, f, j = 0.0, 1.0 / base, i
        while j:
            x += f * (j % base)
            j //= base
            f /= base
        out.append(x)
    return out
