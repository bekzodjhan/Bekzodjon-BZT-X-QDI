"""WP-6: the flat code's error bound, machine-checked in Z3.

Claim (flat, real arithmetic).

    Let a block have min `lo`, max `hi`, span = hi - lo > 0, and `n = 2^bits - 1` levels.
    For any value `x` in [lo, hi], put `y = (x - lo) / span * n` and let `c` be `y` rounded to
    the nearest integer. Then

        (i)  0 <= c <= n                            (rounding never leaves the code range)
        (ii) |c / n - (x - lo) / span| <= 1/(2n)     (half a step, in normalised units)

so the decoded value `lo + c/n*span` differs from `x` by at most `span/(2n)`, and `flat`'s
stated bound `tol*span` holds whenever `n >= 1/(2*tol)` — which is how `encode_channel` picks
`bits = ceil(log2(span/tol))`.

What Z3 proves: (i) and (ii) over the reals, for **every** `n >= 1`, with `c` an integer.
What it does not prove: that the float64 evaluation of the same expression stays inside the
bound. That gap is bounded analytically in `docs/FORMAL_BOUND.md` and labelled PROOF GAP.
"""
from __future__ import annotations

import z3

CLAIM = """\
(declare-const y Real)
(declare-const n Real)
(declare-const c Int)
(assert (>= n 1))
(assert (>= y 0))
(assert (<= y n))
(assert (<= (to_real c) (+ y (/ 1.0 2.0))))
(assert (< (+ y (/ 1.0 2.0)) (+ (to_real c) 1.0)))
; negation of the claim
(assert (or (< (to_real c) 0)
            (> (to_real c) n)
            (> (abs (- (/ (to_real c) n) (/ y n))) (/ 1.0 (* 2.0 n)))))
(check-sat)
"""


def _round_claim(n_is_integer: bool = True) -> z3.CheckSatResult:
    """`0 <= y <= n`, `c = round(y)`, `n >= 1`  =>  `0 <= c <= n` and `|c/n - y/n| <= 1/(2n)`.

    `n_is_integer=False` drops the hypothesis that the level count is an integer; Z3 then finds
    a counter-example (n = 3/2, y = 3/2, c = 2), which is why the hypothesis is load-bearing.
    """
    y = z3.Real("y")
    c = z3.Int("c")
    n = z3.Int("n") if n_is_integer else z3.Real("n")
    n_real = z3.ToReal(n) if n_is_integer else n
    solver = z3.Solver()
    solver.add(n >= 1, y >= 0, y <= n_real)
    solver.add(z3.ToReal(c) <= y + 0.5)
    solver.add(y + 0.5 < z3.ToReal(c) + 1)
    solver.add(z3.Or(z3.ToReal(c) < 0, z3.ToReal(c) > n_real,
                     z3.Abs(z3.ToReal(c) / n_real - y / n_real) > 1 / (2 * n_real)))
    return solver.check()


def counterexample_without_integrality() -> str:
    """The model Z3 returns when the integrality hypothesis is dropped."""
    y = z3.Real("y")
    c = z3.Int("c")
    n = z3.Real("n")
    solver = z3.Solver()
    solver.add(n >= 1, y >= 0, y <= n)
    solver.add(z3.ToReal(c) <= y + 0.5)
    solver.add(y + 0.5 < z3.ToReal(c) + 1)
    solver.add(z3.Or(z3.ToReal(c) < 0, z3.ToReal(c) > n,
                     z3.Abs(z3.ToReal(c) / n - y / n) > 1 / (2 * n)))
    if solver.check() != z3.sat:
        return "no counter-example"
    model = solver.model()
    return f"n={model[n]}, y={model[y]}, c={model[c]}"


def _taper_claim(k: int, m: int) -> z3.CheckSatResult:
    """hull taper: d in [2^-k, 2^-(k-1)), q = round((d*2^k - 1)*2^m)  =>  |d_hat - d| <= d*2^-(m+1)."""
    f = z3.Real("f")
    q = z3.Int("q")
    solver = z3.Solver()
    solver.add(f >= 0, f < 1)
    solver.add(z3.ToReal(q) <= f * 2 ** m + 0.5)
    solver.add(f * 2 ** m + 0.5 < z3.ToReal(q) + 1)
    d_hat = (1 + z3.ToReal(q) / 2 ** m) * 2.0 ** (-k)
    d = (1 + f) * 2.0 ** (-k)
    solver.add(z3.Abs(d_hat - d) > d * 2.0 ** (-(m + 1)) * (1 + 1e-12))
    return solver.check()


def _false_claim() -> z3.CheckSatResult:
    """A deliberately wrong version (no integrality of c): must come back sat, or the harness lies."""
    y, n, c = z3.Reals("y n c")
    solver = z3.Solver()
    solver.add(n >= 1, y == 0)
    solver.add(c <= y + 0.5, y + 0.5 < c + 1)
    solver.add(c < 0)
    return solver.check()


def main() -> int:
    results: dict[str, str] = {}
    results["flat round bound (n integer)"] = str(_round_claim(True))
    results["flat round bound (n real)"] = str(_round_claim(False))
    results["counter-example without integrality"] = counterexample_without_integrality()
    bad = 0
    for k in range(1, 33):
        for m in (2, 3, 7, 15, 31):
            got = str(_taper_claim(k, m))
            if got != "unsat":
                bad += 1
                results[f"taper k={k} m={m}"] = got
    results["taper family"] = "unsat" if bad == 0 else f"{bad} failures"
    results["false claim (must be sat)"] = str(_false_claim())

    width = max(len(k) for k in results)
    for key, value in results.items():
        print(f"  {key:<{width}}  {value}")
    ok = (results["flat round bound (n integer)"] == "unsat"
          and results["flat round bound (n real)"] == "sat"
          and results["counter-example without integrality"] != "no counter-example"
          and results["taper family"] == "unsat"
          and results["false claim (must be sat)"] == "sat")
    print("PROOF OK" if ok else "PROOF FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
