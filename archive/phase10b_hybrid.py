#!/usr/bin/env python3
"""Phase 10b — where the fixed-width saving lives, why the log codebook loses twice, and a hybrid.

(1) fine eps grid: fraction of the eps range where a fixed-width format saves 1 bit.
(2) diagnosis: the log codebook is optimal for a SCALE-INVARIANT source. For a uniform or
    heavy-tailed source a uniform codebook can be cheaper - measured, not asserted.
(3) hybrid: per block of 1024 values pick the cheaper of {log, uniform}, one flag bit per block.
"""
import lzma, math, random, struct
from fractions import Fraction

SEED = 20261231
N = 50_000
BLOCK = 1024

# ---------- (1) fine grid ---------------------------------------------------------------
print("(1) fixed-width saving over a fine eps grid, eps = 2^-8 * t, t in [1,2)")
saved = 0; tot = 0
for i in range(1, 201):
    t = 1 + (i - 1) / 200 * 1.0
    e = 2.0 ** -8 * t
    lu = 1 / (2 * e); ll = math.log(2) / (2 * e)
    bu, bl = math.ceil(math.log2(lu)), math.ceil(math.log2(ll))
    tot += 1; saved += (bu - bl)
    if i % 40 == 0:
        print(f"   eps=2^-8*{t:.3f}  uni {bu} bits  log {bl} bits  saving {bu-bl}")
print(f"   fraction of the band with a 1-bit saving: {saved/tot:.2%}; mean saving {saved/tot:.3f} bits")

# ---------- shared arms -----------------------------------------------------------------
def varints(ints, signed=False):
    buf = bytearray()
    for k in ints:
        k = int(k)
        if signed:
            k = (k << 1) if k >= 0 else ((-k << 1) - 1)
        if k < 0:
            raise ValueError("negative varint")
        while True:
            b = k & 0x7F; k >>= 7
            if k: buf.append(b | 0x80)
            else:
                buf.append(b); break
        if len(buf) > 10 * len(ints) + 1024:
            raise RuntimeError("runaway buffer")
    return bytes(buf)

X0 = 2.0 ** -20
def enc_log(vals, eps):
    step = 1 + 2 * float(eps); ls = math.log(step)
    idx, dec = [], []
    for v in vals:
        a = abs(v); k = 0 if a < X0 else round(math.log(a / X0) / ls)
        idx.append(k if v >= 0 else -k); dec.append(math.copysign(X0 * step ** k, v))
    return idx, dec

def enc_uni(vals, eps):
    p = max(1, math.ceil(math.log2(1 / (2 * float(eps)))))
    idx, dec = [], []
    for v in vals:
        if v == 0: idx.append(0); dec.append(0.0); continue
        a = abs(v); e = math.floor(math.log2(a))
        m = int(round((a / 2.0 ** e - 1.0) * (1 << p)))
        if m == (1 << p): e += 1; m = 0
        idx.append(((e + 200) << (p + 1)) | (m << 1) | (1 if v < 0 else 0))
        dec.append(math.copysign(2.0 ** e * (1 + m / (1 << p)), v))
    return idx, dec

def viol(vals, dec, eps):
    return sum(1 for v, d in zip(vals, dec) if v and abs(d - v) / abs(v) > float(eps) * (1 + 1e-12))

# ---------- (2)+(3) sweep with hybrid ---------------------------------------------------
def classes(n, seed):
    rng = random.Random(seed); out = {}
    out["log-uniform"] = [math.copysign(2.0 ** rng.uniform(-20, 20), rng.random() - 0.5) for _ in range(n)]
    out["smooth"] = [math.sin(i / 500.0) * 100.0 + rng.gauss(0, 0.5) for i in range(n)]
    out["near-int"] = [rng.randint(1, 10 ** 6) + rng.choice([0.0, 0.25, 0.5, 0.75, 0.99]) for _ in range(n)]
    out["pareto"] = [(rng.random() ** (-1 / 1.5)) for _ in range(n)]
    out["uniform"] = [rng.uniform(-1, 1) for _ in range(n)]
    return out

EPSS = (Fraction(1, 16), Fraction(1, 64), Fraction(1, 256), Fraction(1, 1024), Fraction(1, 4096))
print("\n(2)+(3) bytes/value at equal eps: budget (log) vs uniform vs HYBRID (per-block choice)")
print(f"{'class':12s} {'eps':>6s} {'log':>8s} {'uni':>8s} {'hybrid':>8s} {'winner':>8s} {'viol':>5s}")
wins = {"log": 0, "uni": 0, "hybrid": 0}
for cname, vals in classes(N, SEED).items():
    for eps in EPSS:
        il, dl = enc_log(vals, eps); iu, du = enc_uni(vals, eps)
        sl = len(lzma.compress(varints(il, True), preset=9))
        su = len(lzma.compress(varints(iu), preset=9))
        # hybrid: choose per block, pay one flag byte per block
        chosen, flags, dec_h = [], bytearray(), []
        for b0 in range(0, len(vals), BLOCK):
            bl = vals[b0:b0 + BLOCK]
            cl = len(lzma.compress(varints(il[b0:b0 + BLOCK], True), preset=3))
            cu = len(lzma.compress(varints(iu[b0:b0 + BLOCK]), preset=3))
            if cl <= cu:
                flags.append(0); chosen += il[b0:b0 + BLOCK]; dec_h += dl[b0:b0 + BLOCK]
            else:
                flags.append(1); chosen += iu[b0:b0 + BLOCK]; dec_h += du[b0:b0 + BLOCK]
        sh = len(lzma.compress(varints(chosen, True), preset=9)) + len(flags)
        best = min((sl, "log"), (su, "uni"), (sh, "hybrid"))
        wins[best[1]] += 1
        print(f"{cname:12s} 2^-{int(-math.log2(float(eps))):<3d} {sl/N:8.3f} {su/N:8.3f} {sh/N:8.3f} "
              f"{best[1]:>8s} {viol(vals, dec_h, eps):5d}")
print(f"\ncell wins: {wins}  (25 cells = 5 classes x 5 eps)")
