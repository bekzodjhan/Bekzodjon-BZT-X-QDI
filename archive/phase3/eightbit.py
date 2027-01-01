#!/usr/bin/env python3
"""Exact 8-bit-world experiment: what does STRUCTURE cost a codebook?

Domain I = [1, 256) (8 octaves).  Codes 1 = c_1 < ... < c_N = 256.
Exact guaranteed relative error of nearest rounding:
      u(C) = max_i (c_{i+1} - c_i) / (2 c_i)
(the binding point is the LEFT end of each cell, so this is exact, not an approximation).

Requirement eps_req(x) = u*x  =>  mass M(u) = int_1^256 dx/(2ux) = 4 ln2 / u
Utilisation  eta = M(u)/N  <= 1  (Theorem 1).

Compared at equal N:
  fixed   : uniform spacing (fixed-point)
  float   : 2^(p-1) codes per octave (per-octave uniform), p-bit significand
  optimal : dyadic codebook minimising u; codes must be multiples of 2^-P.
      bits_structure_costs = log2(u_float / u_optimal)
      staircase_loss_bits  = log2(u_optimal / u_continuous)

v2 fixes two of my own errors: the float-like generator used the octave VALUE as an exponent
(producing 29 codes with u = 0.5 instead of 65 codes with u = 2^-4), and the bisection returned
an approximation instead of the exact optimum.  The cross-check against the exhaustive DP is
now an exact Fraction comparison.
"""
from fractions import Fraction
import json, math

LN2 = math.log(2)
LO, HI = 1, 256


def u_of(codebook):
    worst = Fraction(0)
    for a, b in zip(codebook, codebook[1:]):
        worst = max(worst, (b - a) / (2 * a))
    return worst


def eta_of(codebook, u):
    return (4 * LN2 / float(u)) / (len(codebook) - 1)


def float_like(p, lo=LO, hi=HI):
    """2^(p-1) codes per octave; j is the exponent index, so the octave is [2^j, 2^(j+1))."""
    cs = {Fraction(lo)}
    j = 0
    while 2 ** j < hi:
        step = Fraction(2) ** (j - p + 1)
        n = 1 << (p - 1)
        for k in range(1, n + 1):
            v = Fraction(2 ** j) + k * step
            if v <= hi:
                cs.add(v)
        j += 1
    return sorted(cs)


def fixed_point(n, lo=LO, hi=HI):
    step = Fraction(hi - lo, n)
    return [Fraction(lo) + i * step for i in range(n + 1)]


def greedy(u, prec, lo=LO, hi=HI):
    """Maximal reach per code: next = largest multiple of 2^-prec <= c(1+2u)."""
    q = Fraction(1, 2 ** prec)
    cs, c = [Fraction(lo)], Fraction(lo)
    while c < hi:
        limit = min(c * (1 + 2 * u), Fraction(hi))
        r = limit / q
        nxt = Fraction(r.numerator // r.denominator) * q
        if nxt <= c:
            return None                      # precision too coarse to advance
        c = nxt
        cs.append(c)
    return cs


def feasible(u, n_codes, prec, lo=LO, hi=HI):
    cs = greedy(u, prec, lo, hi)
    return cs is not None and len(cs) <= n_codes


def optimal_u(n_codes, prec, lo=LO, hi=HI):
    """Exact optimum: bisect for a feasible u, then return u_of(greedy codebook at that u)."""
    a, b = Fraction(1, 10 ** 6), Fraction(4)
    for _ in range(400):
        m = (a + b) / 2
        if feasible(m, n_codes, prec, lo, hi):
            b = m
        else:
            a = m
    cs = greedy(b, prec, lo, hi)
    assert cs is not None and len(cs) <= n_codes, "bisection produced an infeasible u"
    return u_of(cs), cs


def dp_optimal_u(n_codes, prec, lo, hi):
    """Exhaustive DP over the dyadic lattice (small cases only)."""
    q = Fraction(1, 2 ** prec)
    lat, v = [], Fraction(lo)
    while v <= hi:
        lat.append(v)
        v += q
    n = len(lat)
    INF = Fraction(10 ** 9)
    best = [[INF] * (n_codes + 1) for _ in range(n)]
    best[0][1] = Fraction(0)
    for k in range(1, n_codes):
        for j in range(n):
            if best[j][k] == INF:
                continue
            for t in range(j + 1, n):
                val = max(best[j][k], (lat[t] - lat[j]) / (2 * lat[j]))
                if val < best[t][k + 1]:
                    best[t][k + 1] = val
    return min(best[n - 1][k] for k in range(1, n_codes + 1))


N = 65
fl = float_like(4)
u_fl = u_of(fl)
fx = fixed_point(64)
u_fx = u_of(fx)
print(f"float-like p=4 : {len(fl)} codes, u = 2^-4 = {float(u_fl):.6f}, eta = {eta_of(fl, u_fl):.4f}")
print(f"fixed-point    : {len(fx)} codes, u = {float(u_fx):.6f} ({float(u_fx)*100:.0f}% relative error), "
      f"eta = {eta_of(fx, u_fx):.4f}")

u_cont = (Fraction(HI, LO) ** Fraction(1, N - 1) - 1) / 2
rows = []
for prec in (4, 5, 6, 8, 12, 16):
    u_opt, cs = optimal_u(N, prec)
    rows.append(dict(prec=prec, N_codes=len(cs), u_optimal=float(u_opt),
                     structure_costs_bits=math.log2(float(u_fl / u_opt)),
                     u_continuous=float(u_cont),
                     staircase_loss_bits=math.log2(float(u_opt / u_cont)),
                     eta_optimal=(4 * LN2 / float(u_opt)) / (len(cs) - 1)))
    r = rows[-1]
    print(f"P={prec:2d}: u_opt={r['u_optimal']:.6f} ({r['N_codes']} codes)  structure costs "
          f"{r['structure_costs_bits']:.4f} bit  staircase loss {r['staircase_loss_bits']:.6f} bit  "
          f"eta={r['eta_optimal']:.4f}")

u_g, _ = optimal_u(9, 6, 1, 4)
u_d = dp_optimal_u(9, 6, 1, 4)
print(f"\ncross-check [1,4), N=9, P=6: greedy/bisect = {float(u_g):.12f}  DP = {float(u_d):.12f}  "
      f"exact-equal = {u_g == u_d}")
json.dump(dict(float_u=float(u_fl), float_codes=len(fl), float_eta=eta_of(fl, u_fl),
               fixed_u=float(u_fx), fixed_eta=eta_of(fx, u_fx), rows=rows,
               crosscheck=dict(greedy=float(u_g), dp=float(u_d), exact_equal=(u_g == u_d))),
          open("eightbit.json", "w"), indent=1)
assert u_g == u_d, "greedy/bisection disagrees with exhaustive DP -> numbers are UNKNOWN"
print("OK: greedy/bisection equals the exhaustive DP optimum exactly")
