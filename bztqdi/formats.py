"""Numeric formats under test: bfloat16, float32, float64, BZT-R32, posit16, posit32.

Vendored from `bench/formats.py` of github.com/bekzodjhan/Bekzodjon-Teoriyasi (MIT,
same author). The implementations are unchanged; bfloat16 was added because the
precision-cliff question is usually framed in bf16 too.

Every codec here is self-contained: `encode` returns codes and `decode` recovers
values from those codes alone. No side information is passed to the decoder —
that defect existed in an earlier draft and is now covered by a test.

BZT-R32 (as implemented here)
-----------------------------
A 32-bit code for x in [0, 1]:

    bit 31     : hull side (0 -> x = d, 1 -> x = 1 - d)
    bits 0..30 : binary32 exponent+mantissa of d = min(x, 1-x)

`d` is therefore stored at its own magnitude. For p = 1 - 1e-7 the stored value
is d = 1e-7 and its relative error is 2^-24 = 6.0e-8, while binary32 stores p at
magnitude 1 and the same 2^-24 becomes a 30% relative error on 1 - p. Values
below 0.5 are bit-identical to binary32, so BZT-R32 is *not* better there.

Posit (reference, es = 2)
-------------------------
Posit16/posit32 follow the Posit Standard 2022 layout: sign, variable-length
regime, `es` exponent bits, remaining fraction. Encoding uses exact integer
arithmetic on the binary64 input with round-to-nearest-even and carry
renormalisation. It is a scalar reference implementation: it exists to compare
accuracy, not speed.
"""
from __future__ import annotations

import math
from fractions import Fraction

import numpy as np

F32 = np.float32
U32 = np.uint32


# ----------------------------------------------------------------- BZT-R32

def bzt32_encode(x) -> np.ndarray:
    """float64 array in [0,1] -> uint32 codes."""
    a = np.asarray(x, dtype=np.float64)
    if a.size:
        if not np.all(np.isfinite(a)):
            raise ValueError("BZT-R32 needs finite input")
        if a.min() < 0.0 or a.max() > 1.0:
            raise ValueError("BZT-R32 domain is [0,1]")
    side = a > 0.5
    d = np.where(side, 1.0 - a, a).astype(F32)
    return (side.astype(U32) << U32(31)) | (d.view(U32) & U32(0x7FFFFFFF))


def bzt32_decode(codes) -> np.ndarray:
    c = np.asarray(codes, dtype=U32)
    d = (c & U32(0x7FFFFFFF)).view(F32).astype(np.float64)
    side = (c >> U32(31)).astype(bool)
    return np.where(side, 1.0 - d, d)


def bzt32_roundtrip(x) -> np.ndarray:
    return bzt32_decode(bzt32_encode(x))


# ----------------------------------------------------------------- binary32/64

def bf16_roundtrip(x) -> np.ndarray:
    """binary32 with the significand rounded to 8 bits (round-to-nearest-even).

    8 significand bits means u = 2^-8, which is what puts bf16's cliff at
    ln(2^8) ~ 5.5 rather than fp32's 16.6.
    """
    a = np.asarray(x, dtype=np.float32)
    u = a.view(np.uint32).copy()
    finite = np.isfinite(a)
    lsb = (u >> np.uint32(16)) & np.uint32(1)
    u[finite] = (u[finite] + np.uint32(0x7FFF) + lsb[finite]) & np.uint32(0xFFFF0000)
    return u.view(np.float32).astype(np.float64)


def f32_roundtrip(x) -> np.ndarray:
    return np.asarray(x, dtype=np.float64).astype(F32).astype(np.float64)


def f64_roundtrip(x) -> np.ndarray:
    return np.asarray(x, dtype=np.float64)


# ----------------------------------------------------------------- posit

def regime_len(k: int) -> int:
    """Regime bit count: (k+1) ones + terminator for k>=0, |k| zeros + terminator."""
    return (k + 2) if k >= 0 else (-k + 1)


def posit_encode(x: float, nbits: int = 32, es: int = 2) -> int:
    """Exact posit encoding of a binary64 value, round-to-nearest-even.

    Layout: sign | regime | es exponent bits | fraction.
    Regime: k >= 0 -> (k+1) ones then a zero; k < 0 -> |k| zeros then a one.
    """
    # A Fraction input is encoded exactly: rounding it to float64 first would hide every
    # difference between 53-bit and 62-bit formats, which is the whole point of a 64-bit run.
    v = x if isinstance(x, Fraction) else float(x)
    if not isinstance(v, Fraction) and v != v:  # noqa: PLR0124  (NaN test)
        return 1 << (nbits - 1)
    sign = 0
    u = v
    if u < 0:
        sign = 1
        u = -u
    maxpos = (1 << (nbits - 1)) - 1
    if u == 0.0:
        return sign << (nbits - 1)
    if math.isinf(u):
        return (sign << (nbits - 1)) | maxpos

    num, den = u.as_integer_ratio()
    K = num.bit_length() - den.bit_length()          # 2^K <= u < 2^(K+1)
    if K >= 0:
        m_num, m_den = num - (den << K), den << K
    else:
        m_num, m_den = num - (den >> -K), den >> -K

    k = K // (1 << es) if K >= 0 else -((-K + (1 << es) - 1) // (1 << es))
    E = K - k * (1 << es)
    F = nbits - 1 - regime_len(k) - es

    scaled = 0
    if F >= 0:
        scaled = (m_num << F) // m_den
        rem = (m_num << F) - scaled * m_den
        if 2 * rem > m_den or (2 * rem == m_den and (scaled & 1)):
            scaled += 1
        if scaled >= (1 << F):                       # carry into the exponent
            scaled -= 1 << F
            E += 1
            if E >= (1 << es):
                E -= 1 << es
                k += 1
                F = nbits - 1 - regime_len(k) - es
                scaled = 0

    bits: list[int] = []
    if k >= 0:
        bits += [1] * (k + 1) + [0]
    else:
        bits += [0] * (-k) + [1]
    bits += [(E >> i) & 1 for i in range(es - 1, -1, -1)]
    if F > 0:
        bits += [(scaled >> i) & 1 for i in range(F - 1, -1, -1)]

    available = nbits - 1
    if len(bits) > available:
        # The decoder reads a truncated regime as the extreme value (minpos is 2**-120 for
        # 32/2, whose regime alone needs 31 of the 31 payload bits). Truncating keeps
        # encode(decode(c)) == c at the extremes instead of refusing to encode them.
        bits = bits[:available]
    code = 0
    for b in bits:
        code = (code << 1) | b
    code <<= (available - len(bits))
    if sign:
        # Posit Standard 2022 uses two's complement, not sign-magnitude: the earlier revision
        # shifted the sign bit into the payload, so every negative value round-tripped positive.
        code = (-code) & ((1 << nbits) - 1)
    return code


def _posit_parts(code: int, nbits: int, es: int):
    """(sign, k, E, fraction bits) for a magnitude code; None for zero and NaR."""
    if code == 0:
        return None
    idx = nbits - 2
    if idx < 0:
        return (1, 0, 0, [])
    first = (code >> idx) & 1
    run = 0
    while idx >= 0 and ((code >> idx) & 1) == first:
        run += 1
        idx -= 1
    k = run - 1 if first == 1 else -run
    idx -= 1                       # consume the regime terminator bit
    E = 0
    for _ in range(es):
        E <<= 1
        if idx >= 0:
            E |= (code >> idx) & 1
        idx -= 1
    frac = [(code >> i) & 1 for i in range(idx, -1, -1)]
    return (1, k, E, frac)


def posit_decode(code: int, nbits: int = 32, es: int = 2) -> float:
    code &= (1 << nbits) - 1
    if code == (1 << (nbits - 1)):
        return float("nan")
    if code >> (nbits - 1):                          # two's complement: decode -|code|
        return -posit_decode((-code) & ((1 << nbits) - 1), nbits, es)
    parts = _posit_parts(code, nbits, es)
    if parts is None:
        return 0.0
    _, k, E, bits = parts
    frac, scale = 0.0, 0.5
    for b in bits:
        frac += scale * b
        scale *= 0.5
    return (2.0 ** (k * (1 << es) + E)) * (1.0 + frac)


def posit_decode_exact(code: int, nbits: int = 32, es: int = 2) -> Fraction:
    """The exact value of a code. `posit_decode` rounds through float64, which caps every
    format at 53 bits and makes a 64-bit comparison vacuous."""
    code &= (1 << nbits) - 1
    if code == (1 << (nbits - 1)):
        raise ValueError("NaR has no value")
    if code >> (nbits - 1):
        return -posit_decode_exact((-code) & ((1 << nbits) - 1), nbits, es)
    parts = _posit_parts(code, nbits, es)
    if parts is None:
        return Fraction(0)
    _, k, E, bits = parts
    num, den = 0, 1
    for b in bits:
        num = num * 2 + b
        den *= 2
    return (Fraction(2) ** (k * (1 << es) + E)) * (1 + Fraction(num, den))


def posit_roundtrip(x, nbits: int = 32, es: int = 2) -> np.ndarray:
    arr = np.asarray(x, dtype=np.float64)
    enc = [posit_encode(v, nbits, es) for v in arr]
    return np.array([posit_decode(c, nbits, es) for c in enc], dtype=np.float64)


# ----------------------------------------------------------------- BZT-D
#
# The signed-distance posit: `f` in [0, 1] is stored as `+d` when `f <= 1/2` and as `-d` when
# `f > 1/2`, where `d = min(f, 1 - f)`. The sign bit carries the hull side, so no bit is spent on
# it (posit32 already wastes a sign bit on a non-negative quantity), and the magnitude field is a
# full posit on the *distance*. That keeps the tapered significand in the middle of the interval
# and the distance's own magnitude at the edges: the two regimes that used to trade places.

def bztd_encode(x, nbits: int = 32, es: int = 2) -> np.ndarray:
    a = np.asarray(x, dtype=np.float64)
    if a.size:
        if not np.all(np.isfinite(a)):
            raise ValueError("BZT-D needs finite input")
        if a.min() < 0.0 or a.max() > 1.0:
            raise ValueError("BZT-D domain is [0,1]")
    side = a > 0.5
    d = np.where(side, 1.0 - a, a)
    tiny = posit_decode(1, nbits, es)      # posit has one zero: f = 1 needs -tiny, not -0
    signed = [(-max(v, tiny) if s else v) for v, s in zip(d, side)]
    return np.array([posit_encode(v, nbits, es) for v in signed], dtype=np.uint64)


def bztd_decode(codes, nbits: int = 32, es: int = 2) -> np.ndarray:
    out = []
    for c in np.asarray(codes, dtype=np.uint64):
        v = posit_decode(int(c), nbits, es)
        out.append(1.0 - abs(v) if v < 0.0 else abs(v))
    return np.array(out, dtype=np.float64)


def bztd_roundtrip(x, nbits: int = 32, es: int = 2) -> np.ndarray:
    return bztd_decode(bztd_encode(x, nbits, es), nbits, es)


def posit16_roundtrip(x) -> np.ndarray:
    return posit_roundtrip(x, 16, 2)


def posit32_roundtrip(x) -> np.ndarray:
    return posit_roundtrip(x, 32, 2)


# name -> (roundtrip function, bytes per value)
FORMATS = {
    "bfloat16": (bf16_roundtrip, 2),
    "float64": (f64_roundtrip, 8),
    "float32": (f32_roundtrip, 4),
    "bzt32": (bzt32_roundtrip, 4),
    "posit32": (posit32_roundtrip, 4),
    "posit16": (posit16_roundtrip, 2),
}


# significand bits, used for the precision-cliff prediction u = 2^-bits
SIGNIFICAND_BITS = {
    "bfloat16": 8,
    "float32": 24,
    "float64": 53,
    "bzt32": 24,
}
