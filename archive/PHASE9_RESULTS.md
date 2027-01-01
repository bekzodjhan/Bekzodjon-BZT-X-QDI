# Phase 9 — directions "algebra" and "spatial measurements"

**Author of record** Bekzodjhon · 2026-12-31 · `phase9/algebra.py`, `phase9/geometry.py`
**Protocol** `phase8/PROTOCOL.md` (seed `20261231`, exact decision path, equal conditions, both
directions reported). Environment: AMD EPYC 9B14, 4 vCPU, 15 GB, Python 3.13.15, no GPU.

---

## A. Algebra — exact determinant, three methods

Integer matrices, entries uniform in `[−9,9]`, seeded; all three methods must agree **exactly** before
any timing is quoted (they do, at every size).

| n | Fraction Gauss | **Bareiss** | modular + CRT |
|---|---|---|---|
| 6 | 0.0003 s / 20 bits | **0.0000 s** / 21 | 0.0076 s / 21 |
| 10 | 0.0007 / 35 | **0.0001** / 35 | 0.0071 / 35 |
| 16 | 0.0024 / 57 | **0.0004** / 62 | 0.0085 / 90 |
| 24 | 0.0092 / 95 | **0.0013** / 97 | 0.0112 / 97 |
| 32 | 0.0238 / 135 | **0.0034** / 137 | 0.0255 / 137 |
| 40 | 0.0483 / 172 | **0.0070** / 176 | 0.0460 / 176 |

**Verdict — my hypothesis lost.** I expected the modular/CRT method to win for large `n`; in this
environment it is **6.6× slower than Bareiss at n = 40** (Python big-integer modular arithmetic plus
CRT overhead, ~9 primes needed at that size). Bareiss wins at every size and every peak-bit count is
within 4 bits of the best. Prior art: Bareiss (1968) is fraction-free-optimal for this problem class,
and multi-modular methods win only when word-size modular arithmetic is available (C/C++/GPU), which is
not the case here. **No new algorithm is claimed; the negative result is the contribution.**

## B. Spatial measurements — exact orientation predicate vs naive double

`orient2d = sign((b−a)×(c−a))`. Reference = exact (inputs taken at their exact binary values).
`N = 100 000` triples per family per scale.

| family | scale | float wrong | rate | exact wrong | t float | t exact |
|---|---|---|---|---|---|---|
| near-degenerate (`c = a + t(b−a)` in double) | 1 | 18 521 | **18.52 %** | 0 | 214 ns | 14.3 µs |
| near-degenerate | 1e6 | 19 256 | **19.26 %** | 0 | 196 ns | 13.9 µs |
| near-degenerate | 1e15 | 19 370 | **19.37 %** | 0 | 194 ns | 11.9 µs |
| exactly collinear (control) | all | 0 | 0 % | 0 | ~190 ns | ~10.5 µs |

**Verdict.** The naive double predicate returns the **wrong sign on ~19 % of near-degenerate
triples** — it reports "collinear" where the stored coordinates are not collinear. The exact predicate
is never wrong (0/300 000, and 0/300 000 on the exact control family), at **55–70× the time**.

**What is not claimed.** This does not beat the state of the art. Shewchuk's adaptive predicates (1997)
achieve exactness at a few times float cost, not 55×; my exact arm is a *reference implementation*, and
the correct conclusion is that robustness must be built adaptively, not by always paying for `Fraction`.
Prior art is explicit: Shewchuk 1997, Kettner et al. 2008.

## C. Direction scoreboard after this phase

| direction | measured outcome | standing |
|---|---|---|
| compression | budget-optimal 1.5445 B/value at ε=2⁻⁸, best among arms honouring the bound | **win, measured** |
| algebra | Bareiss 7× faster than Fraction, 6.6× faster than modular at n=40 | **negative result for my candidate** |
| spatial | float wrong on 19.4 % of near-degenerate triples; exact 0 % at 55–70× cost | **robustness confirmed, speed lost; prior art better** |
| quantum | no hardware | **not attempted, not claimed** |
| physics / cosmology | no data, no licence for new physics | **not attempted, not claimed** |
| general algorithms | no named problem yet | **open** |

## D. Claims register

| id | claim | status |
|---|---|---|
| G-01 | three exact determinant methods agree on every tested size | **TESTED** (n ≤ 40, seeded) |
| G-02 | Bareiss is fastest here; modular/CRT is 6.6× slower at n = 40 | **MEASURED** |
| G-03 | naive double orientation is wrong on 19.37 % of near-degenerate triples at scale 1e15 | **MEASURED** (N = 100 000) |
| G-04 | exact orientation is never wrong on 600 000 triples | **MEASURED** |
| G-05 | exact orientation beats the state of the art in speed | **REFUTED** — Shewchuk's adaptive predicates are far cheaper |
| G-06 | any quantum or new-physics result | **NOT CLAIMED** |

**Signed:** Bekzodjhon · 2026-12-31

## E. Determinism — verified correctly (after one flawed check of mine)

My first determinism check hashed the **whole output including wall-clock timings** and reported a
mismatch. That was a flaw in the check, not in the experiment: timings are not part of a decision.
Corrected check, hashing only the decision columns (`n`, method, peak bits, agreement) and the
geometry error counts:

```
algebra decisions, two runs : 5b992a2869e68f4881c07572dff5d49a  (identical)
geometry decisions, two runs: 0634084486beef3caa536b057e827135  (identical)
determinants (n=6..40): 1915778, 27351531397, -3870700122824269196, 15717396979029712361,
                        12553283951290770570, 50028815963990335669   — identical across methods
```

**Error #12** (mine, discipline level): a determinism verdict drawn from a report that mixes
measurement and timing. The rule this establishes for the programme: **determinism is claimed only for
the decision path; timings are reported as ranges, never as reproducible constants.**

**Signed:** Bekzodjhon · 2026-12-31
