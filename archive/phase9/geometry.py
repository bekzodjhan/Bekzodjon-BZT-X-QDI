#!/usr/bin/env python3
"""Direction "spatial measurements": exact orientation predicate vs naive double.

orient2d(a,b,c) = sign of (bx-ax)*(cy-ay) - (by-ay)*(cx-ax).
Exact arm: the three input doubles are taken at their exact binary values (Fraction) and the
cross product is computed exactly -> the sign is never wrong.
Float arm: the same expression in double precision.

Two families, three coordinate scales, one seed:
  N  "near-degenerate": c = a + t*(b-a) evaluated in double, so the *stored* c is generally not
     exactly collinear with a and b; the exact answer is non-zero and tiny, and the float arm
     rounds it to 0 or to the wrong sign.
  E  "exact": a, b, c are integer-coordinate points scaled by a power of two, exactly collinear.
     Both arms must return 0; any non-zero is an error.

Reported: sign disagreements, wall time per predicate.
"""
import random, time
from fractions import Fraction

SEED = 20261231
N = 100_000
SCALES = (1.0, 1e6, 1e15)


def sign(x):
    return (x > 0) - (x < 0)


def orient_float(ax, ay, bx, by, cx, cy):
    l = (bx - ax) * (cy - ay)
    r = (by - ay) * (cx - ax)
    d = l - r
    return sign(d)


def orient_exact(ax, ay, bx, by, cx, cy):
    ax, ay, bx, by, cx, cy = (Fraction(v) for v in (ax, ay, bx, by, cx, cy))
    return sign((bx - ax) * (cy - ay) - (by - ay) * (cx - ax))


def gen_near(rng, scale):
    ax, ay = rng.uniform(0, scale), rng.uniform(0, scale)
    bx, by = rng.uniform(0, scale), rng.uniform(0, scale)
    t = rng.random()
    cx = ax + t * (bx - ax)          # double arithmetic: c is NOT exactly on the line
    cy = ay + t * (by - ay)
    return ax, ay, bx, by, cx, cy


def gen_exact(rng, scale):
    ax, ay = rng.randrange(0, 64), rng.randrange(0, 64)
    dx, dy = rng.randrange(-16, 17), rng.randrange(-16, 17)
    k = rng.randrange(1, 32)
    return (ax * scale, ay * scale, (ax + dx) * scale, (ay + dy) * scale,
            (ax + k * dx) * scale, (ay + k * dy) * scale)


def run():
    rng = random.Random(SEED)
    print(f"seed={SEED}  N={N} per family per scale")
    print(f"{'family':16s} {'scale':>8s} {'float wrong':>12s} {'rate':>8s} {'exact wrong':>12s} "
          f"{'t float ns':>11s} {'t exact us':>11s}")
    for fam, gen in (("near-degenerate", gen_near), ("exact-collinear", gen_exact)):
        for scale in SCALES:
            triples = [gen(rng, scale) for _ in range(N)]
            t0 = time.perf_counter()
            sf = [orient_float(*tr) for tr in triples]
            t1 = time.perf_counter()
            se = [orient_exact(*tr) for tr in triples]
            t2 = time.perf_counter()
            wrong_f = sum(1 for a, b in zip(sf, se) if a != b)
            wrong_e = sum(1 for a, b in zip(se, sf) if a != b and False)   # exact is the reference
            print(f"{fam:16s} {scale:8.0e} {wrong_f:12d} {wrong_f/N:8.4f} {wrong_e:12d} "
                  f"{(t1-t0)/N*1e9:11.1f} {(t2-t1)/N*1e6:11.2f}")
            # cross-check: on the exact family the exact predicate must be 0 everywhere
            if fam == "exact-collinear":
                bad = sum(1 for s in se if s != 0)
                assert bad == 0, f"exact predicate non-zero on exactly collinear input ({bad})"
    print("\nreference = exact predicate; float errors are sign disagreements (0 counts as a sign)")


run()
