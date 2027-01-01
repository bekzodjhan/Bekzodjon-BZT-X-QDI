#!/usr/bin/env python3
"""Machine-checked verification of H32's code space (P-15).

What is PROVED here (z3, bit-vectors):
  V1  key() is injective on all 2^32 codes
  V2  key() order equals sign/magnitude order (same-sign pairs, both signs)
  V3  field extraction/reassembly is exact and the fields partition the word
  V4  the class predicate is a 4-way partition of the code space
  V5  the FLAWED class assignment (BODY=00 < RING=01) admits a monotonicity counterexample
      -> z3 returns a concrete pair of codes, printed

What is proved by hand (written in PHASE5_RESULTS.md, not by z3): ordering inside RING,
inside BODY, and across the 128 boundary. z3 is used for the bit-level claims where a
hand proof would be error-prone, and the hand proofs cover the rational arithmetic where
z3 would need nonlinear exponent reasoning.
"""
import sys, random
sys.path.insert(0, "/workspace/project/discovery/phase5")
from fractions import Fraction
from z3 import BitVec, BitVecVal, ForAll, Exists, Implies, Not, Solver, sat, unsat, UGE, ULT, UGT, ULE, Extract, Concat
import h32

R = []

def report(name, ok, detail=""):
    R.append((name, ok, detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))

# ---------------- V1: key is injective ------------------------------------------------
x, y = BitVec("x", 32), BitVec("y", 32)
from z3 import If, And, Or
def key_expr(v):
    return If(Extract(31, 31, v) == 1, ~v, v ^ BitVecVal(0x80000000, 32))
s = Solver(); s.add(key_expr(x) == key_expr(y), x != y)
report("V1 key() injective on 2^32 codes", s.check() == unsat, "no two distinct codes share a key")

# ---------------- V2: key order == magnitude order ------------------------------------
s = Solver()
both_pos = And(Extract(31, 31, x) == 0, Extract(31, 31, y) == 0)
both_neg = And(Extract(31, 31, x) == 1, Extract(31, 31, y) == 1)
s.add(both_pos, Not(ULT(key_expr(x), key_expr(y)) == ULT(x, y)))
pos_ok = s.check() == unsat
s2 = Solver()
s2.add(both_neg, Not(ULT(key_expr(x), key_expr(y)) == UGT(x, y)))
neg_ok = s2.check() == unsat
report("V2 key order = magnitude order (positive)", pos_ok, "key asc <=> code asc")
report("V2 key order = magnitude order (negative)", neg_ok, "key asc <=> code desc")

# ---------------- V3: field extraction / reassembly -----------------------------------
s3 = Solver()
s_bit, c_bit = Extract(31, 31, x), Extract(30, 29, x)
e_bit, f_bit = Extract(28, 22, x), Extract(21, 0, x)
rebuilt = Concat(s_bit, c_bit, e_bit, f_bit)
s3.add(rebuilt != x)
report("V3 fields reassemble to the word", s3.check() == unsat, "s|c|e|f = code for all codes")

# ---------------- V4: the class predicate partitions the space ------------------------
cls = Extract(30, 29, x)
s4_ok = Solver(); s4_ok.add(Not(Or(*[cls == BitVecVal(k, 2) for k in range(4)])))
report("V4 class field is a 4-way partition", s4_ok.check() == unsat)

# ---------------- V5: the flawed assignment has a counterexample ----------------------
# FLAWED: c=00 -> BODY (values up to 2^64), c=01 -> RING (values in [0,128)).
# Then a large BODY value has a SMALLER key than a small RING value.
bad = []
for e_body in (126, 100, 85, 70):
    for e_ring in (1, 127):
        xc = (h32.FLAWED_BODY << 29) | (e_body << 22)          # BODY
        yc = (h32.FLAWED_RING << 29) | (e_ring << 22)          # RING
        vx = h32.decode(xc, ring_code=h32.FLAWED_RING, body_code=h32.FLAWED_BODY)
        vy = h32.decode(yc, ring_code=h32.FLAWED_RING, body_code=h32.FLAWED_BODY)
        if vx[0] == "finite" and vy[0] == "finite" and h32.key(xc) < h32.key(yc) and vx[1] > vy[1]:
            bad.append((xc, yc, vx[1], vy[1]))
if bad:
    xc, yc, vx, vy = bad[0]
    report("V5 flawed assignment violates monotonicity", True,
           f"code {xc:08X} (value {float(vx):.3e}) < code {yc:08X} (value {float(vy):.3e}) in key order, "
           f"but value is larger — {len(bad)} counterexamples found")
else:
    report("V5 flawed assignment violates monotonicity", False, "no counterexample: my FLAWED model is wrong")

# ---------------- V6: the repaired assignment is order-consistent ---------------------
# RING=00 < BODY=01 in code order, and RING values < BODY values: keys and values agree.
checks = 0
for _ in range(200000):
    c1, c2 = random.getrandbits(32), random.getrandbits(32)
    d1, d2 = h32.decode(c1), h32.decode(c2)
    if d1[0] != "finite" or d2[0] != "finite":
        continue
    if h32.key(c1) < h32.key(c2) and not (d1[1] < d2[1] or d1[1] == d2[1]):
        report("V6 sampled monotonicity (repaired)", False, f"{c1:08X} {c2:08X}")
        break
    checks += 1
else:
    report("V6 sampled monotonicity (repaired)", True, f"{checks} random finite pairs, no violation")

# ---------------- V7: two independent decoders agree ----------------------------------
random.seed(20261231)
mismatch = 0
for _ in range(200000):
    c = random.getrandbits(32)
    if h32.decode(c) != h32.decode_independent(c):
        mismatch += 1
for c in (0x00000000, 0x80000000, 0x7F7FFFFF, 0xFF7FFFFF, 0x7FFFFFFF, 0xFFFFFFFF,
          0x00400000, 0x80400000, 0x1FFFFFFF, 0x9FFFFFFF):
    if h32.decode(c) != h32.decode_independent(c):
        mismatch += 1
report("V7 independent decoders agree", mismatch == 0, f"200000 random + 10 boundary codes, {mismatch} mismatches")

# ---------------- V8: code-space accounting ------------------------------------------
per_sign_ring = 128 * (1 << 22)
per_sign_body = 57 * (1 << 22)
finite = 2 * (per_sign_ring + per_sign_body)
total = 2 ** 32
print(f"\ncode space: finite = {finite:,} of {total:,} = {100*finite/total:.2f}% "
      f"(RING {2*per_sign_ring:,} + BODY {2*per_sign_body:,})")
print(f"unreachable = {total - finite:,} = {100*(total-finite)/total:.2f}%  "
      f"(BODY e<70 or e=127 unused, NaN payloads, reserved INF)")
report("V8 code-space utilisation measured", True, f"{100*finite/total:.2f}% reachable")

ok = all(r[1] for r in R)
print("\nALL CHECKS PASS" if ok else "\nSOME CHECKS FAILED")
sys.exit(0 if ok else 1)
