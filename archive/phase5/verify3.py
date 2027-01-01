#!/usr/bin/env python3
"""WP-1 — L1-L3 as SMT proofs over exact integers (no paper step left).

value_BODY(e,f) = (2^22+f) * 2^(e-85).  Scaling by 2^85 gives the integer
    V(e,f) = (2^22+f) * 2^e
which for e in [70,126] is at most (2^23-1)*2^126 < 2^149, so a 200-bit bit-vector holds it exactly
and the shift is exact integer arithmetic.  z3 then bit-blasts the comparison, which proves the claim
over the FULL exponent range instead of a sample.

RING is compared in Int after scaling by 2^22:  e*2^22 + f.
L3 (the hull boundary) is a closed integer inequality, evaluated exactly in Python.
"""
import sys
from z3 import (BitVec, BitVecVal, Int, IntVal, Not, Solver, unsat,
                ZeroExt, ULT, ULE, And)

W = 200
OK = True


def report(name, res, detail=""):
    global OK
    good = (res == unsat)
    OK &= good
    print(f"[{'PASS' if good else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))


def bv(e, f):
    """200-bit vector holding (2^22 + f) << e, exact for e <= 126."""
    mant = ZeroExt(W - 23, BitVecVal(1 << 22, 23)) + ZeroExt(W - 22, f)
    return mant << ZeroExt(W - 7, e)


e1, e2 = BitVec("e1", 7), BitVec("e2", 7)
f1, f2 = BitVec("f1", 22), BitVec("f2", 22)
IN = lambda x: And(ULT(BitVecVal(69, 7), x), ULT(x, BitVecVal(127, 7)))     # 70 <= e <= 126
FMAX = BitVecVal((1 << 22) - 1, 22)
FZERO = BitVecVal(0, 22)

# (i) BODY is monotone in f at a fixed exponent
s = Solver(); s.add(IN(e1), ULT(f1, f2), Not(ULT(bv(e1, f1), bv(e1, f2))))
report("BODY monotone in f (all e in [70,126], all f)", s.check())

# (ii) BODY across exponents: max at e1 < min at e2 for every e1 < e2
s = Solver(); s.add(IN(e1), IN(e2), ULT(e1, e2), Not(ULT(bv(e1, FMAX), bv(e2, FZERO))))
report("BODY max(e1) < min(e2) for all e1 < e2", s.check())

# (iii) the adjacent step (what an inductive proof would use)
s = Solver(); s.add(IN(e1), IN(e2), e2 == e1 + BitVecVal(1, 7), Not(ULT(bv(e1, FMAX), bv(e2, FZERO))))
report("BODY adjacent-exponent step", s.check())

# (iv) RING is monotone in f at a fixed exponent, in Int
re, rf1, rf2 = Int("re"), Int("rf1"), Int("rf2")
RNG = lambda x: And(IntVal(0) <= x, x <= IntVal(127))
FR = lambda x: And(IntVal(0) <= x, x < IntVal(1 << 22))
s = Solver()
s.add(RNG(re), FR(rf1), FR(rf2), rf1 < rf2)
s.add(Not(re * (1 << 22) + rf1 < re * (1 << 22) + rf2))
report("RING monotone in f", s.check())

# (v) RING across exponents: e1 < e2  =>  max(e1) < min(e2)
re1, re2, rgf = Int("re1"), Int("re2"), Int("rgf")
s = Solver()
s.add(RNG(re1), RNG(re2), re1 < re2, FR(rgf))
s.add(Not(re1 * (1 << 22) + rgf < re2 * (1 << 22) + 0))
report("RING max(e1) < min(e2) for all e1 < e2", s.check())

# (vi) L3, the hull boundary — a closed integer inequality, exact in Python
ring_max_units = 127 * (1 << 22) + ((1 << 22) - 1)      # in units of 2^-22
body_min_units = (1 << 22) * (1 << 70)                  # in units of 2^-85
ring_max_scaled = ring_max_units * (1 << 63)            # to units of 2^-85
gap = body_min_units - ring_max_scaled
report("L3 RING max < BODY min (closed form)",
       unsat if gap == (1 << 63) else None,
       f"gap = {gap} = 2^{gap.bit_length()-1} (units 2^-85) = {float(gap)/2**85:.3e}")

print("\nALL CHECKS PASS" if OK else "\nSOME CHECKS FAILED")
sys.exit(0 if OK else 1)
