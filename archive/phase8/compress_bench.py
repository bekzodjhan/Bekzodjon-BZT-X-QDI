#!/usr/bin/env python3
"""Deterministic error-bounded compression: budget-optimal (per-octave) vs float32 vs bfloat16 vs fixed.

Guarantee for every arm:  |x_hat - x| <= eps * |x|   with eps = 2^-8, checked on EVERY value.
Data: a fixed seed mixture spanning 2^-20..2^20 plus near-integer clusters (the BZT zone).
Coder: identical lzma(preset=9) on the byte stream of each arm.

The budget-optimal arm is the construction implied by the service-vector identity:
levels are log-uniform, x_k = x0 * (1+2eps)^k, so an octave holds ln2/(2eps) levels instead of
1/(2eps) - the 0.5288-bit advantage measured in phase3/eightbit.py.
"""
import lzma, math, random, struct, sys
from fractions import Fraction

EPS = Fraction(1, 256)          # 2^-8
SEED = 20261231
N = 200_000
X0 = Fraction(1, 1 << 20)       # smallest magnitude


def make_data(n, seed):
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        kind = rng.random()
        if kind < 0.5:                                    # log-uniform over 2^-20..2^20
            e = rng.uniform(-20, 20)
            out.append(math.copysign(2.0 ** e, rng.random() - 0.5))
        elif kind < 0.8:                                  # near-integer cluster
            n_ = rng.randint(1, 1000)
            out.append(n_ + rng.uniform(-1e-3, 1e-3))
        else:                                             # uniform small
            out.append(rng.uniform(-1, 1))
    return out


def check(values, decoded, eps):
    """Exact guarantee check: |d - v| <= eps*|v| for every value, in float (reported) and count."""
    worst = 0.0
    bad = 0
    for v, d in zip(values, decoded):
        if v == 0:
            continue
        r = abs(d - v) / abs(v)
        worst = max(worst, r)
        if r > float(eps):
            bad += 1
    return worst, bad


def encode_varints(ints, signed=False):
    """Varint. signed=True uses zigzag, so negative integers cannot loop forever.

    The guard is not decoration: an earlier version fed negative ints straight into `k >>= 7`,
    which is -1 forever in Python, appended 0x80 without bound and killed the process (OOM).
    """
    buf = bytearray()
    for k in ints:
        k = int(k)
        if signed:
            k = (k << 1) if k >= 0 else ((-k << 1) - 1)
        if k < 0:
            raise ValueError(f"varint input must be non-negative after zigzag, got {k}")
        while True:
            b = k & 0x7F
            k >>= 7
            if k:
                buf.append(b | 0x80)
            else:
                buf.append(b)
                break
        if len(buf) > 10 * len(ints) + 1024:
            raise RuntimeError("varint buffer growing without bound: refusing to continue")
    return bytes(buf)


def arm_log_optimal(values, eps):
    """Levels x_k = X0*(1+2eps)^k, sign-magnitude index. Guarantee: |x_hat-x| <= eps|x|."""
    step = 1 + 2 * float(eps)
    logstep = math.log(step)
    idx, dec = [], []
    for v in values:
        a = abs(v)
        if a < float(X0):
            k = 0
        else:
            k = round(math.log(a / float(X0)) / logstep)
        xh = float(X0) * step ** k
        idx.append(k if v >= 0 else -k)
        dec.append(math.copysign(xh, v))
    return encode_varints(idx, signed=True), dec


def arm_float_like(values, eps, p=8):
    """Per-octave uniform: p-bit mantissa. Guarantee: relative error <= 2^-(p+1) <= eps."""
    out, dec = [], []
    for v in values:
        if v == 0:
            out.append(0); dec.append(0.0); continue
        a = abs(v)
        e = math.floor(math.log2(a))
        m = int(round((a / 2.0 ** e - 1.0) * (1 << p)))
        if m == (1 << p):
            e += 1; m = 0
        out.append(((e + 200) << (p + 1)) | (m << 1) | (1 if v < 0 else 0))
        dec.append(math.copysign(2.0 ** e * (1 + m / (1 << p)), v))
    return encode_varints(out), dec


def arm_float32(values, eps):
    raw = struct.pack(f"<{len(values)}f", *values)
    dec = list(struct.unpack(f"<{len(values)}f", raw))
    return raw, dec


def arm_bfloat16(values, eps):
    out, dec = bytearray(), []
    for v in values:
        b = struct.pack("<f", v)
        hi = b[2:4]                                   # truncate to bfloat16 (8-bit mantissa)
        out += hi
        dec.append(struct.unpack("<f", b"\x00\x00" + hi)[0])
    return bytes(out), dec


def arm_fixed(values, eps):
    """Fixed-point at the step needed for the worst case: s = 2*eps*min|x|."""
    mn = min(abs(v) for v in values if v != 0)
    s = 2 * float(eps) * mn
    idx, dec = [], []
    for v in values:
        k = round(v / s)
        idx.append(k)
        dec.append(k * s)
    return encode_varints(idx, signed=True), dec


values = make_data(N, SEED)
print(f"data: N={N} seed={SEED} eps=2^-8   min|x|={min(abs(v) for v in values if v):.3e} "
      f"max|x|={max(abs(v) for v in values):.3e}")
print(f"{'arm':22s} {'bytes':>10s} {'bytes/value':>12s} {'lzma':>10s} {'total B/v':>10s} {'max rel err':>12s} {'viol':>5s}")
rows = []
for name, fn in (("log-optimal (budget)", arm_log_optimal), ("float-like p=7", lambda v, e: arm_float_like(v, e, p=7)),
                 ("float32", arm_float32), ("bfloat16", arm_bfloat16), ("fixed-point", arm_fixed)):
    raw, dec = fn(values, EPS)
    comp = lzma.compress(raw, preset=9)
    worst, bad = check(values, dec, EPS)
    rows.append((name, len(raw), len(comp), worst, bad))
    print(f"{name:22s} {len(raw):10d} {len(raw)/N:12.4f} {len(comp):10d} {len(comp)/N:10.4f} "
          f"{worst:12.3e} {bad:5d}")

# exact bit accounting: levels per octave for each finite-arm construction
import math as _m
levels_log = _m.log(2) / (2 * float(EPS))          # ln2/(2eps)
levels_uni = 1.0 / (2 * float(EPS))                # 1/(2eps)
print(f"\nbit accounting at eps=2^-8:  levels/octave log-optimal = {levels_log:.3f} "
      f"({_m.log2(levels_log):.4f} bits)   per-octave uniform = {levels_uni:.3f} "
      f"({_m.log2(levels_uni):.4f} bits)   difference = {_m.log2(levels_uni/levels_log):.4f} bits")
best = min(rows, key=lambda r: r[2])
print(f"\nbest arm by total bytes: {best[0]}  ({best[2]/N:.4f} B/value)")
lo = [r for r in rows if r[0].startswith("log-optimal")][0]
fl = [r for r in rows if r[0].startswith("float-like")][0]
f32 = [r for r in rows if r[0] == "float32"][0]
print(f"budget-optimal vs float-like: {(fl[2]-lo[2])/N:.4f} B/value "
      f"({(fl[2]-lo[2])/N*8:.3f} bits/value; theory predicts 0.5288)")
print(f"budget-optimal vs float32   : {(f32[2]-lo[2])/N:.4f} B/value "
      f"({(f32[2]-lo[2])/N*8:.2f} bits/value)")
