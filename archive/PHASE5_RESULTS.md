# Phase 5 — machine-checked verification of a hull codec (P-15)

**Date** 2026-12-31 · code `phase5/h32.py`, `phase5/verify.py` · solver `z3 5.5.0`
**Status** PROVED (z3, bit-level) + PROVED (hand, rational ordering) + MEASURED (accounting).
No repository was modified. No novelty claim is made for the *method* (see §6).

---

## 1. Object: H32, written from scratch

A 32-bit format with a BODY/RING hull, deliberately *not* BZT's spec, so that the verification is
independent of the project under evaluation:

```
  s (1) | c (2) | e (7) | f (22)
  c = 00  RING   value = e + f/2^22              e ∈ [0,127]   →  [0, 128)
  c = 01  BODY   value = (2^22 + f)·2^(e−85)     e ∈ [70,126]  →  [128, 2^64)
  c = 10  INF    f = 0 required
  c = 11  NaN    f ≠ 0 is a payload
```

Two finite classes, disjoint ranges, ordered: `RING < 128 ≤ BODY`. Sign is magnitude sign; `+0` and
`−0` are distinct codes with the same value (stated, not hidden).

## 2. What was machine-checked (z3, 32-bit bit-vectors)

| check | statement | result |
|---|---|---|
| **V1** | `key(x) = x ^ 0x80000000` for s=0, `~x` for s=1, is injective on all 2³² codes | **PASS** (unsat) |
| **V2a** | same-sign positive: `key(x) < key(y) ⟺ x < y` | **PASS** (unsat) |
| **V2b** | same-sign negative: `key(x) < key(y) ⟺ x > y` | **PASS** (unsat) |
| **V3** | `s‖c‖e‖f` reassembles the word for every code (fields partition the 32 bits) | **PASS** (unsat) |
| **V4** | the class field is a 4-way partition of the code space | **PASS** (unsat) |
| **V5** | the *natural* assignment `BODY=00 < RING=01` **violates monotonicity** | **8 counterexamples found** |
| **V6** | repaired assignment: no violation in 25 718 random finite pairs | **PASS** (TESTED) |
| **V7** | two independent decoders agree on 200 000 random + 10 boundary codes | **PASS** (0 mismatches) |
| **V8** | code-space accounting | **MEASURED**: 36.13 % reachable |

**V5's counterexample, printed by the search:** code `1F800000` (value ≈ 9.22 × 10¹⁸) sorts *below*
code `20400000` (value 1.0) under the natural assignment. Monotonicity is broken by a factor of
10¹⁸ — not a corner case, a structural one.

## 3. What was proved by hand (rational ordering)

z3 is the wrong tool where an exponent appears *in* the exponent of a rational; these four lemmas are
short enough to write out, and each is checked against the code by the sampled test V6.

- **L1 (RING, within zone).** For fixed `e`, `e + f/2²²` strictly increases in `f`. Across zones:
  `max(e) = e + (2²²−1)/2²² < e+1 = min(e+1)`. Hence RING is strictly increasing on `[0,128)`.
- **L2 (BODY, within zone).** For fixed `e`, `(2²²+f)·2^(e−85)` strictly increases in `f`. Across
  zones: `max(e) = (2²³−1)·2^(e−85) < 2²³·2^(e−85) = 2²²·2^(e+1−85) = min(e+1)`. Hence BODY is
  strictly increasing on `[128, 2⁶⁴)`.
- **L3 (the hull boundary).** `max RING = 128 − 2⁻²² < 128 = (2²²+0)·2^(70−85) = min BODY`. The two
  finite classes meet without gap and without overlap — this is *exactly* the property the BZT audit
  flagged as fragile, and here it is a proof obligation, discharged.
- **L4 (sign).** For `s=1` the value is `−magnitude`, strictly decreasing in code; `key` complements,
  reversing order; therefore ascending `key` ⇒ ascending value. V2 discharges the bit-level half.
- **Corollary.** `key` injective (V1) + order-preserving (V2, L1–L4) ⇒ the code→value map is strictly
  monotone in `key` order ⇒ injective on finite values, **except** `+0`/`−0`, which have distinct keys
  and the same value. That exception is deliberate and is the only one.

## 4. Two findings that only the accounting reveals

### F1 — a class bit is the most expensive bit in the word

The class field is 2 bits, so **each class owns 2²⁹ codes per sign = 25 % of the whole code space**
(`2·128·2²² = 2³⁰ = 1 073 741 824`). Measured reachability of H32:

| component | codes | share of 2³² |
|---|---|---|
| RING (128 integer zones × 2²² subdivisions) | 1 073 741 824 | **25.00 %** |
| BODY (57 of 128 exponents usable) | 478 150 656 | 11.13 % |
| ±Inf | 2 | 0.00000005 % |
| NaN payloads | 1 073 741 824 | 25.00 % |
| **unreachable** (BODY `e<70`/`e=127`, INF payloads, NaN reserved) | **2 743 074 816** | **63.87 %** |

So the hull mechanism is not cheap: 128 integers get 2²² subdivisions each, and the price is a
quarter of the space; a 2-bit class field allocates three quarters of the space to classes other than
the primary one. Compare what the *other* fields buy per bit: one exponent bit doubles the dynamic
range, one fraction bit doubles the precision — **a class bit buys a new kind of number at 50 % of the
codes**. Any hull design (A21H/A22/A23 included) has to justify that, and the justification is a
workload statement, not a format statement.

### F2 — monotonicity *forces* the class-code assignment

With `BODY=00 < RING=01` (the "natural" order, since BODY is the primary class) the codec is not
monotone (V5). The only order-consistent assignment is `RING=00 < BODY=01` for positive codes, because
RING's values lie entirely below BODY's. A designer who writes "00 — BODY, 01 — RING" — as the BZT
concept sketch does — has a codec whose sort order is wrong by up to 10¹⁸, and no test that samples
values will show it unless it samples *across* the class boundary. That is a concrete, checkable
warning for the project, derived without touching its code.

## 5. Limits of this result, stated plainly

- H32 is **my** format. Nothing here verifies BZT's A21H/A22/A23 implementation; it verifies a
  structurally similar design and produces obligations that any such design must meet.
- The hand lemmas L1–L4 are proofs on paper, checked by sampling (V6), not by a proof assistant. A
  Lean/Coq translation is the honest way to close that gap and is not done.
- V6 is a *test*, not a proof, for the repaired assignment; the proof is V1+V2+L1–L4 composed, and the
  composition argument is written, not machine-checked.
- Only the code→value direction is verified. Arithmetic (add/mul) on H32 is not implemented and
  therefore not verified.

## 6. Prior art and novelty

SMT bit-blasting for floating-point verification is established (`arXiv:2004.12699`, KeY `2101.08733`,
LifeJacket `1603.09290`), formally verified FP data types exist (`arXiv:2607.23715`), and
round-to-odd dot products have been formally verified (`arXiv:2612.14038`). I found **no** work that
verifies a *codec's* injectivity/monotonicity over the whole 32-bit space by a zone quotient with
machine-checked bit-level obligations — but "not found in 38 queries" is **UNKNOWN**, not novelty.
**No novelty is claimed.** What is claimed is: a reproducible verification artifact, two exact
findings, and one design obligation.

## 7. Claims register

| id | claim | status |
|---|---|---|
| P-01 | `key` is a bijection on 2³² codes | **PROVED** (z3, V1) |
| P-02 | `key` order = magnitude order, both signs | **PROVED** (z3, V2) |
| P-03 | fields partition the word | **PROVED** (z3, V3, V4) |
| P-04 | RING, BODY strictly increasing; boundary gap-free | **PROVED** (hand, L1–L3) + TESTED (V6) |
| P-05 | the natural class assignment is non-monotone, with 8 concrete counterexamples | **PROVED-by-example** (V5) |
| P-06 | 2-bit class field ⇒ 25 % of codes per class; H32 reaches 36.13 % | **MEASURED** (V8) |
| P-07 | two independent decoders agree | **TESTED** (V7, 200 010 codes) |
| P-08 | novelty of the method | **UNKNOWN — not claimed** |
