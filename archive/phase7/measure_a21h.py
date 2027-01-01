#!/usr/bin/env python3
"""WP-7 — A21H v1.4 measured with the same instrument as binary32 / takum32 / H32.

1. cross-validate the independent decoder against the repository's own decoder (200k random codes)
2. per-zone precision, exact (integers in units of 2^-49)
3. the service vector: u (global and per zone), octaves, M, eta, code-space accounting
"""
import sys, random
sys.path.insert(0, "/workspace/project/discovery/phase7")
from fractions import Fraction
import a21h14 as A

# ---------- 1. second oracle: the repository's decoder --------------------------------
sys.path.insert(0, "/workspace/project/BZT-EC1")
ref = None
for mod in ("formats", "core.registry"):
    try:
        __import__(mod)
    except Exception:
        pass
try:
    from core.registry import get
    ref = get("a21h14")
except Exception as exc:                                   # noqa: BLE001
    print("reference decoder unavailable:", exc)

if ref is not None:
    random.seed(7)
    mism = 0
    for _ in range(200000):
        c = random.getrandbits(32)
        mine, theirs = A.decode(c), ref.decode(c)
        if isinstance(mine, Fraction) and isinstance(theirs, Fraction):
            if mine != theirs:
                mism += 1
        elif str(mine) != str(theirs):
            mism += 1
    print(f"cross-validation vs the repository decoder: 200000 random codes, {mism} mismatches")
    assert mism == 0, "independent decoder disagrees with the reference -> numbers are UNKNOWN"

# ---------- 2. per-zone precision, exact ------------------------------------------------
S = A.SCALE
# hull ring: enumerate every r, find the largest adjacent gap (values for n = 1)
prev = None; max_gap = 0; gap_at = None; nonmono = 0
for r in range(1 << 22):
    u = A.hull_u_int(r)
    if prev is not None:
        if u < prev:
            nonmono += 1
        gap = u - prev
        if gap > max_gap:
            max_gap, gap_at = gap, prev
    prev = u
print(f"hull ring: {1<<22} codes, monotone={nonmono==0}, max adjacent gap = {max_gap} units of 2^-49 "
      f"= 2^-{49-max_gap.bit_length()+1} at u = {gap_at}/{S}")

n0 = 1
val_left = n0 * S + gap_at
u_hull_worst = Fraction(max_gap, 2 * val_left)              # half-gap / value
u_uniform = Fraction(1 << (49 - 22), 2 * (n0 * S))          # at u = 0, n = 1
u_body = Fraction(1, 1 << 22)                               # half-ulp / value at an octave bottom
u_global = max(u_hull_worst, u_uniform, u_body)
# finest near-integer step: r = 1 -> g = 31
finest = A.hull_u_int(1)
u_finest = Fraction(finest, 2 * (n0 * S))                   # half-gap / value at n = 1
print(f"  worst relative half-gap  hull={float(u_hull_worst):.3e} (2^-{-__import__('math').log2(float(u_hull_worst)):.2f})"
      f"  uniform={float(u_uniform):.3e} (2^-23)  BODY={float(u_body):.3e} (2^-22)")
print(f"  global u = {float(u_global):.3e} = 2^-{-__import__('math').log2(float(u_global)):.2f}")
print(f"  finest near-integer step: 2^-49 -> relative half-gap at n=1: {float(u_finest):.3e} "
      f"(2^-{-__import__('math').log2(float(u_finest)):.1f})")

# ---------- 3. service vector -----------------------------------------------------------
min_sub = Fraction(1, 1 << 147)
max_fin = Fraction(2) ** 128 * (1 + Fraction((1 << 21) - 1, 1 << 21))
import math
octaves = math.log2(float(max_fin / min_sub))
per_sign_body = 255 * (1 << 21)
per_sign_ring = 2 * 128 * (1 << 22)
per_sign_nan = 1 << 29
finite = 2 * (per_sign_body + per_sign_ring)
N = 2 ** 32
eta = (octaves * math.log(2) / (2 * float(u_global))) / finite
print(f"\noctaves = {octaves:.2f} (2^-147 .. 2^128)")
print(f"finite codes = {finite:,} of {N:,} = {100*finite/N:.2f}%")
print(f"  BODY {2*per_sign_body:,}  ring {2*per_sign_ring:,}  inf {2*(1<<21):,}  NaN {2*per_sign_nan:,}")
print(f"M (all integers exact) = {1<<22} = 2^22   ->  u*M = {float(u_global)*(1<<22):.3f}")
print(f"eta (pure relative, global u) = {eta:.4f}  -> headroom {math.log2(1/eta):.3f} bits")
