# Independent Algorithmic Discovery — Phase 0–3 report and research plan

**Document** `discovery/RESEARCH_PLAN.md` · **Version** 0.1 · **Date** 2026-12-31
**Governing brief** `Independent_Algorithmic_Discovery_Master_Prompt_UZ_EN.docx` v1.0 (Section 13)
**Status** plan only — **no repository was modified, no production code was written.**
**Location note** `discovery/` is outside all four audited git repositories (verified:
`/workspace/project` is not a git repository).

### Evidence labels used in this document

| label | meaning |
|---|---|
| **PROVED** | I derived it; the derivation is written down and checkable here |
| **TESTED** | a specified test passed (not a proof) |
| **MEASURED** | measured by a command I ran in this session, environment recorded |
| **REPORTED** | an external source states it; I did not reproduce it |
| **HYPOTHESIS** | proposed, not established |
| **UNKNOWN** | not checked |

Nothing here is a research result yet; it is a plan plus the arithmetic that motivates it.

---

# A. Accessible resources (what I can and cannot inspect)

## A.1 Machine (MEASURED)

| item | value |
|---|---|
| CPU | AMD EPYC 9B14, **4 vCPU**, x86-64 |
| RAM | 15 GB total, ~13 GB available |
| GPU / accelerators | **none** |
| toolchain | Debian, `gcc 14.2.0`, `node v24.22.3` |
| Python | `3.13.15` (system: no packages); venvs: `/workspace/project/.venv-baseline`, `/tmp/base_theory/.venv`, `/tmp/base_qdi/.venv` |

## A.2 Libraries (MEASURED, `importlib` probe in `.venv-baseline`)

| available | missing (would need install) |
|---|---|
| `numpy 2.6.0`, `pytest 9.2.0` | `scipy`, `sympy`, `mpmath`, `gmpy2`, `z3`, `hypothesis`, `numba`, `torch`, `sklearn`, `pandas`, `matplotlib`, `zfpy`, `zstandard` |

Consequence stated before any promise: **no LLM/GPU experiment can run today**; the ML hypothesis
(P-08) needs `torch` (~1 GB) and explicit permission. Proof tooling (`z3`, `sympy`) and
arbitrary-precision arithmetic (`mpmath`) need small installs. Everything else in this plan needs only
`numpy` + the standard library + `gcc`.

## A.3 Repositories — read-only inventory (MEASURED)

| repository | HEAD | worktree | role per ADR 0001 |
|---|---|---|---|
| `BZT-EC1` | `d7b1456` | clean | normative code base (A21H + Z family) |
| `BZT-CE32-bit21-bit24` | `319c27e` | clean | artifact / history repository |
| `Bekzodjon-Teoriyasi` | `093a1d2a` | clean | theory repository (BZT-R, BZT-P, check set) |
| `Bekzodjon-BZT-X-QDI` | `9acb9f9` | clean | experiment repository (micro-float, BFP, KV cache) |

I have read these in depth before (the Phase 0 audit of the BZT programme, merged as `dec7d33e`), so I
know their claims, gates and defects. **Per the independence requirement I do not start from them
here:** BZT appears in this plan only as one candidate baseline to be measured, and the top candidate
(P-01) is a question about *all* 32-bit formats, chosen because it can be decided by mathematics
rather than by benchmarking BZT.

## A.4 Network (MEASURED)

| capability | state |
|---|---|
| arXiv API (`export.arxiv.org/api/query`) | **works** — used below for real, checkable IDs |
| general HTTPS | works |
| Tavily search API | **quota exhausted** (`status 432`) — not used |
| Google Scholar / IEEE / ACM full text | not attempted; paywalled items will be marked **UNKNOWN**, never cited from memory |

## A.5 What I could not inspect

- No GPU, no FPGA, no quantum hardware: any hardware claim would be fabrication, so none is made.
- Paywalled literature (IEEE Xplore, ACM DL, patent full text): metadata I can verify will be
  recorded; the rest stays **UNKNOWN**.
- The BZT repositories' `results/*.csv` are `reported-unverified` (my earlier audit) and will not be
  used as evidence for anything here.

---

# B. Initial problem landscape

Eight domains, eighteen candidate problems. For each: real user, bottleneck, measurable objective, why
current methods may be inadequate. **Level** = A practical algorithm · B mathematical principle ·
C paradigm.

## B.1 Numerical representation and arithmetic

**P-01 · What can a finite code budget buy? (format coding law)** — Level B
User: anyone designing or choosing a numeric format (hardware vendors, ML runtimes, compilers).
Bottleneck: format design is settled by folklore, benchmark suites and parameter sweeps (float vs
posit vs takum); there is no closed statement of which service guarantees are simultaneously attainable
with N codes. Measurable objective: relative accuracy, octave coverage, count of exactly representable
integers, versus a computable frontier. Inadequacy: existing work compares *formats*, not the *class*;
a format can be "best measured" and still sit far inside the attainable frontier, and no benchmark
exposes that.

**P-02 · Exact accumulation for piecewise-dyadic formats with provably minimal width** — Level A/B
User: numerical libraries (dot products, reductions), reproducible-computing users.
Bottleneck: Kulisch accumulators are exact but wide; tapered formats place values on many different
dyadic grids, so the natural accumulator is wider than necessary. Objective: accumulator width as a
function of the format's dyadic reach and the term count, with a minimality proof. Inadequacy: bounds
exist per-format, not as a theorem over a format family.

**P-03 · Certified precision allocation without linearisation** — Level B
User: mixed-precision tuning (compilers, Herbie-like tools), tensor compilers.
Bottleneck: error models are first-order, so allocated precisions are justified approximately; the exact
worst case over the rounding lattice is not computed. Objective: exact worst-case output error of an
affine DAG plus the optimal precision assignment, with a certificate. Inadequacy: linearised models can
be arbitrarily wrong under severe cancellation — the regime that matters.

**P-04 · Reproducible reduction with no extra state** — Level A
User: distributed numerical codes, database aggregation. Bottleneck: order-independent summation needs
extra bits or pre-rounding; databases pay for it. Objective: order-independence at ~float speed with no
extra word per element. Inadequacy: **REPORTED** dense prior art (`arXiv:1802.09883`) — only a narrow
engineering slot remains.

## B.2 Compression and information theory

**P-05 · Error-bounded codecs that certify *queries*, not values** — Level B
User: analysis over compressed archives; time-series databases. Bottleneck: pointwise bounds (SZ/zfp) do
not compose into useful bounds for range sums, dot products or aggregates, so analysts decompress.
Objective: a codec whose guarantee is on a query class, with a tight envelope and a rate comparison.
Inadequacy: **REPORTED** quantity-of-interest preservation is active (`arXiv:2412.02799` QPET,
`arXiv:2304.11768` TopoSZ) — the naive framing is taken; only the theory (tight envelope + converse)
may be open.

**P-06 · Converse for error-bounded lossy compression** — Level B
User: same. Bottleneck: achievability dominates; few converses state the minimum rate for a pointwise
guarantee on a data class. Objective: a computable lower bound and a code within a constant of it.
Inadequacy: rate-distortion with *pointwise* constraints is not the classical setup.

**P-07 · Adaptive entropy coding with a computable regret for heavy-tailed residuals** — Level B
User: columnar stores, time-series codecs. Bottleneck: parameter choice is heuristic; worst-case regret
versus the best static model is not computed in practice. Inadequacy: universal-coding theory is
asymptotic; practitioners cannot evaluate the constant.

## B.3 Machine learning

**P-08 · KV-cache precision with a provable attention-output bound** — Level A
User: LLM inference (the dominant serving cost). Bottleneck: the cache grows with context; quantising
it changes outputs and the bound is unknown, so bits are chosen empirically. Objective: a certified
bound on attention-output error given per-element KV error, plus an allocation minimising it under a
byte budget (water-filling). Inadequacy: empirical studies exist; a tight bound actually used to
allocate is not standard. **Feasibility here: needs `torch` + a small model, CPU only.**

**P-09 · Rounding mode and error feedback in low-precision training** — Level A
User: training frameworks. Bottleneck: stochastic vs deterministic rounding is chosen by ablation.
Inadequacy: a crowded area — included in order to be **rejected early** if the search confirms
saturation.

**P-10 · Quantisation as exact nearest-lattice decoding for a task metric** — Level B
User: inference runtimes. Bottleneck: rounding minimises *value* error, not the error of the downstream
functional. Objective: certified optimal code selection for a stated linear functional (CVP in low
dimension). Inadequacy: task-aware quantisation exists empirically; the exact-decoding view with a
certificate is not the standard formulation.

## B.4 Memory, data movement, systems

**P-11 · Traffic model for mixed-precision tensors** — Level A
User: kernel authors. Bottleneck: speedups are claimed per kernel while the binding constraint is
bandwidth. Objective: a traffic model (decode + index + padding) that predicts when a format change
can pay, validated on CPU caches. Inadequacy: roofline models exist; format-specific traffic accounting
is usually omitted. More measurement discipline than discovery — low level.

**P-12 · Random access under compression with certified latency** — Level A
User: archives, analytics. Bottleneck: block codecs trade ratio for seek granularity heuristically.
Objective: a ratio-vs-seek Pareto curve with a model. Inadequacy: engineering literature exists; theory
thin, impact modest.

## B.5 Scientific computing

**P-13 · Bias (not variance) of aggregates through a codec** — Level B
User: climate/geophysics pipelines that compress before analysis. Bottleneck: codec error is treated as
noise, not as a structured bias that aggregates inherit. Objective: characterise the induced bias of
linear functionals and design an encoder whose bias is exactly zero for a declared query class.
Inadequacy: overlaps P-05; the bias view is the less-explored half.

## B.6 Parallel, hardware-aware, energy

**P-14 · Precision selection under an energy budget** — Level B
User: edge inference. Bottleneck: energy is absent from every error model, so precision/energy
tradeoffs stay empirical. Inadequacy on this machine: **no energy counter verified** (RAPL availability
**UNKNOWN**), so this problem is **not measurable here** and is declared infeasible rather than faked.

## B.7 Robustness, verification

**P-15 · Exhaustive verification of code-space properties (injectivity, monotonicity, closure)** —
Level A/B
User: anyone shipping a format (a codec bug is silent corruption). Bottleneck: 2^32 codes are swept by
brute force but there is no *proof*, and sweeps do not cover arithmetic closure. Objective: a
symmetry-quotient + SMT method proving properties for the full code space, with the quotient proved
sound. Inadequacy: plain bit-blasting does not exploit format structure.

**P-16 · Adversarial failure taxonomy of formats** — Level A
User: security-adjacent. Bottleneck: NaN payloads, subnormal storms, signed zero and denormal
slowdowns are folklore. Objective: a measured taxonomy with cost numbers. Inadequacy: mostly
measurement; valuable, not a discovery.

## B.8 New computational models

**P-17 · Service-region computation: precision as a declared contract, propagated exactly** — Level C
User: numerical software that must certify outputs. Bottleneck: interval/ball arithmetic exists but is
slow and pessimistic. Objective: certified radii updated in O(1) with compiler-chosen precision.
Inadequacy: ball arithmetic is 10–100× slower; "certify but cheap" is unsolved. **High risk; may reduce
to known mid-rad arithmetic.**

**P-18 · Quantum-inspired sketching for attention (explicitly NOT a quantum algorithm)** — Level C
User: long-context inference. Bottleneck: attention is O(n²) in traffic. Objective: a
tensor-network/sketching scheme with an error bound on attention output. Inadequacy: many sketching
results exist; the honest framing is "quantum-inspired classical sketching". **No genuine quantum
algorithm is proposed anywhere in this plan** — no qubit model, no unitary construction, no
error-correction resource estimate, therefore no quantum claim (Section 5 of the brief).

---

# C. Ranked candidate problems

Scores 1–5. `Novelty-safe` is oriented for readability: **5 = low novelty risk**, 1 = high.
`Feasible here` = runs on 4 CPU cores, ≤ 15 GB RAM, no GPU, at most small pip installs.

| id | problem | Lvl | Impact | Feasible here | Novelty-safe | Testable | Σ | tier |
|---|---|---|---|---|---|---|---|---|
| **P-01** | code-budget law for finite-precision formats | B | 5 | 5 | 3 | 5 | **18** | **1 — primary** |
| **P-03** | exact (non-linearised) worst-case error + precision allocation | B | 4 | 5 | 3 | 5 | 17 | **2 — secondary** |
| **P-15** | exhaustive verification of code-space properties | A/B | 3 | 4 | 4 | 4 | 15 | **3 — red-team leg for P-01** |
| P-02 | minimal-width exact accumulator for a format family | A/B | 3 | 5 | 2 | 5 | 15 | later |
| P-16 | adversarial failure taxonomy | A | 3 | 5 | 3 | 4 | 15 | measurement leg |
| P-08 | KV-cache precision with a provable attention bound | A | 5 | 2 | 3 | 4 | 14 | needs `torch` + permission |
| P-05 | query-certified error-bounded codec | B | 4 | 4 | 2 | 4 | 14 | prior art heavy (QPET) |
| P-13 | bias of aggregates through a codec | B | 3 | 4 | 3 | 4 | 14 | merges into P-05 |
| P-06 | converse for pointwise-constrained lossy coding | B | 3 | 4 | 3 | 3 | 13 | later |
| P-10 | nearest-lattice quantisation for a task metric | B | 3 | 4 | 2 | 4 | 13 | later |
| P-07 | adaptive code with computable regret | B | 3 | 4 | 2 | 4 | 13 | later |
| P-04 | reproducible reduction with no extra state | A | 3 | 5 | 1 | 4 | 13 | likely saturated |
| P-12 | random access with certified latency | A | 3 | 4 | 3 | 3 | 13 | engineering |
| P-11 | traffic model for mixed-precision tensors | A | 3 | 4 | 3 | 3 | 13 | measurement leg |
| P-17 | service-region computation (certified cheap arithmetic) | C | 5 | 2 | 1 | 3 | 11 | high risk, Level C |
| P-18 | quantum-inspired sketching | C | 4 | 2 | 2 | 3 | 11 | high risk, Level C |
| P-14 | precision under an energy budget | B | 4 | 1 | 3 | 2 | 10 | **infeasible here** |
| P-09 | rounding mode in low-precision training | A | 3 | 2 | 1 | 4 | 10 | **likely saturated — reject** |

**Shortlist (Phase 3):** P-01 (primary), P-03 (secondary), P-15 (not a fourth project but P-01's
independent verification mechanism).

**Why P-01 first.** It is the only candidate where (a) the central object is a *theorem pair*
(necessary condition + attainable construction), (b) the whole evaluation fits this machine
(integrals over piecewise-dyadic densities and dynamic programs on small formats), and (c) the result is
*independent of BZT* while still answering the question the BZT programme actually cares about. If the
frontier says BZT's format is inside it, that is a finding; if BZT is on it, that is also a finding —
and either way the *method* survives.

---

# D. Prior-art plan (and the spot-checks already done)

## D.1 Sources, in the order I will use them

1. **arXiv API** (works here) — primary search, exact IDs, full metadata.
2. **DBLP** (`dblp.org/search/publ/api`) for venue and author verification.
3. **Crossref** (`api.crossref.org`) for DOI verification of anything cited at second hand.
4. **OpenAlex / Semantic Scholar** for citation graphs (who cites takum, posit, SZ).
5. **Standards**: IEEE 754-2019, ISO/IEC/IEEE 60559:2020, posit drafts — definitions only.
6. **Patents**: Espacenet / Google Patents keyword queries (`tapered precision arithmetic`,
   `exact dot product accumulator`) — metadata only.
7. **Code**: GitHub search for `posit`, `takum`, `Kulisch accumulator`, `exact dot product` — to match
   behaviour of existing implementations instead of re-deriving it.
8. **Theses** through OpenAlex `type:dissertation`.

## D.2 Query templates (per shortlisted problem)

- **P-01**: `"number format" AND (optimal OR "information theory")`; `tapered precision`;
  `"floating-point format" AND "error bound"`; `logarithmic quantizer`; `companding quantizer`;
  `"code density" AND quantizer`; `posit AND tapered`; `takum`; `"bit allocation" AND format`.
- **P-03**: `"mixed-precision" AND "error bound"`; `rounding error AND "linear program"`;
  `"precision allocation"`; `"significant digits" AND allocation`; `Herbie`; `FPTuner`;
  `"worst-case error" AND affine`.
- **P-15**: `"exhaustive verification" AND codec`; `SMT AND "floating-point" AND injective`;
  `"bit-vector" AND "format verification"`.

## D.3 Inclusion / exclusion

Include work that (i) defines a numeric format or coding rule, or (ii) bounds its error, or (iii)
allocates precision. Exclude vendor whitepapers without a method, blog posts, and anything whose method
cannot be identified from the abstract.

## D.4 Novelty-risk rubric (applied to each hypothesis before any experiment)

| risk | condition | action |
|---|---|---|
| **kill** | an identical statement exists | drop the claim, keep the measurement |
| **narrow** | the theorem exists, but not for finite dyadic codebooks or not for the multi-service case | restate the claim to exactly the uncovered part |
| **rename** | the difference is notation or parameters only | reject the idea as non-novel and say so |
| **clear** | the nearest work differs in the *object* being bounded | proceed |

**Rule imposed on myself:** no sentence containing "new", "novel" or "first" may appear in any output
until the search for that hypothesis is written down with ≥ 3 nearest works and a measured difference.

## D.5 Spot-checks already performed (REPORTED, arXiv API this session)

| # | query | what came back (real IDs) | effect on this plan |
|---|---|---|---|
| 1 | `all:"error-bounded lossy compression"` | `2404.02840` survey; `2412.02799` QPET (quantity-of-interest preservation); `2304.11768` TopoSZ; `2310.14133` QoM-oriented | **killed the naive framing of P-05** ("preserve queries"): demoted from primary to tier 5. Only a *tight envelope + converse* survives as a candidate |
| 2 | `abs:"posit" AND abs:"tapered precision"` | `2404.18603` "Beating Posits at Their Own Game: **Takum** Arithmetic"; `2512.10964` ternary "Tekum"; `2412.20268` bfloat16/posit/takum in solvers | **kills any claim that "log-tapered spacing is a good idea"** — takum already is that idea. The contribution must be the *finite-N law and the multi-service frontier*, not the taper |
| 3 | `abs:"mixed-precision" AND abs:"error bound" AND abs:"optimization"` | `2503.05924` "Satire: Computing Rigorous Bounds for Floating-Point Rounding Error in Mixed-Precision Loop-Level…" | **raises P-03's novelty risk to high**: rigorous mixed-precision bounds are being published. P-03 survives only if "exact over the rounding lattice with a tightness certificate" is genuinely absent |
| 4 | `all:"reproducible" AND all:"summation"` | `1802.09883` reproducible floating-point aggregation in RDBMSs | **confirms P-04 is saturated** for the general claim |
| 5 | `all:"companding" AND all:"optimal quantizer"` | `1008.1744` high-resolution scalar quantisation with Rényi entropy constraint | Panter–Dite high-resolution theory is the classical base P-01 must cite as *known*; novelty must exclude it |
| 6 | `abs:"floating-point format" AND abs:"error bound" AND abs:"optimal design"` | no hits | weak positive signal for P-01's framing — but "no hits" is **UNKNOWN**, not evidence |

What these six queries already changed: **two of my own candidate framings died before any experiment**
(P-05 naive, P-04 general). That is the mechanism working as intended, and it is why the primary is
P-01 rather than a compression paper.

---

# E. Top candidate P-01 — formalisation and five independent hypotheses

## E.1 The object, defined once

A **format** is a triple `F = (C, ρ, s)` where `C ⊂ ℝ` is the finite code set (`|C| = N ≤ 2^32`),
`ρ : ℝ → C` is a deterministic rounding rule, and `s : {0,1}^32 → C` is the code map (surjective).
`F` **serves** a requirement `ε_req : I → (0,∞)` on `I ⊆ ℝ` if `∀x ∈ I : |x − ρ(x)| ≤ ε_req(x)`.

For nearest rounding with sorted codes `c_1 < … < c_N`, let `g_F(x)` be the *guarantee function*: the
least `E` such that the format guarantees `|x − ρ(x)| ≤ E` for the cell containing `x` (equivalently,
half that cell's width — see **E.5**, which corrects a first, divergent definition). The **code budget**

```
        B(F, I)  =def  ∫_I  dx / (2 · g_F(x))
```

Note for the reader: an earlier draft of this section defined the integrand pointwise as
`|x − ρ(x)|`, which diverges at every code. **E.5** records that error, gives the correct object and
proves the identity that replaces it.

## E.2 The arithmetic that motivates everything

For a binary format with a `p`-bit significand the codes are spaced `2^{e−p+1}` inside `[2^e, 2^{e+1})`,
so `ε_ach` is constant per octave and **one octave consumes exactly `2^{p−1}` units of budget** — equal
to the number of codes that octave contains. The identity is exact, not approximate. MEASURED this
session:

```
binary32  p=24 octaves=254 codes/oct= 8388608  I_req/oct= 5814539.984  eff=0.6931  free bits/oct=0.5288
binary16  p=11 octaves= 30 codes/oct=    1024  I_req/oct=     709.783  eff=0.6931  free bits/oct=0.5288
bfloat16  p= 8 octaves=254 codes/oct=     128  I_req/oct=      88.723  eff=0.6931  free bits/oct=0.5288

binary32: pure-relative service over 254 octaves needs 1.4769e9 codes of the 4.2782e9 finite codes
          available  ->  1.534 bits of headroom in principle
```

(`finite fraction of 2^32 = 0.9961` — the exponent/NaN/Inf bookkeeping costs 0.4 % of the space.)

Two consequences, both PROVED-by-arithmetic and checkable by anyone:

1. **The `ln 2` redundancy (0.5288 bit per octave) is a property of per-octave-uniform spacing**, i.e.
   of float-style formats. A format whose spacing varies *inside* the octave recovers up to that
   fraction. This is the classical high-resolution quantisation result (Panter–Dite, Gish–Pierce)
   applied to formats — **known**; only the bookkeeping here is mine.
2. **Binary32 is not obviously optimal at 32 bits.** Spending all 4.278e9 finite codes on pure relative
   service over the same 254 octaves would permit `u ≈ 2^{-25.5}` instead of `2^{-24}` — 1.53 bits of
   relative accuracy that float32 leaves on the table because it also buys uniform fixed-point-like
   structure, exact integer alignment, and cheap hardware.

That last sentence is the research question: **what exactly does float32 buy with those 1.53 bits, what
does a tapered format buy with them instead, and is there a 32-bit format that dominates both for a
declared workload?** The immediate honest consequence: the framing predicts that takum (`2404.18603`)
is close to the attainable frontier for pure relative service, and that any claim of a *large* win over
float32 at equal width must be a claim about a *workload*, not about formats in general.

## E.3 Five materially different hypotheses

Each carries the nine fields the brief demands, and its novelty risk **after** the D.5 spot-checks.

### H1 — Budget necessity (covering law). Novelty risk: **low** (classical argument, new object)

**Statement (HYPOTHESIS, to be proved in phase 3).** For any format `F` with nearest rounding that
serves `ε_req` on an interval `I` inside `conv(C)`:  `∫_I dx / (2 ε_req(x)) ≤ N`.
**Why it might work.** `ε_ach ≤ ε_req` pointwise; with nearest rounding each code owns a cell of width
`2 ε_ach`; the cells tile `|I|`, so `B(F,I) = N` exactly for uniformly spaced formats — which the
E.2 computation confirms to the last digit for `p = 8, 11, 24`. The inequality is the contrapositive of
that tiling.
**Assumptions.** Voronoi rounding; `I ⊆ conv(C)`; `ε_req` measurable; `ε_ach > 0` a.e.
**Predicted measurable outcome.** `B(F,I) ≤ N` for every format evaluated, equality iff uniform spacing.
**Cost.** Hours.
**Failure modes.** If `ε_ach` is defined per cell instead of pointwise, the statement degenerates into an
identity and loses all content — the theorem exists only in contrapositive form.
**Closest prior art.** Classical covering/packing; high-resolution quantisation theory (`1008.1744`).
Whether the *format-level* statement is published is what phase 2 must decide.
**Fastest disproof.** Exhibit a monotone codebook with `B > N`, or a nearest-rounding format where the
identity fails — either falsifies the cell-tiling argument.

### H2 — Attainability and the dyadic staircase. Novelty risk: **medium**

**Statement (HYPOTHESIS).** (i) If `N ≥ ∫_I dx/(2 ε_req)` there is a monotone codebook serving
`ε_req`, constructively `c_k = Q^{-1}(k)` with `Q(x) = ∫_a^x dt/(2 ε_req(t))`. (ii) If codes must be
*dyadic rationals* inside the format's exponent range (a hardware necessity), the loss versus (i) is a
computable factor, minimisable by dynamic programming over the exponent/zone lattice.
**Why it might work.** (i) is the companding construction; (ii) is a rounding of a monotone map, and DP
is exact because the constraints are interval-structured.
**Predicted outcome.** For `p ≤ 8` (all 256-code monotone dyadic formats are enumerable) the DP optimum
is within `c` codes of the continuous bound; I predict `c ≤ 2` per zone.
**Failure modes.** The staircase loss may grow like the *number of zones*; at 254 octaves that could
consume the entire 1.53-bit headroom — **a genuine negative result**, to be reported as such.
**Closest prior art.** Panter–Dite companding; takum's design rationale (`2404.18603`).
**Fastest disproof.** Exhaustive enumeration of monotone 8-bit dyadic formats versus the continuous
optimum.

### H3 — The three-way service frontier (the question BZT raises). Novelty risk: **medium-high**

**Statement (HYPOTHESIS).** For a 32-bit format define the service vector `(u, Δe, M)`: relative
accuracy `u` over `Δe` octaves, and `M` = the largest integer such that all integers in `[0,M]` are
exact. The budget law then gives the necessary relation

```
        Δe · ln 2 / (2u)  +  (M + 1)/2  ≤  N
```

(the second term: each exact integer costs `ε = 1/2` of budget), and the *attainable* frontier is
computable. The claim to test: the frontier is non-trivial (no format is simultaneously at float32's
relative accuracy, float32's range, and exact to `M = 2^21`), and every shipped format has a measurable
efficiency `η = B/N`.
**Why it might work.** Both services are demands on one code budget, and the requirement function
`ε_req(x) = min(u|x|, 1/2)` is piecewise, so the inequality is additive.
**Predicted outcome (falsifiable).** `η(float32) < 1` with the excess buying its structure;
`η(posit32/es=2)`, `η(takum32)` closer to 1 for pure relative service; **A21H measurably inside the
frontier** — or on it, in which case its design is optimal for its declared zone and my prediction is
wrong. Both outcomes are publishable; only one of them is pleasant for the format's author.
**Cost.** Days; needs an independent posit32(es=2)/takum32 implementation validated against published
test vectors, otherwise the number is **UNKNOWN** and stays UNKNOWN.
**Failure modes.** Mis-modelling posit's regime interaction; comparing formats over different domains
(the classic apples-to-oranges error — the service vector must be evaluated on a *common* interval).
**Closest prior art.** Posit/takum papers, `2412.20268`, the `2404.02840` survey. Every tapered format
already claims "more accuracy per bit", so the burden is a *frontier*, not a winner.
**Fastest disproof.** Compute `(u, Δe, M)` for two formats: if the frontier inequality is violated, then
either my implementation or my theorem is wrong — and that is the first thing I will run.

### H4 — The arithmetic-closure penalty. Novelty risk: **medium**

**Statement (HYPOTHESIS).** A format closed under exact addition of `k` terms (integer/fixed-point or
block-scaled) has uniform code density on the reachable range; therefore its budget efficiency for
*relative* service over `Δe` octaves is at most `O(1/Δe)` of the tapered optimum. Hence "one format for
storage, arithmetic and exact accumulation" is impossible for `Δe > 1`, with an explicit penalty term.
**Why it might work.** Exact `k`-term sums force a common lattice; a common lattice is equal spacing;
equal spacing over many octaves is exactly the case the `ln 2` argument shows to be wasteful per octave
and catastrophic in ratio `2^{Δe}`.
**Predicted outcome.** A formula `penalty(Δe, k)`, monotone in both, that reproduces float32's measured
efficiency as a special case.
**Failure modes.** Block-scaled formats have *piecewise* uniform density, so the claim must be about
`k`-term closure at a *single* scale or it becomes false. That is the most likely place for a
counterexample — and finding one is a success, not a failure.
**Closest prior art.** Kulisch/multi-precision accumulators; reproducible summation.
**Fastest disproof.** Build a block-scaled format with exact 2-term sums and non-uniform density across
its range; if it beats the penalty bound, H4 as stated is dead.

### H5 — Ordering carries no information; only density does (discipline hypothesis)

Novelty risk: **safe**; contribution: low, deliberately so.

**Statement (PROVED, one line).** Every 32-bit monotone format is order-isomorphic to every other via a
monotone bijection of codes; therefore no format can hold an ordering *advantage*. Any reported ordering
win is a statement about one bit-assignment, i.e. a permutation artefact, not about the value set.
**Why include it.** It costs one line and permanently closes a direction that formats' own documentation
keeps re-opening ("our sort key is monotone"). It also disciplines P-01: P-01 is about `(C, ρ)` — the
values and the rounding — never about bit layout.
**Fastest disproof.** Exhibit two monotone formats whose orders are not isomorphic (impossible for finite
total orders — which is the point).

## E.4 Ranking of the five

| hyp | level | novelty risk | payoff if true | cost | verdict |
|---|---|---|---|---|---|
| **H3** | B | medium-high | decides the BZT question with mathematics | days | **primary experiment** |
| **H1** | B | low | the tool + the sanity check for H3 | hours | **run first** (it can only fail if my code is wrong) |
| **H2** | B | medium | turns the law into a constructive design algorithm | days | after H1/H3 |
| **H4** | B | medium | a sharp impossibility for "one format for everything" | days | inside H3's framework |
| **H5** | A | safe | kills a false direction | minutes | write-up only |

## E.5 Correction found while writing this plan, and the precise theorem

Writing E.1 exposed an error in my own first formulation, and it is recorded rather than hidden.

**The defect.** Defining `ε_ach(x) = |x − ρ(x)|` *pointwise* makes `∫dx/(2ε_ach)` diverge at every code
(`|x − c| → 0`), so `B` would be infinite and the "budget" meaningless. The object that works is the
**guarantee function**:

```
   g_F(x) := (the least E such that the format guarantees |x − ρ(x)| ≤ E for the cell containing x)
           = half the width of that cell
```

**Theorem 1 (code-budget conservation law — proof sketch, to be completed in phase 3).**
Let `F` be a format with nearest rounding, sorted codes `c_1 < … < c_N`, midpoints `m_i = (c_i+c_{i+1})/2`,
cells `K_1 = (−∞, m_1]`, `K_i = [m_{i-1}, m_i]`, `K_N = [m_{N-1}, ∞)`, and `g_F` as above.
Then for any interval `I ⊆ [m_1, m_{N-1}]` that is a union of cells:

```
   (1)   B(F, I) := ∫_I dx / (2 g_F(x))  =  #{ cells in I }        (identity, no inequality)
   (2)   if F serves ε_req on I then     ∫_I dx / (2 ε_req(x))  ≤  #{ cells in I }  ≤  N
```

*Proof sketch.* On a cell, `g_F` is constant `= w_i/2` where `w_i = |K_i|`; so the integral over `K_i`
is `w_i / (2 · w_i/2) = 1`. Summing gives (1). For (2), `ε_req ≥ g_F` pointwise, so the integrand is
pointwise `≤`, and monotonicity of the integral gives the first inequality; the second is `#cells ≤ N`.

**Why this is worth having, and where the content actually is.** (1) is an *identity*, so it is not
itself a discovery — it is the statement that **a format's code count is exactly the total "distortion
mass" it distributes over the line**, i.e. a conservation law. The usable statement is (2) in
contrapositive: a *requirement* whose mass `∫dx/(2ε_req)` exceeds `N` cannot be served by *any* 32-bit
format, whatever its design. Everything in H1–H4 is an instance of that one inequality with a different
`ε_req`, and the interesting question is always: **how much mass does a *shipped* format leave unused, and
what could a design do with it?**

**Terminology fixed here:** the earlier draft called `B/N` an "efficiency". With (1), `B` *is* `N`, so
the meaningful ratio is

```
   utilisation  η(F, ε_req) := ∫_I dx/(2 ε_req(x)) / N   ≤ 1
```

`η` close to 1 means the format spends its codes almost exactly on the declared requirement; `η = 0.34`
for float32 versus the pure-relative requirement (the E.2 arithmetic), i.e. two thirds of its code space
buys something other than relative accuracy on that interval.

**What remains unproved (open, labelled).** (a) H2's attainability under the *dyadic* constraint;
(b) whether `ε_req` needs a doubling condition for the `Q^{-1}` construction to stay within the exponent
range; (c) H3's additive form `Δe·ln2/(2u) + (M+1)/2 ≤ N`, which double-counts the boundary cell of the
integer region and must be sharpened by one cell. These are exactly the items phase 3 must close, and if
they cannot be closed the claim will be narrowed, not asserted.

---

# F. Experiments that could disprove the hypotheses

| id | hyp | protocol | pre-registered decision rule |
|---|---|---|---|
| **E1** | H1/Thm 1 | compute `B(F,I)` and `#{cells}` independently for float32/16, bfloat16, A21H14, posit32(es=2), takum32 on a common interval; two independent implementations | **fail if** `B ≠ #cells` beyond 1 ulp of the quadrature; if the two implementations disagree on any code, the result is **UNKNOWN**, not a result |
| **E2** | H2(i) | build `Q^{-1}` codebooks; test admissibility by brute force on ≥ 10^6 points per format | **fail if** any point violates `ε_req` |
| **E3** | H2(ii) | enumerate all monotone dyadic 8-bit codebooks under a declared zone structure; exact DP over zone boundaries | **fail if** the DP optimum is worse than the continuous bound plus the predicted staircase allowance |
| **E4** | H3 | compute `(u, Δe, M, η)` for five formats on a common domain; test inequality (2); then LP/DP-search for a dominating assignment | **fail if** (2) is violated (implementation bug) **or** no dominating assignment exists for A21H — the latter refutes my prediction and will be reported as a refutation |
| **E5** | H4 | 8-bit world: enumerate uniform-density formats closed under exact `k`-term sums (`k=2,3`); compare to the best tapered 8-bit format | **fail if** a block-scaled format beats the penalty formula |
| **E6** | H5 | all 2^32 codes of the shipped format: is the code map monotone? (my own decoder) | any observed non-monotonicity is a *bug in my decoder*; investigate, do not report as a format defect |
| **E7** | all | adversarial inputs: NaN payloads, ±0, subnormals, overflow/underflow boundaries, corrupt/truncated codes, hostile distributions | any crash or silent wrong answer stops the phase |
| **E8** | all | independent second implementation from the specification only, integer-only where possible; differential test ≥ 10^7 codes | disagreement ⇒ result downgraded to **UNKNOWN** until resolved |

**Timing protocol** (brief Phase 7): ≥ 7 independent runs, warm-up discarded, median + IQR reported, no
best-of, identical flags, every number tied to a commit hash. **No timing result will be quoted from a
different implementation than the one measured.**

---

# G. Staged plan, acceptance and failure criteria

| phase | work | acceptance criteria | failure criteria | permission |
|---|---|---|---|---|
| **0** | read-only inventory | Section A of this document | — | done |
| **1** | landscape, ranking, 5 hypotheses | Sections B–E | — | done |
| **2** | full prior-art search for P-01/P-03/P-15; novelty matrix, ≥ 3 nearest works per hypothesis | every "new" word carries a written search and a measured difference | if H1/H3 is found verbatim ⇒ **pivot** to H2(ii)/H4 or to P-03 | none (read-only) |
| **3** | formal proofs: Thm 1 complete; H3's frontier inequality sharpened; counterexample hunt | written proof, every assumption explicit, open parts labelled | an undischargeable assumption ⇒ theorem restated | none |
| **4** | reference implementation (pure Python, rational where possible) + independent second one | identical code sets and `g_F` on ≥ 10^7 sampled codes | disagreement ⇒ stop, debug | small pip installs (`mpmath`, `hypothesis`) |
| **5** | verification: property tests, exhaustive small-`p`, fuzz, E1–E7 | all pre-registered rules hold; failing seeds kept | a violated rule ⇒ back to phase 3 | none |
| **6** | evaluation: `(u, Δe, M, η)` table + raw CSV + script + environment + commit | reproducible from README alone | missing metadata ⇒ not a result | ~25–40 min CPU for a 2^32 sweep |
| **7** | red team: strongest case that P-01 is trivial, already known, or wrong | written review, decision CONTINUE / REVISE / PIVOT / REJECT | — | none |
| **8** | outputs: report, claims register, reproducer package | another researcher reproduces from the README | — | **ask** before publishing/pushing |
| **9+** | P-03, P-15; P-08 only with `torch` | — | — | **yes** for `torch` (~1 GB) |

Rough effort: phase 2 ≈ 1 session; phases 3–5 ≈ 2–4 sessions; phase 6 ≈ 1 session. Nothing needs more
than 15 GB RAM; the heaviest step is a 2^32 monotonicity sweep, which will be timed before use.

---

# H. Risks

| risk | likelihood | mitigation |
|---|---|---|
| the budget law is folklore from a 1970s quantisation paper | medium | phase 2 decides before any writing; if so the contribution narrows to the finite-dyadic and multi-service case, and I will say exactly that |
| my posit32/takum32 implementation is subtly wrong ⇒ wrong `η` | **high** | two independent implementations + published test vectors; otherwise the number stays **UNKNOWN** |
| the frontier is loose: the integral bound is not attainable with dyadic codes | medium | H2(ii) measures the staircase loss; a large loss is a **negative result** and will be reported as one |
| the 1.53-bit headroom evaporates once structure is required | medium-high | that *is* the finding; it would explain why A21H/takum gains are zone-limited |
| scope creep back into benchmarking BZT | high | P-01's evaluation set is *formats*, not repositories; BZT data is excluded unless independently regenerated |
| over-claiming in prose | continuous | evidence labels on every sentence; the D.4 word-ban until the search is written |

---

# I. What I will not claim

1. No "new format", "novel algorithm" or "first" claim before phase 2 is written and reviewed.
2. No quantum algorithm, no quantum advantage, no quantum-inspired framing presented as quantum.
3. No hardware or energy result: no GPU here, RAPL availability unverified ⇒ **UNKNOWN**.
4. No use of the BZT repositories' published CSV numbers as evidence.
5. No `PROVED` label without a written proof next to it.

---

# J. Immediate next action, and four questions for you

1. **Await approval of this plan** — the brief requires it before code.
2. Then phase 2 exactly as specified: prior-art search for H1/H2/H3 with verified identifiers and a
   written novelty matrix. **No experiment before that.**
3. The two engineering defects already scoped in the BZT programme (`F-A13` exhaustive driver on the
   shipped format, `F-A14` numpy-free import) stay queued and untouched: they are maintenance, not
   research, and the brief forbids repository modification in this phase.

**Open questions** (answer any; silence accepts my default):
1. Primary problem P-01 as chosen? [default: yes]
2. May I `pip install` `mpmath`, `hypothesis`, `z3` into a dedicated venv for proof and verification?
   [default: yes, small packages only]
3. May I spend 25–40 minutes of CPU on exhaustive 2^32 sweeps in phase 5? [default: yes]
4. Should P-01's verdict on A21H be published even if it is negative for the format? [default: yes — a
   negative result is a result]

---

# K. Status update — Phase 2 executed, PIVOT decision (2026-12-31)

This section supersedes §E.4's ranking where the two disagree. Full detail:
`PHASE2_3_REPORT.md`; raw literature hits: `phase2/arxiv_hits.json`; exact computation:
`phase3/exactness.py` + `exactness.json`.

**Phase 2 outcome (REPORTED, abstracts read):** the P-01 framing is pre-empted by
`arXiv:2605.07662` (suboptimality gap for product-structured codes, 2026-05),
`arXiv:2607.09775` (WINT analytical (m,e) trade-offs, 2026-07), `arXiv:2404.18603` (takum,
formally proved, 2024) and the 2026 UBC thesis *Supernormals* (DOI `10.14288/1.0452063`,
precision↔range trades parameterised). The optimal-density part is `arXiv:2603.19559` plus the
classical Panter–Dite line. **Therefore no novelty is claimed for the code-budget framing.**

**Phase 3 outcome:** the additive three-way law of §E.3-H3 is **REFUTED** — my own exact
computation shows `u·M = 1` for IEEE-style formats (`1/(2uM) = 0.5` on every row), so exact
integers are already inside the relative service's mass and the `(M+1)/2` term double-counts
them. A toy format whose `M` is limited by range (`emax=3`, `1/(2uM)=1.067`) is the
counterexample that fixes the hypotheses needed. What survives is the Proposition "exactness
beyond `1/u` redistributes codes rather than extending service", plus the measured table
`η(binary32, pure relative) = 0.3452` (1.534 bits of headroom) — MEASURED with exact rational
arithmetic.

**Decision: PIVOT.** New primary candidate = **H4, the arithmetic-closure penalty** (no direct
hit in 26 queries; provable; falsifiable on 8-bit worlds in one session). P-01 is demoted to a
measurement deliverable. The five hypotheses of §E.3 are re-scored:

| hyp | previous | now | reason |
|---|---|---|---|
| H1 | tool, run first | **tool only** — no claim | covering argument is classical |
| H2(i) | medium | **killed** | companding/Panter–Dite; `2603.19559` |
| H2(ii) | medium | **narrow lemma** — keep | dyadic staircase in 1-D not found |
| H3 | primary | **refuted, replaced by the Proposition** | `u·M = 1`, additive form false |
| **H4** | medium | **new primary** | no direct hit; cheap to test |
| H5 | discipline | unchanged (trivial) | — |

**Gates that stay closed:** no "new/novel/first" wording anywhere until H4's own search is
written; posit32/takum32/A21H14 cells in any table stay **UNKNOWN** until an implementation is
validated against `takum-arithmetic/libtakum` and the A21H spec respectively.

---

# L. Status update — Phase 5 executed (P-15), 2026-12-31

**Search (38 arXiv queries total):** SMT floating-point verification is established (`2004.12699`,
`2101.08733`, `1603.09290`), formally verified FP types exist (`2607.23715`), OddDot `2612.14038`
verifies dot products. **No hit** for whole-code-space codec verification by zone quotient —
`UNKNOWN`, no novelty claimed.

**Deliverable:** `PHASE5_RESULTS.md`, `phase5/h32.py`, `phase5/verify.py` (z3 5.5.0).
H32 — a hull format written from scratch — is verified: key bijective (z3), key order = magnitude
order (z3), fields partition the word (z3), RING/BODY strictly increasing with a gap-free 128
boundary (hand proofs L1–L3), two independent decoders agree on 200 010 codes.

**Two findings:**

1. **F1 — a class bit costs 25 % of the code space.** A 2-bit class field gives each class 2²⁹ codes
   per sign = 2³⁰ total = exactly 25 % of 2³². H32 reaches 36.13 % of its codes; 63.87 % is
   unreachable. One exponent bit doubles range and one fraction bit doubles precision, but a class bit
   buys a new *kind* of number at half the codes. Any hull design (A21H/A22/A23) must justify that in
   workload terms.
2. **F2 — monotonicity forces the class assignment.** With `BODY=00 < RING=01` the codec is
   non-monotone, with 8 concrete counterexamples (code `1F800000`, value 9.2e18, sorts below code
   `20400000`, value 1.0). The order-consistent assignment is `RING=00 < BODY=01`. The BZT concept
   sketch uses the natural order, so this is a concrete, checkable warning derived without touching
   its code.

**Limits stated in the report:** H32 is my format, not BZT's; hand lemmas are paper proofs checked by
sampling, not by a proof assistant; arithmetic is not implemented and therefore not verified.

**Phase status:** 0 ✔ · 1 ✔ · 2 ✔ · 3 ✔ (one law refuted by my own arithmetic) · 4 ✔ (exact
8-bit measurements) · 5 ✔ (verification artifact + 2 findings). Phase 6+ (paper, publication) needs a
decision, because **no novelty claim survived** and the honest outputs are a technical report with
negative results, plus this verification artifact.
