#!/usr/bin/env python3
"""A21H v1.4 decoder written INDEPENDENTLY from docs/FORMAT_SPEC.md prose.

Nothing is imported from the BZT code base here: the layout, the hull map and the specials are
transcribed from the specification text and validated afterwards against `spec/golden_vectors.csv`
and against the repository's own decoder.

Layout (32 bits):  s(31) | class(30..29) | payload(28..0)
  class 00 hull ring, 01 BODY, 10 uniform ring, 11 NaN
  BODY : E = bits 28..21 (bias 127), m = bits 20..0
         E in 1..254 : value = +-2^(E-127) * (1 + m/2^21)
         E = 0       : value = +-m * 2^-147
         E = 255     : +-inf for every payload
  ring : n = bits 28..22, r = bits 21..0
         uniform (class 10): u = r / 2^22
         hull    (class 00): K=21, H=5, m2=16
             r = 0 -> u = 0
             side = r >> 21 ; j = r & (2^21-1)
             if side: j = (2^21-1) - j
             g = 31 - (j >> 16) ; m = j & (2^16-1)
             d = 2^-(g+2) * (1 + m/2^16)
             u = 1 - d if side else d
         value = +-(n + u) for n >= 1;  n = 0 is non-canonical and decodes to +-u
"""
from fractions import Fraction

HULL, BODY, UNIFORM, NAN = 0b00, 0b01, 0b10, 0b11
K, H, M2 = 21, 5, 16
SCALE = 1 << 49          # every ring u is an exact multiple of 2^-49


def hull_u_int(r):
    """u as an integer in units of 2^-49 (exact)."""
    if r == 0:
        return 0
    side = r >> K
    j = r & ((1 << K) - 1)
    if side:
        j = ((1 << K) - 1) - j
    g = (1 << H) - 1 - (j >> M2)
    m = j & ((1 << M2) - 1)
    # d = (2^M2 + m) * 2^-(g+2+M2)   =>   d * 2^49 = (2^M2+m) << (49-(g+2+M2))
    d_int = ((1 << M2) + m) << (49 - (g + 2 + M2))
    return (1 << 49) - d_int if side else d_int


def uniform_u_int(r):
    return r << (49 - 22)


def decode(code):
    """-> Fraction, or 'inf'/'-inf'/'nan'."""
    s = (code >> 31) & 1
    cls = (code >> 29) & 3
    if cls == BODY:
        E = (code >> 21) & 0xFF
        m = code & ((1 << 21) - 1)
        if E == 255:
            return "-inf" if s else "inf"
        if E == 0:
            mag = Fraction(m, 1 << 147)
        else:
            mag = Fraction(2) ** (E - 127) * (1 + Fraction(m, 1 << 21))
        return -mag if s else mag
    if cls == NAN:
        return "nan"
    n = (code >> 22) & 0x7F
    r = code & ((1 << 22) - 1)
    u_int = hull_u_int(r) if cls == HULL else uniform_u_int(r)
    mag = Fraction(n) + Fraction(u_int, SCALE)
    return -mag if s else mag


def is_finite(v):
    return not isinstance(v, str)


def value_int(code):
    """Finite value scaled by 2^49 as an integer (exact), or None for specials."""
    v = decode(code)
    if not is_finite(v):
        return None
    return int(v * SCALE)
