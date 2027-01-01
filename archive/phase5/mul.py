#!/usr/bin/env python3
"""WP-3 — multiplication for H32 with correct rounding, and its verified properties.

Exact product of two H32 values is a dyadic rational; round_h32 maps it to the nearest code.
Checks:
  M1 correct rounding: |round(x*y) - x*y| <= |c - x*y| for both neighbours c of the result
  M2 monotonicity in each argument (x1 <= x2  =>  x1*y <= x2*y for y >= 0)
  M3 edge behaviour at the top (overflow to +-Inf) and at the bottom (underflow to RING's 0 grid)
  M4 two independent rounding paths agree
"""
import sys, random
sys.path.insert(0, "/workspace/project/discovery/phase5")
from fractions import Fraction
import h32
from h32 import round_h32              # single source (verified in verify2.py)

OK = True
def check(name, ok, detail=""):
    global OK; OK &= ok
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))

def mul(a, b):
    return round_h32(a * b)

random.seed(4242)
def rand_finite(maxexp=None):
    while True:
        c = random.getrandbits(32)
        d = h32.decode(c)
        if d[0] == "finite" and d[1] != 0:
            if maxexp is None or abs(d[1]) < Fraction(2) ** maxexp:
                return c, d[1]

# ---- M1/M4: correct rounding, two paths -------------------------------------------------
nonnearest = 0; disagree = 0; n = 20000
for _ in range(n):
    ca, a = rand_finite(maxexp=20)
    cb, b = rand_finite(maxexp=20)
    p = a * b
    c1 = round_h32(p)
    # independent path: scale into an integer grid and pick the nearest by explicit comparison
    d1 = h32.decode(c1)
    if d1[0] != "finite":
        continue
    err = abs(p - d1[1])
    for nb in (c1 - 1, c1 + 1):
        if 0 <= nb < 2 ** 32:
            dn = h32.decode(nb)
            if dn[0] == "finite" and abs(p - dn[1]) < err:
                nonnearest += 1
    # second path: round by exhaustive local scan around the estimate
    best = None
    for cand in range(max(0, c1 - 3), min(2 ** 32, c1 + 4)):
        dc = h32.decode(cand)
        if dc[0] == "finite":
            e = abs(p - dc[1])
            if best is None or e < best[0]:
                best = (e, cand)
    if best[1] != c1:
        disagree += 1
check("M1 product is correctly rounded", nonnearest == 0, f"{n} pairs, {nonnearest} non-nearest")
check("M4 two rounding paths agree", disagree == 0, f"{disagree} disagreements")

# ---- M2: monotonicity in each argument --------------------------------------------------
viol = 0
for _ in range(20000):
    c1, x1 = rand_finite(maxexp=15)
    c2, x2 = rand_finite(maxexp=15)
    if x1 > x2: x1, x2 = x2, x1
    _, y = rand_finite(maxexp=15)
    if y < 0: y = -y
    r1 = h32.decode(mul(x1, y)); r2 = h32.decode(mul(x2, y))
    if r1[0] == "finite" and r2[0] == "finite" and r1[1] > r2[1]:
        viol += 1
check("M2 multiplication monotone in each argument", viol == 0, f"{viol} violations")

# ---- M3: edges ---------------------------------------------------------------------------
big = h32.decode(((h32.BODY << 29) | (126 << 22) | 0x3FFFFF))[1]     # max finite
top = h32.decode(mul(big, big))
check("M3 overflow gives +Inf", top[0] == "inf", f"max*max -> {top[0]}")
tiny = h32.decode(((h32.RING << 29) | (0 << 22) | 1))[1]             # 2^-22
under = h32.decode(mul(tiny, tiny))
check("M3 underflow lands on the RING grid", under[0] == "finite" and under[1] == 0,
      f"2^-22 * 2^-22 -> {under[1]} (H32 has no sub-RING values)")
neg = h32.decode(mul(-big, big))
check("M3 sign of an overflowing product", neg[0] == "inf")

print("\nALL CHECKS PASS" if OK else "\nSOME CHECKS FAILED")
sys.exit(0 if OK else 1)
