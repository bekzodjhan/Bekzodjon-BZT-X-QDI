#!/usr/bin/env python3
"""Re-measure one codec of THIS repository under the report protocol.

Run from the repository root:

    python3 tools/verify/measure.py BZT-EC1 a21h14

Protocol: 400 values log-uniform in [1, 128) from random.Random(12345),
30 repeats per operation, median and IQR reported.
"""
import sys, json, time, random, statistics, argparse
from fractions import Fraction


def values(n=400, seed=12345):
    rng = random.Random(seed)
    return [1.0 * 128.0 ** rng.random() for _ in range(n)]


def load(repo, fmt):
    sys.path.insert(0, ".")
    if repo == "BZT-EC1":
        import modules  # noqa: F401  (registers the formats)
        from core import get
        f = get(fmt)
        return f.encode, f.decode, "encode"
    import bzt_ce32 as c
    f = {"a21h14": c.A21H14, "a21": c.A21, "a23": c.A23, "p24": c.P24_FORMAT}[fmt]
    if hasattr(f, "encode"):
        return f.encode, f.decode, "encode"
    return ((lambda x: f.encode_frac(Fraction(x))),
            (lambda k: float(f.decode_frac(k))), "encode_frac")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("repo")
    ap.add_argument("format")
    ap.add_argument("--repeats", type=int, default=30)
    a = ap.parse_args()

    enc, dec, path = load(a.repo, a.format)
    xs = values()
    codes = [enc(x) for x in xs]

    e_ns, d_ns = [], []
    for _ in range(a.repeats):
        t0 = time.perf_counter_ns()
        for x in xs:
            enc(x)
        e_ns.append(time.perf_counter_ns() - t0)
        t0 = time.perf_counter_ns()
        for c in codes:
            dec(c)
        d_ns.append(time.perf_counter_ns() - t0)

    def q(v):
        v = sorted(v)
        return statistics.median(v), v[len(v) // 4], v[3 * len(v) // 4]

    em, elo, ehi = q(e_ns)
    dm, dlo, dhi = q(d_ns)

    ae, re_ = [], []
    for x, c in zip(xs, codes):
        e = abs(float(dec(c)) - x)
        ae.append(e)
        re_.append(e / abs(x))
    n = len(xs)
    json.dump({"repo": a.repo, "format": a.format, "api_path": path,
               "n_values": n, "repeats": a.repeats,
               "encode_ns_per_value": em / n, "encode_iqr_ns": (ehi - elo) / n,
               "decode_ns_per_value": dm / n, "decode_iqr_ns": (dhi - dlo) / n,
               "max_abs": max(ae), "median_abs": statistics.median(ae),
               "max_rel": max(re_), "median_rel": statistics.median(re_)},
              sys.stdout, indent=1)
    print()


if __name__ == "__main__":
    main()
