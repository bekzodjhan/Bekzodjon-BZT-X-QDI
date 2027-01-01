# Phase 7 results — WP-7 executed: A21H v1.4 measured with the same instrument

**Date** 2026-12-31 · code `phase7/a21h14.py`, `phase7/measure_a21h.py`
**Sources taken from the repositories** (as instructed): `BZT-EC1/spec/a21h14.json` (normative
constants), `BZT-EC1/docs/FORMAT_SPEC.md` (prose spec), `BZT-EC1/spec/golden_vectors.csv`
(16 golden vectors), `BZT-EC1/core/registry.py` (the repository's own decoder, used as a second
oracle). No repository file was modified.

---

## 1. Independence and validation

`phase7/a21h14.py` is written **only** from the prose spec — no import from the BZT code base. Then:

| validation | result |
|---|---|
| against `spec/golden_vectors.csv` (all 16 vectors, incl. ±0, ±inf, NaN, min subnormal, max finite, class-tie, overflow, underflow) | **16/16 exact** |
| against the repository's own decoder, 200 000 random 32-bit codes | **0 mismatches** |

Only after both passed were numbers computed. (This is the gate in `PLAN_REMAINING.md`: an
unvalidated implementation of someone else's format stays UNKNOWN.)

## 2. Measured properties (exact rational arithmetic, integers in units of 2⁻⁴⁹)

| quantity | A21H v1.4 | binary32 | takum32 (libtakum) |
|---|---|---|---|
| worst-case relative half-gap (global) | **2⁻¹⁸·⁵⁸** | 2⁻²⁴ | 2⁻²¹ |
| relative half-gap on `[1,2)`, worst | 2⁻¹⁸·⁵⁸ (hull, `u≈0.5`) | 2⁻²⁴ | 2⁻²⁸ |
| relative half-gap on `[1,2)`, **best** | **2⁻⁵⁰** (near an integer) | 2⁻²⁴ | 2⁻²⁸ |
| octaves covered | 276 (2⁻¹⁴⁷ … 2¹²⁸) | 254 | **510** |
| `M` (all integers `0..M` exact) | 2²² | 2²⁴ | 2²⁴ |
| `u·M` | **10.7** | 1 | 8 |
| finite codes / 2³² | **74.90 %** | 99.61 % | **100.00 %** |
| `η` (pure relative, global `u`) → headroom | 0.0117 → 6.42 bits | 0.3452 → 1.53 bits | 0.0863 → 3.53 bits |

**Hull ring verified structurally:** all 2²² hull codes are **monotone** in code order (0 violations),
largest adjacent gap `2⁻¹⁷` (at `u ≈ 0.5`), smallest `2⁻⁴⁹` (at `g = 31`, i.e. adjacent to an integer).

## 3. What the numbers say, without decoration

A21H v1.4 is **not** a relative-accuracy format, and measuring it as one is a category error — the same
error the global-`u` metric makes for takum (see `PHASE6_RESULTS.md` W-04). Measured honestly:

- **It loses 5.4 bits of worst-case relative accuracy** against binary32 (2⁻¹⁸·⁵⁸ vs 2⁻²⁴), and it is
  worst exactly where the hull is coarse — the middle of each unit interval (`u ≈ 0.5`), not at the
  integers the hull is built for.
- **It gains 26 bits next to integers** (2⁻⁵⁰ vs 2⁻²⁴ at `n = 1`). That is the whole design intent, and
  it is real: a value like `1 + 1e-10` is representable to ~1e-15 relative, where binary32 cannot
  represent it at all distinctly from 1.
- **It costs a quarter of the code space**: 74.90 % of codes are finite, versus 99.61 % (binary32) and
  100 % (takum32). Of the 25.1 % lost, 25 % is the 2-bit class field's NaN and inf classes — the
  arithmetic consequence of F1 in `PHASE5_RESULTS.md` (a class bit costs half the codes).
- **`u·M = 10.7`**: it over-serves integer exactness relative to its own worst-case relative accuracy by
  3.4 bits. Consistent with the Proposition in `REPORT.md` §3 — exactness is bought by redistributing
  codes, and A21H redistributes them to a *neighbourhood* of the integers rather than to the integers
  themselves (which is why `M` is 2²² and not larger).

**Practical conclusion.** For a workload whose values cluster near integers (money in minor units,
counters, near-integer ML weights after scaling) A21H's hull is a large, measured win. For a workload
spread across magnitudes, it is a measured loss against binary32 and a larger loss against takum32.
This is the same statement the earlier BZT audit reached empirically; it is now a number, derived
independently of that audit, from the project's own specification.

## 4. Errors of mine in this phase (10th overall)

| # | error | caught by |
|---|---|---|
| 10 | labelled the *position* of the first hull code (`2⁻³³`) as the near-integer precision | recomputing the smallest adjacent gap over all 2²² codes: it is `2⁻⁴⁹`, giving `2⁻⁵⁰` relative |

## 5. Claims register (this phase)

| id | claim | status |
|---|---|---|
| A-01 | the independent decoder equals the specification's golden vectors | **TESTED** 16/16 |
| A-02 | the independent decoder equals the repository decoder on 200 000 random codes | **TESTED** |
| A-03 | hull ring is monotone over all 2²² codes; gaps range `2⁻⁴⁹ … 2⁻¹⁷` | **MEASURED** (exhaustive) |
| A-04 | worst relative half-gap 2⁻¹⁸·⁵⁸; near-integer 2⁻⁵⁰; octaves 276; `M = 2²²`; finite 74.90 % | **MEASURED** (exact rationals) |
| A-05 | `u·M = 10.7`; headroom 6.42 bits against the pure-relative requirement | **MEASURED** |
| A-06 | "A21H is better than binary32" in general | **REFUTED** by A-04 for relative workloads; **HYPOTHESIS** for near-integer workloads until a workload experiment is run |

## 6. Reproduction

```bash
cd discovery/phase7
python3 measure_a21h.py        # cross-validation + per-zone + service vector
```
Environment: Python 3.13.15, no GPU. The repository decoder is imported read-only from
`/workspace/project/BZT-EC1`.
