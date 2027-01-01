#!/usr/bin/env python3
"""H32 — a 32-bit format with a BODY/RING hull, written from scratch (not BZT's spec).

Layout  (32 bits, big-endian field order)
    s (1) | c (2) | e (7) | f (22)
    c = 00 RING   value = e + f/2^22                        e in [0,127]   -> [0, 128)
    c = 01 BODY   value = (2^22 + f) * 2^(e-85)             e in [70,126]  -> [128, 2^64)
    c = 10 INF    f must be 0
    c = 11 NaN    f != 0 is a payload
Sign applies to the magnitude; two zeros exist (+0, -0).

The two finite classes are DISJOINT and ORDERED: RING < 128 <= BODY.
That is a design constraint, not a taste: see FLAWED below.

Everything here is integer arithmetic; values are returned as (kind, num, den) triples so that no
float appears anywhere in the verification path.
"""
from fractions import Fraction

RING, BODY, INF, NAN = 0b00, 0b01, 0b10, 0b11

def fields(code):
    return dict(s=(code >> 31) & 1, c=(code >> 29) & 3, e=(code >> 22) & 0x7F, f=code & 0x3FFFFF)

def decode(code, ring_code=RING, body_code=BODY):
    """Reference decoder: exact rational value, or a special kind."""
    s, c, e, f = (code >> 31) & 1, (code >> 29) & 3, (code >> 22) & 0x7F, code & 0x3FFFFF
    sign = -1 if s else 1
    if c == ring_code:
        return ("finite", sign * Fraction(e) + sign * Fraction(f, 1 << 22))
    if c == body_code:
        if not (70 <= e <= 126):
            return ("reserved", None)
        mag = Fraction(1 << 22) + f
        return ("finite", sign * mag * Fraction(2) ** (e - 85))
    if c == INF:
        return ("inf", None) if f == 0 else ("reserved", None)
    return ("nan", None)

def decode_independent(code, ring_code=RING, body_code=BODY):
    """Second decoder, deliberately different code path: bit strings, no shared helpers."""
    bits = format(code, "032b")
    s, c, e, f = bits[0], bits[1:3], bits[3:10], bits[10:]
    mag = None
    if c == "00" and ring_code == RING:
        mag = Fraction(int(e, 2)) + Fraction(int(f, 2), 2 ** 22)
    elif c == "01" and body_code == BODY:
        ee = int(e, 2)
        if 70 <= ee <= 126:
            num = (2 ** 22 + int(f, 2)) * 2 ** (ee - 85) if ee >= 85 else Fraction(2 ** 22 + int(f, 2), 2 ** (85 - ee))
            mag = Fraction(num)
    elif c == "10":
        return ("inf", None) if int(f, 2) == 0 else ("reserved", None)
    elif c == "11":
        return ("nan", None)
    if mag is None:
        return ("reserved", None)
    return ("finite", -mag if s == "1" else mag)

def key(code):
    """Order-preserving 32-bit sort key: ascending key == ascending value (except +-0 tie)."""
    return code ^ 0x80000000 if not (code >> 31) else (~code) & 0xFFFFFFFF

def zone_of(code, ring_code=RING, body_code=BODY):
    s, c, e = (code >> 31) & 1, (code >> 29) & 3, (code >> 22) & 0x7F
    if c == ring_code:
        return ("RING", s, e)
    if c == body_code:
        return ("BODY", s, e)
    return ("INF" if c == INF else "NAN", s, None)

# The FLAWED variant: the "natural" class assignment BODY=00 < RING=01 in code order.
FLAWED_BODY, FLAWED_RING = 0b00, 0b01


def round_h32(v):
    """Round a Fraction to the nearest H32 code, ties to even.  Single source for all phases."""
    if v == 0:
        return 0
    s = 1 if v < 0 else 0
    m = abs(v)
    if m < 128:
        n = int(m)
        k = (m - n) * (1 << 22)
        ki = int(k)
        if k - ki > Fraction(1, 2) or (k - ki == Fraction(1, 2) and ki % 2):
            ki += 1
        if ki == (1 << 22):
            n, ki = n + 1, 0
        if n < 128:
            return (s << 31) | (RING << 29) | (n << 22) | ki
        m = Fraction(128)
    e = m.numerator.bit_length() - m.denominator.bit_length()
    while Fraction(2) ** e > m:
        e -= 1
    while Fraction(2) ** (e + 1) <= m:
        e += 1
    sig = m / Fraction(2) ** (e - 85)
    si = int(sig)
    if sig - si > Fraction(1, 2) or (sig - si == Fraction(1, 2) and si % 2):
        si += 1
    if si == (1 << 23):
        si, e = 1 << 22, e + 1
    if e > 126:
        return (s << 31) | (INF << 29)
    if e < 70:
        e = 70
    return (s << 31) | (BODY << 29) | (e << 22) | (si - (1 << 22))
