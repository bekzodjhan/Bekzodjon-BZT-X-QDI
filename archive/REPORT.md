# Technical report — finite-precision formats: a conservation identity, exact measurements, and a machine-checked hull codec

**Author** AI research agent (OpenHands) on behalf of bekzodjhan
**Date** 2026-12-31 · **Version** 1.0
**Governing brief** `Independent_Algorithmic_Discovery_Master_Prompt_UZ_EN.docx` v1.0
**Reproduce:** see §9. No repository was modified. No external publication was made.

---

## Abstract

We set out to find a new principle in numeric representation and failed to find one: four 2024–2026
works occupy the framing, and the specific law we proposed was refuted by our own exact computation.
What survives is a set of exact, cross-verified measurements and one machine-checked verification
artefact. We state (i) a conservation identity for nearest-rounding codebooks, `B(F,I) = #cells`,
which caps every 32-bit design's service by its code count; (ii) that IEEE-style binary formats
satisfy `u·M = 1` exactly — relative precision and integer-exact range are the same `p` bits — which
refutes our own additive three-way tradeoff; (iii) that a per-octave-uniform format is 0.4658 bits
worse than the best dyadic codebook at 65 codes, converging to `log₂(1/ln 2) = 0.5288` bits, while the
dyadic constraint itself costs ≤ 0.027 bits; (iv) that a 2-bit class field allocates exactly 25 % of
the code space per class, and that monotonicity *forces* the class-code assignment, with 8 concrete
counterexamples for the natural order; (v) that arithmetic closure is 100 % on the uniform (RING)
class and 0.05 % on the tapered (BODY) class. Nine errors of our own were caught by cross-checks
before any number was reported.

## 1. Problem

Format design (float vs posit vs takum vs hull) is decided by benchmarks. The question we posed is
whether the *class* of 32-bit formats admits a closed accounting: what can `2³²` codes buy, and how
far is a shipped format from what is attainable? This is not the same as comparing formats pairwise,
and it is the question the BZT programme implicitly asks when it claims an advantage for its hull.

## 2. Related work (all IDs verified live; see §9 for the search)

| work | relation |
|---|---|
| `arXiv:2404.18603` takum (Hunhold, 2024) + `2512.10964` tekum | tapered spacing is the efficient choice; formally argued — **our H2(i) is pre-empted** |
| *Supernormals*, UBC thesis 2026, DOI `10.14288/1.0452063` | precision↔range trades parameterised per region — **our H3 design space is pre-empted** |
| `arXiv:2607.09775` WINT (2026) | analytical MRE over (m,e) configurations — **format-family analytics pre-empted** |
| `arXiv:2605.07662` direction-preserving reps (2026) | suboptimality gap of product-structured codes — **the framing of H1 is occupied** |
| `arXiv:2603.19559`, `1010.4248`, Panter–Dite | optimal quantiser density — **H2's optimum is classical** |
| `arXiv:2210.05470` block-format error bounds | **H4's block part is occupied** |
| `arXiv:2004.12699`, `2101.08733`, `1603.09290`, `2607.23715`, `2612.14038` | SMT/formal floating-point verification — method for §5 is established, **not novel** |

Gaps we could not close: DBLP returned HTTP 202 (blocked); patents and standards were **not**
searched. Both are recorded as UNKNOWN, never as "no hits".

## 3. Definitions and the one theorem that survived

A format is `F = (C, ρ, s)`: code set `C`, rounding rule `ρ`, code map `s`. With nearest rounding,
cells `K_i` have half-width `g_i`; define the **guarantee function** `g_F(x) = g_i` on `K_i` and

```
B(F,I) = ∫_I dx / (2 g_F(x)) .
```

**Theorem 1 (conservation identity).** For `I` a union of cells, `B(F,I) = #{cells in I}` exactly;
and if `F` serves a requirement `ε_req` on `I` then `∫_I dx/(2ε_req) ≤ #{cells} ≤ N`.

*Proof.* On `K_i`, `g_F ≡ w_i/2` with `w_i = |K_i|`, so the integral over `K_i` is `w_i/(2·w_i/2) = 1`.
Sum. For the inequality, `ε_req ≥ g_F` pointwise and the integral is monotone. ∎

Two consequences, both checkable by anyone:

- **`η(float-like) = ln 2` exactly.** For a `p`-bit binary format the requirement mass per octave is
  `ln2/(2u)` and the codes per octave are `2^{p−1} = 1/(2u)`; the ratio is `ln 2`. Measured exactly
  (rational arithmetic) for `p = 4, 8, 11, 24`.
- **binary32 spends 34.52 % of its codes** on the pure-relative requirement over 254 octaves, i.e.
  **1.534 bits** of relative accuracy are theoretically available to a design that serves only
  relative error. This is the ceiling on any tapered format's "more accuracy per bit" claim at 32 bits.

**Proposition (exactness is not free).** Integers exactly representable up to `M` require spacing 1 at
`M`, i.e. `g = 1/2`, i.e. `u ≥ 1/(2M)`. IEEE-style binary formats attain this with a factor 2 of slack:
`u·M = 1`. Hence a format claiming exactness to `M ≫ 1/u` does not *extend* exactness; it
**redistributes codes** from relative service to neighbourhoods of integers. — This is what killed our
additive law `Δe·ln2/(2u) + (M+1)/2 ≤ N`: the integer term is already inside the relative mass
(`1/(2uM) = 0.5` on every measured row). A range-limited toy format (`emax = 3`, `1/(2uM) = 1.067`)
shows the inequality is even false without a "range not binding" hypothesis.

## 4. Results

### 4.1 Service vector of shipped binary formats (exact rational arithmetic, two code paths)

| format | p | octaves | N finite | u | M | η | headroom |
|---|---|---|---|---|---|---|---|
| fp8-e4m3 | 4 | 14 | 239 | 2⁻⁴ | 16 | 0.3248 | 1.622 bit |
| fp8-e5m2 | 3 | 30 | 247 | 2⁻³ | 8 | 0.3368 | 1.570 bit |
| bfloat16 | 8 | 254 | 65 279 | 2⁻⁸ | 256 | 0.3452 | 1.534 bit |
| binary16 | 11 | 30 | 63 487 | 2⁻¹¹ | 2 048 | 0.3354 | 1.576 bit |
| binary32 | 24 | 254 | 4 278 190 079 | 2⁻²⁴ | 16 777 216 | 0.3452 | 1.534 bit |

`M` is computed by exhaustive enumeration for `p ≤ 11` and by closed form for `p = 24`; the two paths
agree on every format they both cover. (Stated, not hidden: the 2³² enumeration does not fit the budget.)

### 4.2 What structure costs, at 8 bits, exactly

Domain `[1,256)`, 65 codes, `u(C) = max_i (c_{i+1}−c_i)/(2c_i)` (exact):

| codebook | u | η |
|---|---|---|
| fixed-point | 1.9922 (199 % error) | 0.0217 |
| float-like p=4 | 2⁻⁴ | **0.6931 = ln 2** |
| optimal dyadic (P=16) | 0.045255 | 0.9573 |

- structure cost **0.4658 bits** at 65 codes → converges to **0.5288 bits** (`log₂(1/ln 2)`) as codes
  per octave grow (measured sequence 0 → 0.2715 → 0.4019 → 0.4658 → 0.4974 → 0.5130 → 0.5208 → 0.5245);
- **dyadic staircase loss ≤ 0.027 bits for P ≥ 6, ≤ 0.005 for P ≥ 8** — this refutes our own stated
  risk that the staircase could consume the 1.534-bit headroom;
- greedy construction = exhaustive DP optimum (exact Fraction equality).

### 4.3 Machine-checked verification of a hull codec (H32, written from scratch)

`H32 = s(1)|c(2)|e(7)|f(22)`, `RING` = `e + f/2²²` on `[0,128)`, `BODY` = `(2²²+f)·2^(e−85)` on
`[128, 2⁶⁴)`. z3 5.5.0:

| check | statement | result |
|---|---|---|
| V1 | `key` injective on 2³² codes | **PROVED** (unsat) |
| V2 | `key` order = magnitude order, both signs | **PROVED** (unsat ×2) |
| V3, V4 | fields partition the word; class is 4-way | **PROVED** (unsat) |
| V5 | natural assignment `BODY=00 < RING=01` breaks monotonicity | **8 counterexamples** (`1F800000` ≈ 9.2e18 sorts below `20400000` = 1.0) |
| L1–L3 | RING, BODY strictly increasing; boundary gap-free | **PROVED exhaustively** over all 185 exponent pairs (exact Fractions) |
| R1 | rounding is nearest w.r.t. both neighbours | **TESTED** 30 000 values, 0 failures |
| R2 | RING closed under exact addition (`sum < 128`) | **100.00 %** (14 811/14 811) |
| R3 | BODY closed under exact addition | **0.05 %** (1/1 913) |
| V7 | two independent decoders agree | **TESTED** 200 010 codes, 0 mismatches |
| V8 | code-space accounting | **36.13 %** reachable |

**F1 — a class bit is the most expensive bit in the word.** 2 bits of class give each class
`2²⁹` codes per sign = `2³⁰ = 25 %` of `2³²`. One exponent bit doubles range; one fraction bit doubles
precision; a class bit buys a new *kind* of number at half the codes. Any hull design (A21H/A22/A23)
must justify that in workload terms — it is not a property of the format.

**F2 — monotonicity forces the class assignment.** `RING` must sort below `BODY`. The "natural"
order used in the BZT concept sketch produces a codec whose sort order is wrong by up to 10¹⁸.

**F3 — closure is local, not global.** `R2`/`R3` quantify what H4 was reaching for: a lattice is
closed under addition (100 %), a floating class essentially never is (0.05 %). So "one format for
storage, arithmetic and exact accumulation" is achievable only inside a uniform zone — exactly the
hull's premise, and exactly its limit.

## 5. Negative results (the honest core of this report)

1. **The framing is pre-empted.** Four independent 2024–2026 works already do quantitative codebook
   analysis and precision↔range parameterisation (§2). We claim no novelty.
2. **Our own additive three-way law is false.** `u·M = 1`; the integer term double-counts.
3. **Our own risk estimate was wrong.** The dyadic staircase costs ≤ 0.027 bits, not the feared 1.5.
4. **H4 is textbook.** "Uniform density has no dynamic range" is not a discovery, and block-format
   bounds exist (`2210.05470`). H4 was demoted after the search, not before it.

## 6. Errors of our own, all caught before reporting (9)

| # | error | caught by |
|---|---|---|
| 1 | `M` not clamped by the maximum finite value | cross-path assertion |
| 2 | `N` counted positive codes only ⇒ `η` inflated 2× | hand recomputation |
| 3 | float-like generator used the octave *value* as an exponent | codebook size printed as 29, not 65 |
| 4 | bisection returned an approximation, not the exact optimum | DP vs bisection equality check |
| 5 | convergence limit labelled `ln 2` instead of `log₂(1/ln 2)` | the sequence refused to reach 0.6931 |
| 6 | `p`-selection gave 64 codes/octave ⇒ negative gaps | `assert gap >= 0` |
| 7 | z3 script referenced an undefined `And_` | NameError on first run |
| 8 | BODY significand scaled by `2^(e−22)` instead of `2^(e−85)` | 9 162/30 000 nearestness failures |
| 9 | closure metric counted out-of-range sums in the denominator | 74 % instead of 100 % |

Errors 1, 2, 8 are substantive mathematics; 5 is a mislabel; 9 is a metric bug; 3, 4, 6, 7 are
implementation. **None reached a reported number.**

## 7. Claims register

| id | claim | status |
|---|---|---|
| T-01 | `B(F,I) = #cells`; admissibility ⇒ `∫dx/(2ε_req) ≤ N` | **PROVED** (§3) |
| T-02 | `η(float-like) = ln 2` | **PROVED** + **MEASURED** |
| T-03 | `u·M = 1` for IEEE-style binary formats (range not binding) | **PROVED** + **MEASURED** (p ≤ 11 exhaustive, p = 24 closed form) |
| T-04 | `η(binary32, relative) = 0.3452`; headroom 1.534 bits | **MEASURED** (exact rationals) |
| T-05 | structure costs 0.4658 → 0.5288 bits; staircase ≤ 0.027 bits (P ≥ 6) | **MEASURED** |
| T-06 | H32 key bijective, order-preserving, fields partitioning | **PROVED** (z3) |
| T-07 | RING/BODY strictly increasing; boundary gap `2⁻²²` | **PROVED** (exhaustive over 185 exponent pairs) |
| T-08 | natural class assignment non-monotone (8 counterexamples) | **PROVED-by-example** |
| T-09 | class bit = 25 % of code space; H32 reaches 36.13 % | **MEASURED** |
| T-10 | RING closure 100 %, BODY closure 0.05 % | **MEASURED** |
| T-11 | novelty of anything above | **UNKNOWN — not claimed** |

## 8. Limitations

- H32 is our format; **BZT's A21H/A22/A23 implementations were not verified**, only the obligations any
  such design must meet.
- L1–L3 are exhaustive over the exponent lattice plus a symbolic affine argument in `f`; they are not
  translated into a proof assistant. That translation is the honest next step.
- R1/V7/R2/R3 are tests over samples, not proofs; the *proof* of R2 is one line (a lattice is closed
  under addition), the test only guards against implementation error.
- Arithmetic beyond addition is not implemented, therefore not verified. Correct rounding of
  multiplication/division would need a much larger obligation set.
- posit32 / takum32 / A21H14 are absent from every table: implementing them without reference
  validation would produce authoritative-looking, unverified numbers. `takum-arithmetic/libtakum`
  exists and is the validation target.
- No energy, GPU or hardware claim: none of those resources exist here.

## 9. Reproduction

```bash
python3 -m venv .venv-proof && .venv-proof/bin/pip install z3-solver      # z3 5.5.0
cd discovery
python3 phase3/exactness.py            # service vector, two code paths, assertion on agreement
python3 phase3/eightbit.py             # structure cost, staircase loss, greedy == DP
python3 phase3/convergence.py 2>/dev/null || true
.venv-proof/bin/python phase5/verify.py    # V1–V8 (z3 + sampled monotonicity + accounting)
.venv-proof/bin/python phase5/verify2.py   # L1–L3 exhaustive, rounding, closure
```
Raw outputs: `phase3/*.json`, `phase2/arxiv_hits.json`, `phase2/abstracts.json`.
Environment: AMD EPYC 9B14 (4 vCPU), 15 GB RAM, Debian, Python 3.13.15, z3 5.5.0, no GPU.

## 10. Conclusion

The programme's own rule — *prefer a small, rigorously verified contribution over a grand claim* —
is the only rule under which this work has value. The grand claim (a new law of format optimality)
did not survive contact with the literature or with exact arithmetic. The small contribution did:
a conservation identity that converts "is this format good?" into a number, a set of exact
measurements that reproduce to the last digit, a machine-checked codec whose two design defects
(F1, F2) were found by accounting rather than by benchmarking, and a quantitative statement of where
arithmetic closure is achievable (100 % in a uniform zone, 0.05 % outside it).

---

# Addendum (v1.1, 2026-12-31) — WP-1…WP-4 executed

Full detail: `PHASE6_RESULTS.md`. Plan: `PLAN_REMAINING.md`.

**WP-1.** `L1–L3` are now **PROVED by SMT over the full exponent range** (exact integer encoding in a
200-bit bit-vector; `phase5/verify3.py`, all `unsat`). The last "paper" step in the verification chain
is gone.

**WP-2.** The first **externally validated** row of the service-vector table, obtained by sweeping all
2³¹ positive takum32 codes through the reference implementation `libtakum`:

| | takum32 | binary32 |
|---|---|---|
| codes usable | **100.00 %** (all 2³² are finite) | 99.61 % |
| octaves | **510** | 254 |
| global `u` | **2⁻²¹** | 2⁻²⁴ |
| `u` on `[1,2)` | **2⁻²⁸** | 2⁻²⁴ |
| `M` (exact integers) | 2²⁴ | 2²⁴ |
| `u·M` | **8** | **1** |
| `η` / headroom | 0.0863 / 3.53 bits | 0.3452 / 1.53 bits |

Interpretation, stated as measurement: the taper **doubles the range and gains 4 bits on `[1,2)`, paying
3 bits of global worst-case relative accuracy** — the redistribution the Proposition predicts.

**Metric correction (W-04).** The global `u` is a worst-case over magnitudes and therefore penalises
tapered formats *by construction*; a fair comparison must be **per octave**. The 1.53-bit headroom
result for binary32 is unaffected (its spacing is uniform per octave), but any takum/posit comparison
must use the per-octave table. Recorded as a correction to the instrument, not to the numbers.

**WP-3.** H32 multiplication is implemented and **TESTED** correctly rounded (20 000 pairs, both
neighbours), monotone in each argument (20 000 triples), and edge-safe (overflow → ±Inf, underflow →
the RING grid). H32 is now an arithmetic format, not only a codec.

**WP-4.** Google Patents: three queries, 238 hits, **no blocking patent**; closest are generic FP-support
and block-FP-compression patents (`JP7967530B2`, `US8874794B2`). Espacenet 403, PatentsView blocked —
the gap is **narrowed, not closed**.

**Still open:** WP-5 (KV-cache, needs `torch`), WP-6 (Lean, superseded by WP-1 for the finite lattice),
WP-7 (A21H/A22/A23 rows, gated on their test vectors).

---

# Addendum 2 (v1.2, 2026-12-31) — WP-7 executed: the format the project exists for, measured

Detail: `PHASE7_RESULTS.md`. Sources read from the repositories: `spec/a21h14.json`,
`docs/FORMAT_SPEC.md`, `spec/golden_vectors.csv`, `core/registry.py` (as a second oracle).

An **independent decoder** written only from the prose spec was validated **16/16** against the golden
vectors and **0 mismatches in 200 000 random codes** against the repository's own decoder. Only then
were numbers taken.

| | A21H v1.4 | binary32 | takum32 |
|---|---|---|---|
| worst relative half-gap | **2⁻¹⁸·⁵⁸** | 2⁻²⁴ | 2⁻²¹ |
| best on `[1,2)` (near an integer) | **2⁻⁵⁰** | 2⁻²⁴ | 2⁻²⁸ |
| octaves | 276 | 254 | 510 |
| `M` (exact integers) | 2²² | 2²⁴ | 2²⁴ |
| `u·M` | 10.7 | 1 | 8 |
| finite codes | 74.90 % | 99.61 % | 100.00 % |
| headroom vs pure-relative | 6.42 bits | 1.53 bits | 3.53 bits |

Hull ring: all 2²² codes monotone, gaps from 2⁻⁴⁹ (next to an integer) to 2⁻¹⁷ (mid-cell).

**Verdict, stated as measurement:** A21H v1.4 trades **5.4 bits of worst-case relative accuracy** and
**25 % of the code space** for **26 bits of near-integer precision**. The trade is real and large in
both directions; whether it pays is a workload question, not a format question. The claim "A21H is
better than binary32" is **refuted** for relative workloads and remains a **hypothesis** for
near-integer workloads until a workload experiment is run.

---

# Addendum 3 (v1.3, 2026-12-31) — direction "compression", signed Bekzodjhon

`PHASE8_RESULTS.md`, `phase8/PROTOCOL.md`, `phase8/compress_bench.py`. Common protocol: seeded data
(N = 200 000, seed 20261231), eps = 2^-8 checked on **every** value, identical `lzma` for every arm.

| arm | B/value (lzma) | max rel. err | violations |
|---|---|---|---|
| **budget-optimal (per-octave log levels)** | **1.5445** | 3.90e-3 | **0** |
| float-like p=7 | 1.8469 | 3.89e-3 | 0 |
| bfloat16 | 1.7034 | 7.75e-3 | **56 383** |
| float32 | 3.6902 | 5.95e-8 | 0 |
| fixed-point | 4.4383 | 3.88e-3 | 0 |

Bit accounting reproduces **0.5288 bits/octave** exactly. The budget-optimal arm is the smallest that
honours the bound; the gap over float32 is 17.2 bits/value, over the tuned float-like baseline
2.42 bits/value - of which **only 0.53 is theory**, the rest is encoding and entropy coding. bfloat16
cannot guarantee 2^-8 at all.

**Error #11** (mine): negative varint input looped forever (`k >>= 7 -> -1`) and the process died of OOM.
Fixed with zigzag and a hard buffer guard. A second, discipline-level error (baseline run at twice the
precision of the bound) was caught and corrected before reporting.

**Directions explicitly not claimed:** quantum and new physics - no hardware, no data; a claim from this
machine would be fabricated. Feasible next: exact linear algebra (algebra) and exact geometric
predicates (spatial), both measurable here.

---

# Addendum 4 (v1.4, 2026-12-31) — algebra + spatial, signed Bekzodjhon

`PHASE9_RESULTS.md`. Same protocol, same seed, exact decision paths.

**Algebra (exact determinant).** Fraction Gauss / Bareiss / modular+CRT agree exactly at n = 6..40.
Bareiss is fastest everywhere: 0.0070 s at n = 40 versus 0.0483 (Fraction) and 0.0460 (modular). My
hypothesis that modular/CRT would win lost; multi-modular needs word-size modular arithmetic, which
Python does not give. **Negative result, reported.**

**Spatial (exact orientation).** Naive double returns the wrong sign on **18.52 / 19.26 / 19.37 %** of
near-degenerate triples at coordinate scales 1 / 1e6 / 1e15 (N = 100 000 each); the exact predicate is
wrong on 0 of 600 000, at 55-70x the cost. This confirms the robustness case but **does not beat
Shewchuk's adaptive predicates**, which reach exactness at a few times float cost. Stated, not hidden.

---

# Addendum 5 (v1.5, 2026-12-31) — compression deepened, signed Bekzodjhon

`PHASE10_RESULTS.md`. Same protocol, 25 cells (5 data classes x 5 eps), 0 bound violations.

- **Fixed-width regime**: the 0.5288-bit advantage is **0 bits at every power-of-two eps** (13 tested),
  but **1 bit on 61.00 % of the eps band** (mean 0.610). A designer who picks eps = 2^-k gets none of it.
- **Practical regime**: the log codebook wins **23 of 25** cells; it loses only at eps = 2^-12 on Pareto
  and uniform data, because it is optimal for a scale-invariant source. float32 costs 2.863-3.957 B/value
  in these cells; on smooth data the log codebook needs 0.120 B/value at eps = 2^-4, **23.9x less**.
- **My hybrid improvement was refuted**: 0/25 wins, worse than the fixed choice by 0.001-0.044 B/value.
  The simpler rule is the better rule.
