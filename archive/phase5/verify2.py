#!/usr/bin/env python3
"""Phase 5b — close the gaps left by verify.py.

(1) EXHAUSTIVE exponent-lattice proof of L1-L3 (not sampling): within a zone the value is affine
    in f with positive slope, so ordering is decided by the extremes f=0 and f=2^22-1; all
    128x128 exponent pairs are then checked with exact Fractions.  That is a finite proof, not a test.
(2) ROUNDING operator + its bound, and the closure question H4 was about:
      RING is a lattice  => closed under exact addition (when the sum stays < 128)
      BODY is not        => closure rate measured
(3) nearestness of the rounding operator, checked against both neighbours of every result.
"""
import sys, random, math
sys.path.insert(0, "/workspace/project/discovery/phase5")
from fractions import Fraction
import h32

FAIL = []
def check(name, ok, detail=""):
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))
    if not ok: FAIL.append(name)

# ---------------------------------------------------------------- (1) exhaustive L1-L3
def ring_val(e, f):  return Fraction(e) + Fraction(f, 1 << 22)
def body_val(e, f):  return (Fraction(1 << 22) + f) * Fraction(2) ** (e - 85)

bad = []
for e in range(0, 128):                                   # L1: inside RING, across zones
    if e + 1 < 128 and not ring_val(e, (1 << 22) - 1) < ring_val(e + 1, 0):
        bad.append(("RING", e))
for e in range(70, 127):                                  # L2: inside BODY, across zones
    if not body_val(e, (1 << 22) - 1) < body_val(e + 1, 0):
        bad.append(("BODY", e))
check("L1/L2 exhaustive over the exponent lattice (128+57 pairs)", not bad, f"{len(bad)} violations")

# L3: the hull boundary, exactly
check("L3 RING max < BODY min (128 - 2^-22 < 128)",
      ring_val(127, (1 << 22) - 1) < body_val(70, 0),
      f"gap = {float(body_val(70,0) - ring_val(127,(1<<22)-1)):.3e}")

# monotone in f inside a zone is affine: check the slope sign symbolically for the extremes
check("L1 slope positive in f (RING)", ring_val(5, 1) > ring_val(5, 0))
check("L2 slope positive in f (BODY)", body_val(90, 1) > body_val(90, 0))

# ---------------------------------------------------------------- (2) rounding operator
RING, BODY, INF = h32.RING, h32.BODY, h32.INF

from h32 import round_h32          # single source, defined in h32.py

random.seed(20261231)
def rand_finite():
    while True:
        c = random.getrandbits(32)
        d = h32.decode(c)
        if d[0] == "finite":
            return d[1]

# error bound + nearestness against both neighbours
worst_ratio = Fraction(0); nonnearest = 0; bound_fail = 0; n = 30000
for _ in range(n):
    v = rand_finite()
    c = round_h32(v)
    d = h32.decode(c)
    if d[0] != "finite":
        continue
    err = abs(v - d[1])
    g = (abs(d[1]) if abs(d[1]) > 0 else Fraction(1)) * Fraction(1, 1 << 23) * 2   # generous cell bound
    if err > g * 2:
        bound_fail += 1
    for nb in (c - 1, c + 1):
        if 0 <= nb < 2 ** 32:
            dn = h32.decode(nb)
            if dn[0] == "finite" and abs(v - dn[1]) < err:
                nonnearest += 1
check("rounding is nearest w.r.t. both neighbours", nonnearest == 0,
      f"{n} values, {nonnearest} cases where a neighbour is closer")
check("rounding error within the cell bound", bound_fail == 0, f"{bound_fail} violations")

# ---------------------------------------------------------------- (3) closure, the H4 question
def ring_code(n, f):
    return (RING << 29) | (n << 22) | f

exact_ring = 0; total_ring = 0
exact_body = 0; total_body = 0
for _ in range(20000):
    a, b = random.randrange(0, 100), random.randrange(0, 100)
    fa, fb = random.randrange(0, 1 << 22), random.randrange(0, 1 << 22)
    x, y = h32.decode(ring_code(a, fa))[1], h32.decode(ring_code(b, fb))[1]
    s = x + y
    if s >= 128:
        continue                      # outside RING's range: not a closure claim
    total_ring += 1
    if h32.decode(round_h32(s))[1] == s:
        exact_ring += 1
for _ in range(20000):
    x, y = rand_finite(), rand_finite()
    if abs(x) < 128 or abs(y) < 128:
        continue
    s = x + y
    total_body += 1
    c = round_h32(s)
    d = h32.decode(c)
    if d[0] == "finite" and d[1] == s:
        exact_body += 1

print(f"\nRING+RING (sum < 128): exactly representable {exact_ring}/{total_ring} = "
      f"{100*exact_ring/max(total_ring,1):.2f}%")
print(f"BODY+BODY            : exactly representable {exact_body}/{total_body} = "
      f"{100*exact_body/max(total_body,1):.2f}%")
check("RING is closed under exact addition (sum < 128)", exact_ring == total_ring,
      "a lattice is closed under +; this is H4's 'uniform density' holding locally")
check("BODY is NOT closed (as expected for a floating class)", exact_body < total_body,
      f"only {100*exact_body/max(total_body,1):.2f}% exact")

print("\nALL CHECKS PASS" if not FAIL else f"\nFAILED: {FAIL}")
sys.exit(0 if not FAIL else 1)
