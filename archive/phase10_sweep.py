#!/usr/bin/env python3
"""Phase 10 — compression deepened: eps sweep x data classes x three regimes.

Regime A (theory):  levels per octave, log-optimal ln2/(2eps) vs per-octave uniform 1/(2eps).
Regime B (fixed-width): the same codebooks packed at ceil(log2(levels)) bits; shows what the
                        ceiling does to the 0.5288-bit average.
Regime C (practical): varint + lzma, identical for every arm.

Every arm is checked against |x_hat - x| <= eps*|x| on every value.
Deterministic: seed 20261231, N = 50 000 per (class, eps).
"""
import lzma, math, random, struct
from fractions import Fraction

SEED = 20261231
N = 50_000
EPSS = (Fraction(1, 16), Fraction(1, 64), Fraction(1, 256), Fraction(1, 1024), Fraction(1, 4096))


def classes(n, seed):
    rng = random.Random(seed)
    out = {}
    out["log-uniform 2^-20..2^20"] = [math.copysign(2.0 ** rng.uniform(-20, 20), rng.random() - 0.5)
                                      for _ in range(n)]
    out["smooth series (sin+noise)"] = [math.sin(i / 500.0) * 100.0 + rng.gauss(0, 0.5) for i in range(n)]
    out["near-integer (money)"] = [rng.randint(1, 10 ** 6) + rng.choice([0.0, 0.25, 0.5, 0.75, 0.99])
                                   for _ in range(n)]
    out["heavy-tailed (Pareto a=1.5)"] = [(rng.random() ** (-1 / 1.5)) for _ in range(n)]
    out["uniform [-1,1]"] = [rng.uniform(-1, 1) for _ in range(n)]
    return out


def varints(ints, signed=False):
    buf = bytearray()
    for k in ints:
        k = int(k)
        if signed:
            k = (k << 1) if k >= 0 else ((-k << 1) - 1)
        if k < 0:
            raise ValueError("negative varint")
        while True:
            b = k & 0x7F
            k >>= 7
            if k:
                buf.append(b | 0x80)
            else:
                buf.append(b)
                break
        if len(buf) > 10 * len(ints) + 1024:
            raise RuntimeError("runaway buffer")
    return bytes(buf)


def arm_log(values, eps):
    step = 1 + 2 * float(eps)
    ls = math.log(step)
    X0 = 2.0 ** -20
    idx, dec = [], []
    for v in values:
        a = abs(v)
        k = 0 if a < X0 else round(math.log(a / X0) / ls)
        idx.append(k if v >= 0 else -k)
        dec.append(math.copysign(X0 * step ** k, v))
    return varints(idx, signed=True), dec


def arm_uniform_octave(values, eps, p):
    idx, dec = [], []
    for v in values:
        if v == 0:
            idx.append(0); dec.append(0.0); continue
        a = abs(v); e = math.floor(math.log2(a))
        m = int(round((a / 2.0 ** e - 1.0) * (1 << p)))
        if m == (1 << p):
            e += 1; m = 0
        idx.append(((e + 200) << (p + 1)) | (m << 1) | (1 if v < 0 else 0))
        dec.append(math.copysign(2.0 ** e * (1 + m / (1 << p)), v))
    return varints(idx), dec


def arm_float32(values, eps):
    raw = struct.pack(f"<{len(values)}f", *values)
    return raw, list(struct.unpack(f"<{len(values)}f", raw))


def maxerr(values, dec):
    worst = 0.0; bad = 0
    for v, d in zip(values, dec):
        if v == 0:
            continue
        r = abs(d - v) / abs(v)
        if r > worst: worst = r
        if r > 0: pass
    return worst


def viol(values, dec, eps):
    n = 0
    for v, d in zip(values, dec):
        if v and abs(d - v) / abs(v) > float(eps) * (1 + 1e-12):
            n += 1
    return n


# ---------- regime A/B: exact bit accounting over a fine eps grid ----------------------
print("Regime A (levels/octave) and B (fixed-width bits) over eps = 2^-2 .. 2^-14")
print(f"{'eps':>7s} {'uni levels':>11s} {'log levels':>11s} {'uni bits':>9s} {'log bits':>9s} {'saving':>7s}")
saving_bits = 0; total = 0
for k in range(2, 15):
    e = Fraction(1, 1 << k)
    lu = 1 / (2 * float(e))
    ll = math.log(2) / (2 * float(e))
    bu, bl = math.ceil(math.log2(lu)), math.ceil(math.log2(ll))
    saving_bits += (bu - bl); total += 1
    print(f"2^-{k:<4d} {lu:11.1f} {ll:11.1f} {bu:9d} {bl:9d} {bu-bl:7d}")
print(f"mean saving in a fixed-width format over these 13 eps: {saving_bits/total:.3f} bits "
      f"(theory says 0.5288)")

# ---------- regime C: practical sweep ---------------------------------------------------
print("\nRegime C (varint + lzma): bytes/value at equal eps, violations in brackets")
data = classes(N, SEED)
print(f"{'data class':26s} {'eps':>7s} {'budget':>9s} {'uni p':>9s} {'float32':>9s} {'fixed':>9s}")
for cname, vals in data.items():
    for eps in EPSS:
        p = max(1, math.ceil(math.log2(1 / (2 * float(eps)))))
        rows = {}
        raw, dec = arm_log(vals, eps); rows["budget"] = (len(lzma.compress(raw, preset=9)), viol(vals, dec, eps))
        raw, dec = arm_uniform_octave(vals, eps, p); rows["uni"] = (len(lzma.compress(raw, preset=9)), viol(vals, dec, eps))
        raw, dec = arm_float32(vals, eps); rows["f32"] = (len(lzma.compress(raw, preset=9)), viol(vals, dec, eps))
        mn = min(abs(v) for v in vals if v)
        s = 2 * float(eps) * mn
        idx = [round(v / s) for v in vals]
        raw = varints(idx, signed=True); dec = [k * s for k in idx]
        rows["fixed"] = (len(lzma.compress(raw, preset=9)), viol(vals, dec, eps))
        print(f"{cname:26s} 2^-{int(-math.log2(float(eps))):<4d} "
              f"{rows['budget'][0]/N:6.3f}({rows['budget'][1]:d}) "
              f"{rows['uni'][0]/N:6.3f}({rows['uni'][1]:d}) "
              f"{rows['f32'][0]/N:6.3f}({rows['f32'][1]:d}) "
              f"{rows['fixed'][0]/N:6.3f}({rows['fixed'][1]:d})")
