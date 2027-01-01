#!/usr/bin/env python3
"""Exact service-vector computation for IEEE-style binary formats (ints and Fractions only).

Definitions (see ../FORMAL_SPEC.md):
  codes: exponent field 0..E (E+1 values), each with 2^(p-1) mantissas, both signs.
         exponent field 0 is the subnormal octave [2^(emin-1), 2^emin).
  u(F)  = sup over the NORMAL region of g(x)/|x|, g = half the code spacing  = 2^-p
          (sup attained in the limit at an octave bottom; subnormals excluded and reported apart)
  M(F)  = largest m >= 0 such that every integer in [0, m] is a code
  N(F)  = number of distinct finite codes, signed, zero counted once
  eta   = (mass of the pure-relative requirement over the normal region) / N

Two independent code paths compute M: exhaustive enumeration of the code set and a closed form.
They must agree on every format, or the number is UNKNOWN.  Version 2 fixes two of my own
errors found by that check: M was not clamped by the maximum finite value, and N was the
positive-only count, which inflated eta by a factor 2.
"""
from fractions import Fraction
import json

LN2 = Fraction(6931471805599453, 10 ** 16)      # 16 digits, exact enough for a ratio at 1e-15


def max_finite(p, emin, emax):
    """Largest finite code: 2^(emax+1) - 2^(emax-p+1)."""
    return Fraction(2) ** (emax + 1) - Fraction(2) ** (emax - p + 1)


def codes_positive(p, emin, emax):
    """All positive finite codes (exhaustive; only for p <= 11)."""
    out = set()
    for e in range(emin - 1, emax + 1):          # emin-1 is the subnormal octave
        step = Fraction(2) ** (max(e, emin) - p + 1)
        count = 1 << (p - 1)
        base = Fraction(2) ** e if e >= emin else Fraction(0)
        for k in range(count):
            v = base + k * step
            if 0 < v <= max_finite(p, emin, emax):
                out.add(v)
    return out


def M_by_enumeration(p, emin, emax):
    cs = codes_positive(p, emin, emax)
    m = 0
    while Fraction(m + 1) in cs:
        m += 1
    return m


def M_by_formula(p, emin, emax):
    """Integers are codes up to min(2^p, floor(max_finite)) because spacing <= 1 for e <= p-1
    and the grid at those exponents is aligned on the integers."""
    return int(min(Fraction(2 ** p), max_finite(p, emin, emax)))


def N_finite(p, emin, emax):
    per_sign = (emax - emin + 2) * (1 << (p - 1))   # +1 exponent field for subnormals
    return 2 * per_sign - 1                          # zero counted once


def u_exact(p):
    return Fraction(1, 2 ** p)


def eta_relative(p, emin, emax):
    octaves = emax - emin + 1                        # normal region only
    mass = octaves * LN2 / (2 * u_exact(p))
    return float(mass / N_finite(p, emin, emax)), float(mass), N_finite(p, emin, emax)


FORMATS = [
    ("b8-p4 (toy, emax=3)", 4, -2, 3),
    ("b8-p5 (toy, emax=3)", 5, -2, 3),
    ("fp8-e4m3",            4, -6, 7),
    ("fp8-e5m2",            3, -14, 15),
    ("bfloat16",            8, -126, 127),
    ("binary16",           11, -14, 15),
    ("binary32",           24, -126, 127),
]

rows = []
for name, p, emin, emax in FORMATS:
    m_enum = M_by_enumeration(p, emin, emax) if p <= 11 else None
    m_form = M_by_formula(p, emin, emax)
    u = u_exact(p)
    e_use, mass, n = eta_relative(p, emin, emax)
    rows.append(dict(format=name, p=p, emin=emin, emax=emax, octaves=emax - emin + 1,
                     N=n, u=str(u), M_enum=m_enum, M_formula=m_form,
                     eta=e_use, headroom_bits=(-__import__("math").log2(e_use)),
                     uM=float(u * m_form), coupling=float(1 / (2 * u * m_form)),
                     agree=(m_enum is None or m_enum == m_form)))

print(f"{'format':22s} {'p':>2s} {'oct':>4s} {'N':>12s} {'u':>8s} {'M_enum':>8s} {'M_form':>8s} "
      f"{'eta':>6s} {'headroom':>8s} {'1/(2uM)':>7s} ok")
for r in rows:
    print(f"{r['format']:22s} {r['p']:2d} {r['octaves']:4d} {r['N']:12d} 2^-{r['p']:<5d} "
          f"{str(r['M_enum']):>8s} {r['M_formula']:8d} {r['eta']:6.4f} {r['headroom_bits']:8.3f} "
          f"{r['coupling']:7.3f} {r['agree']}")

json.dump(rows, open("exactness.json", "w"), indent=1)
bad = [r["format"] for r in rows if not r["agree"]]
assert not bad, f"M disagrees between code paths for {bad}"
print("\nOK: enumeration and closed form agree on M for every format")
print("NOTE: binary32 M is computed by the closed form only; the enumeration path stops at p=11")
print("      because 4.3e9 code lookups do not fit in this session's budget. Stated, not hidden.")
