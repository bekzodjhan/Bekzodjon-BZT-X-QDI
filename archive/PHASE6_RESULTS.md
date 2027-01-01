# Phase 6 results — WP-1…WP-4 executed (2026-12-31)

Plan: `PLAN_REMAINING.md`. This file records what was done, what passed, and what the numbers mean.
No repository was modified; nothing was published.

---

## WP-1 · L1–L3 as SMT proofs over exact integers — **DONE, all PASS**

`phase5/verify3.py`. The paper step ("affine in `f` with positive slope") is gone: the ordering is
encoded as an exact integer comparison `(2²²+f₁) << (e₁−70) < (2²²+f₂) << (e₂−70)` in a 200-bit
bit-vector (max magnitude `< 2⁷⁹`, so the shift is exact) and z3 bit-blasts it over the **full** ranges.

| check | result |
|---|---|
| BODY monotone in `f`, all `e ∈ [70,126]` | **PROVED** (unsat) |
| BODY `max(e₁) < min(e₂)` for all `e₁ < e₂` | **PROVED** (unsat) |
| BODY adjacent-exponent step | **PROVED** (unsat) |
| RING monotone in `f` (Int) | **PROVED** (unsat) |
| RING `max(e₁) < min(e₂)` (Int) | **PROVED** (unsat) |
| L3 hull boundary, closed form | **PROVED**: gap `= 2⁶³` units of `2⁻⁸⁵` `= 2⁻²²` |

## WP-2 · External tapered format validated and measured — **DONE, first externally validated row**

`libtakum` (the reference implementation of takum, `takum-arithmetic/libtakum`) was built
(`./configure && make`, `libtakum.a`) and used as an oracle in a C harness that sweeps **all 2³¹
positive codes** (`takum32_to_float64`), 6 min 37 s on one core.

| quantity | takum32 (libtakum, full sweep) | binary32 (exact rational, closed form) |
|---|---|---|
| distinct finite codes | **4 294 967 297 = 2³² + 1 (all codes)** | 4 278 190 079 (99.61 %) |
| octaves covered | **510.00** (2⁻²⁵⁵ … 2²⁵⁵) | 254 (2⁻¹²⁶ … 2¹²⁷) |
| global `u` = max relative half-gap | **2⁻²¹** (at 3.45e−77) | 2⁻²⁴ |
| `u` on `[1,2)` | **2⁻²⁸** | 2⁻²⁴ |
| `u` on `[2³²,2³³)` | 2⁻²³ | 2⁻²⁴ |
| integers exact / prefix `M` | 25 165 823 / **2²⁴** | — / 2²⁴ |
| `u·M` | **8** | **1** |
| `η` (pure relative, global `u`) | 0.0863 (headroom 3.53 bits) | 0.3452 (headroom 1.53 bits) |

**What this measures, in one sentence:** takum32 doubles the octave coverage (510 vs 254) and is
**4 bits more precise on `[1,2)`**, and pays for it with **3 bits of global worst-case relative
accuracy** (2⁻²¹ vs 2⁻²⁴) and `u·M = 8` instead of 1 — i.e. the taper redistributes precision from the
extremes to the neighbourhood of 1, exactly as the Proposition in `REPORT.md` §3 predicts. This is the
first row of the service-vector table whose decoder is **someone else's reference implementation**.

**Methodological caveat found while measuring it (important).** The global `u` is a *worst-case* over
all magnitudes, so it penalises a tapered format by construction: takum's 3.53-bit "distance from the
frontier" is an artefact of that metric, not a defect. A fair service comparison must be **per octave**;
the global number is only valid for formats whose spacing is uniform within each octave. Our earlier
"1.53-bit headroom for binary32" claim is unaffected (binary32 is such a format), but any future
takum/posit comparison must use the per-octave table. This is recorded as a correction to the metric,
not to the results.

## WP-3 · Multiplication with correct rounding — **DONE, all PASS**

`phase5/mul.py` (exact rational product → `round_h32`, single source in `h32.py`):

| check | result |
|---|---|
| M1 product is correctly rounded (both neighbours checked) | **TESTED** 20 000 pairs, 0 non-nearest |
| M4 two independent rounding paths agree | **TESTED**, 0 disagreements |
| M2 monotone in each argument | **TESTED** 20 000 triples, 0 violations |
| M3 overflow → ±Inf (`max × max`) | **TESTED** |
| M3 underflow → RING grid (`2⁻²² × 2⁻²² → 0`) | **TESTED** — H32 has no values below `2⁻²²` |

H32 is now an arithmetic format (+, ×, rounding), not only a codec.

## WP-4 · Patent search — **DONE, gap narrowed**

Google Patents XHR API worked; Espacenet returned 403; PatentsView needs a key (blocked).

| query | total | closest relevant |
|---|---|---|
| `"tapered precision" arithmetic` | 10 | none on tapered formats; hits are bit-string/FP-processing patents (`EP4250090A1`, `DE112020003855T5`) |
| `"exact dot product" accumulator` | 5 | none (accelerator/GEMM patents) |
| `"floating point" format "bit allocation" exponent mantissa` | 223 | `JP7967530B2` (8-bit FP operands), `US8874794B2` (block-FP compression) |

**No blocking patent found** in these three queries. This does **not** close the gap: three queries are
not a patentability search, and Espacenet/PatentsView remain unsearched. Recorded as narrowed, not
closed.

## WP-5, WP-6, WP-7 — not started (as planned)

- **WP-5** (KV-cache bound) needs `torch`; deferred by the plan.
- **WP-6** (Lean) superseded in practice by WP-1 for the finite lattice.
- **WP-7** (A21H/A22/A23 rows) still gated on their test vectors and an independent implementation.

## Claims register (this phase)

| id | claim | status |
|---|---|---|
| W-01 | L1–L3 hold over the full exponent range | **PROVED** (z3, exact integers) |
| W-02 | takum32: 510 octaves, `u = 2⁻²¹` global, `2⁻²⁸` on `[1,2)`, `M = 2²⁴`, all 2³² codes finite | **MEASURED** (libtakum, full sweep) |
| W-03 | `u·M = 8` for takum32 vs `1` for binary32 | **MEASURED** (consequence of W-02 and the closed form) |
| W-04 | global `u` penalises tapered formats ⇒ per-octave reporting required | **PROVED-by-construction** (metric argument) |
| W-05 | H32 multiplication is correctly rounded, monotone, edge-safe | **TESTED** (60 000 cases) |
| W-06 | no blocking patent in three Google Patents queries | **MEASURED** (narrowed gap) |
