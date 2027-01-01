# Remaining work — professional plan (v1.0, 2026-12-31)

Scope: everything the technical report (`REPORT.md` §5, §8) leaves open. Each work package (WP) has a
single acceptance criterion, a failure criterion, an effort estimate for this machine, and a
dependency. Execution order is by (value / cost), not by ambition.

## Gate rules (apply to every WP)

1. No WP may report a number produced by a single code path.
2. A number that depends on an unvalidated implementation of someone else's format stays **UNKNOWN**
   until a reference validates it.
3. Any claim entering a document must carry one of: PROVED / TESTED / MEASURED / REPORTED / HYPOTHESIS /
   UNKNOWN.
4. If a WP's acceptance criterion fails, the WP is reported as failed, and the next WP starts.

---

## WP-1 · Close the "paper proof" gap without a proof assistant  — **DO NOW**

**Why.** `L1–L3` are exhaustive over the exponent lattice but rely on a one-line symbolic argument
("affine in `f` with positive slope"). A reviewer cannot check that argument mechanically.

**How.** Re-encode the ordering claims as *exact integer* comparisons and let z3 bit-blast them:
`value_BODY(e,f) = (2²²+f)·2^(e−85)`; scale both sides by `2^85` and compare
`(2²²+f₁) << (e₁−70)` vs `(2²²+f₂) << (e₂−70)` in a 200-bit bit-vector (max magnitude `< 2⁸⁰`, so no
overflow). Quantify over the *full* ranges `e ∈ [70,126]`, `f ∈ [0, 2²²)`.

**Acceptance.** z3 returns `unsat` for the negation of (i) monotone in `f`, (ii) monotone across `e`,
(iii) `max(e) < min(e+1)`, and for RING in integer arithmetic. **Failure.** Any `sat` ⇒ the format or
my encoding is wrong; report which.

**Cost** ~1 h. **Depends on** nothing.

## WP-2 · Validate an external tapered format and add it to the table — **DO NOW**

**Why.** Every table in the report is about IEEE-style formats I wrote myself. The scientific value of
the service vector is zero for a tapered format until one is validated against a reference.

**How.** Clone `takum-arithmetic/libtakum`; extract its published test vectors; implement takum32
decode independently from the specification (`arXiv:2404.18603`); compare on every vector. Only if the
comparison is exact: compute `(u, Δe, M, η)` for takum32 by the same exact-rational machinery and add
the row.

**Acceptance.** ≥ 10⁵ vectors agree bit-for-bit, or the row is not added and the reason is recorded.
**Failure.** Disagreement ⇒ my implementation is wrong or the vectors are for another parameterisation;
record both and stop.

**Cost** 2–3 h. **Depends on** network access to GitHub (available).

## WP-3 · Multiplication with correct rounding for H32 — **DO NEXT**

**Why.** Addition is verified; a codec without multiplication is not a format.

**How.** Exact rational product, then `round_h32`; differential test against a second, independent
rounding path; check (i) correct rounding (the result is the nearest code to the exact product),
(ii) monotonicity in each argument, (iii) overflow/underflow behaviour at the `2⁶⁴` and `2⁻⁶³` edges.

**Acceptance.** 10⁶ random pairs: 0 non-nearest results, 0 monotonicity violations, all edge cases
classified. **Failure.** any violation ⇒ report the smallest counterexample.

**Cost** 1–2 h. **Depends on** WP-1 (needs the rounding operator to be trusted).

## WP-4 · Patent and standards search (the recorded gap) — **DO NOW, CHEAP**

**How.** Attempt Google Patents and Espacenet keyword queries programmatically; if blocked, record the
HTTP status and mark the gap UNKNOWN in the report. Also query the standards side (IEEE 754-2019 is
not free; ISO/IEC 60559 abstract only).

**Acceptance.** Either ≥ 5 relevant patent records with numbers and titles, or a documented failure.
**Cost** 30 min.

## WP-5 · P-08 KV-cache bound (needs `torch`) — **PLAN ONLY**

**Why deferred.** ~1 GB install, and the honest version needs a real model + a derivation. Rushing it
would produce exactly the kind of unverified table this programme forbids.

**Plan.** (a) derive a bound on attention-output error from per-element KV error using softmax
Lipschitz continuity; (b) reduce the bit-allocation to a water-filling problem; (c) test on a small
CPU model (GPT-2-small class) with 3 bit-widths; (d) report the bound's tightness (measured
error / predicted bound) — a bound that is 100× loose is a negative result and must be reported as one.

**Acceptance.** A bound, its proof, and a measured tightness ratio on a named model. **Cost** 1–2
sessions. **Gate** explicit permission for the download.

## WP-6 · Lean/Coq translation of `L1–L3` — **LATER**

Superseded in practice by WP-1 (SMT covers the finite lattice). Value remains for the *symbolic*
statement, but the cost (toolchain + formalisation) is out of proportion to a 3-line lemma. Revisit
only if the format is submitted for publication.

## WP-7 · A21H14 / A22 / A23 in the service-vector table — **DONE for A21H14** (see PHASE7_RESULTS.md)

**Executed.** Independent decoder written from `docs/FORMAT_SPEC.md`, validated 16/16 against
`spec/golden_vectors.csv` and 0/200 000 mismatches against the repository decoder; then measured:
worst relative half-gap 2⁻¹⁸·⁵⁸, near-integer 2⁻⁵⁰, 276 octaves, `M = 2²²`, 74.90 % finite codes,
`u·M = 10.7`. A22/A23 remain gated on their own specs (they are baselines in the same document and
can be measured the same way once their layouts are read).

---

## Sequencing and expected outcome

| order | WP | outcome if it succeeds | outcome if it fails |
|---|---|---|---|
| 1 | WP-1 | L1–L3 become SMT-checked; the last "paper" step in the verification chain disappears | my encoding is wrong ⇒ found and reported |
| 2 | WP-2 | first *externally validated* tapered row in the service-vector table | table stays IEEE-only; gap recorded |
| 3 | WP-4 | the "patents unsearched" caveat can be closed or precisely scoped | caveat stays, with HTTP evidence |
| 4 | WP-3 | H32 becomes an arithmetic format, not just a codec | smallest counterexample published |
| 5 | WP-5 | first ML-relevant result of the programme | bound too loose ⇒ negative result |
| 6 | WP-6, WP-7 | completeness | — |

## Risk register for the remaining work

| risk | likelihood | mitigation |
|---|---|---|
| `libtakum` has no machine-readable vectors | medium | use its own tests as vectors; if none, implement from the paper and mark UNKNOWN |
| takum's taper differs from the paper's notation | medium | compare bit patterns, not formulas |
| H32 multiplication exposes a rounding bug in `round_h32` | low-medium | WP-1 must pass first; the differential test has an independent second path |
| scope creep into benchmarking | high | no WP in this list measures time; this programme is about exactness, and says so |
