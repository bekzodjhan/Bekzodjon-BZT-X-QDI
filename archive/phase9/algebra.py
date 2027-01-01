#!/usr/bin/env python3
"""Direction "algebra": exact determinant by three methods under one protocol.

  A) Fraction Gaussian elimination (rational arithmetic, pivoting)
  B) Bareiss fraction-free elimination (integer-preserving)
  C) multi-modular determinant + CRT (bounded primes, early termination by Hadamard)

Measured: wall time, peak intermediate bit-length, and exact agreement.
Deterministic: seeded matrices, fixed sizes. No float anywhere in the decision path.
"""
import random, time, math
from fractions import Fraction

SEED = 20261231
SIZES = (6, 10, 16, 24, 32, 40)


def bitlen(x):
    return int(x).bit_length()


def det_fraction(M):
    """A: rational Gaussian elimination with partial pivoting. Returns (det, peak_bits)."""
    n = len(M)
    A = [[Fraction(x) for x in row] for row in M]
    det = Fraction(1)
    peak = 1
    for i in range(n):
        p = next((r for r in range(i, n) if A[r][i] != 0), None)
        if p is None:
            return Fraction(0), peak
        if p != i:
            A[i], A[p] = A[p], A[i]
            det = -det
        piv = A[i][i]
        det *= piv
        for r in range(i + 1, n):
            f = A[r][i] / piv
            if f:
                for c in range(i, n):
                    A[r][c] -= f * A[i][c]
                    peak = max(peak, bitlen(A[r][c].numerator), bitlen(A[r][c].denominator))
    return det, peak


def det_bareiss(M):
    """B: fraction-free (Bareiss). Returns (det, peak_bits)."""
    n = len(M)
    A = [row[:] for row in M]
    sign = 1
    prev = 1
    peak = max(bitlen(x) for row in A for x in row)
    for k in range(n - 1):
        if A[k][k] == 0:
            p = next((r for r in range(k + 1, n) if A[r][k] != 0), None)
            if p is None:
                return 0, peak
            A[k], A[p] = A[p], A[k]
            sign = -sign
        for i in range(k + 1, n):
            for j in range(k + 1, n):
                A[i][j] = (A[i][j] * A[k][k] - A[i][k] * A[k][j]) // prev
                peak = max(peak, bitlen(A[i][j]))
        prev = A[k][k]
    return sign * A[n - 1][n - 1], peak


def _det_mod(M, p):
    n = len(M)
    A = [[x % p for x in row] for row in M]
    det = 1
    for i in range(n):
        piv = next((r for r in range(i, n) if A[r][i] % p), None)
        if piv is None:
            return 0
        if piv != i:
            A[i], A[piv] = A[piv], A[i]
            det = -det
        det = (det * A[i][i]) % p
        inv = pow(A[i][i], p - 2, p)
        for r in range(i + 1, n):
            f = (A[r][i] * inv) % p
            if f:
                for c in range(i, n):
                    A[r][c] = (A[r][c] - f * A[i][c]) % p
    return det % p


def det_modular(M):
    """C: CRT over primes until the product exceeds 2*Hadamard bound. Returns (det, peak_bits)."""
    n = len(M)
    H = 1
    for row in M:
        H *= math.isqrt(sum(x * x for x in row)) + 1
    target = 2 * H + 1
    primes = []
    p = (1 << 30) - 35
    def isprime(x):
        if x < 2: return False
        if x % 2 == 0: return x == 2
        d = 3
        while d * d <= x:
            if x % d == 0: return False
            d += 2
        return True
    cand = p | 1
    while len(primes) < 4 or math.prod(primes) <= target:
        if isprime(cand):
            primes.append(cand)
        cand += 2
    res, mod = 0, 1
    peak = 1
    for pr in primes:
        r = _det_mod(M, pr)
        # CRT
        t = ((r - res) % pr) * pow(mod % pr, pr - 2, pr) % pr
        res += mod * t
        mod *= pr
        peak = max(peak, bitlen(res))
        if mod > target:
            break
    if res > mod // 2:
        res -= mod
    return res, peak


def run():
    rng = random.Random(SEED)
    print(f"seed={SEED}  exact determinant, three methods, integer matrices with entries in [-9,9]")
    print(f"{'n':>3s} {'method':10s} {'time s':>9s} {'peak bits':>10s} {'agree':>6s}")
    for n in SIZES:
        M = [[rng.randint(-9, 9) for _ in range(n)] for _ in range(n)]
        res = {}
        for name, fn in (("fraction", det_fraction), ("bareiss", det_bareiss), ("modular", det_modular)):
            t = time.perf_counter()
            d, peak = fn(M)
            dt = time.perf_counter() - t
            res[name] = (d, dt, peak)
        ref = res["bareiss"][0]
        for name in ("fraction", "bareiss", "modular"):
            d, dt, peak = res[name]
            print(f"{n:3d} {name:10s} {dt:9.4f} {peak:10d} {str(d == ref):>6s}")
        assert res["fraction"][0] == res["bareiss"][0] == res["modular"][0], f"disagreement at n={n}"
    print("\nall three methods agree exactly at every size")


run()
