# Phase 2 + Phase 3 report — prior art, verdicts, and what survives

**Date** 2026-12-31 · **Author** AI research agent (OpenHands) on behalf of bekzodjhan
**Status** Phase 2 complete (arXiv, OpenAlex, GitHub APIs; DBLP blocked). Phase 3 partial —
two theorems stated, one proved, one *reduced to an identity by my own cross-check*.
**Nothing was published; no repository was modified.**

---

## 0. The headline, before any detail

The primary candidate **P-01 ("code-budget law for finite-precision formats") is substantially
pre-empted**. Four independent 2024–2026 works already occupy its parts:

| claim I proposed | what already exists | verdict |
|---|---|---|
| finite alphabet → coverage → **quantified suboptimality gap** | `arXiv:2605.07662` *Direction-Preserving Number Representations* (Zadeh & Constantinides, 2026-05) builds exactly this geometric framework for product-structured codes | **KNOWN — drop the framing** |
| format design as **(m, e) allocation with analytical error** | `arXiv:2607.09775` *WINT* (2026-07) gives a complete analytical MRE framework over user-selectable (m,e) configurations | **KNOWN — drop** |
| **tapered spacing is the efficient choice** | `arXiv:2404.18603` takum (Hunhold, 2024, "formally proves"), `arXiv:2512.10964` tekum, plus a 2026 UBC thesis *Supernormals* (DOI `10.14288/1.0452063`) that explicitly *parameterises trading precision for range in regions of the encoding space* | **KNOWN — drop** |
| **optimal quantiser density, closed form** | `arXiv:2603.19559` (Ang, Kim, Pilanci, 2026-03) closed-form optimal density for matmul; `1010.4248` high-resolution theory with Orlicz distortion; 2026 *Unbiased Hadamard Companding Quantization: Exact Minimax Theory* | **KNOWN — drop** |
| **conservation identity** `B(F,I) = #cells` | classical covering argument (Panter–Dite lineage) | **bookkeeping, not a contribution** |

What is left, stated without inflation:

1. **A measurement contribution**: a *frontier-normalised* service vector `(u, Δe, M, η)` for shipped
   formats, which the literature compares **pairwise or per-family**, not against a common law. Small,
   but real, and it produces exactly the kind of number the BZT programme needs.
2. **One identity that is genuinely informative but not new mathematics**: for every IEEE-style binary
   format, `u · M = 1` — the *relative precision and the integer-exact range are the same p bits*.
   This is what kills the hope that a format can be exact on large integers "for free".
3. **A negative result about the BZT family** that follows from (2) and needs no benchmark: near-integer
   exactness beyond `1/u` must be bought with codes taken from the relative service. Whether that is
   *worth* it is a workload question, and the literature (Supernormals, WINT) already treats it as such.

**Research decision (brief §Phase 9): PIVOT the primary.** Details in §5.

---

## 1. Search record (reproducible)

Everything below came from live API calls in this session. Scripts and raw output are in
`discovery/phase2/`: `search_arxiv.py`, `search2.py`, `arxiv_hits.json`, `abstracts.json`.

| engine | status | notes |
|---|---|---|
| arXiv API | **worked** | 26 query strings, ~180 hits, saved to `arxiv_hits.json` |
| OpenAlex | **worked** | 4 cross-checks (`count` values 337–25207), used to find non-arXiv items (theses) |
| GitHub API | **worked** | `takum-arithmetic/libtakum` found — a *reference implementation* for later validation |
| DBLP | **blocked** (HTTP 202, empty body) | venue verification missing ⇒ marked **UNKNOWN** |
| Crossref / patents (Espacenet) | **not attempted** | no API key path from this sandbox; **UNKNOWN**, not "no hits" |

**Honest gap:** patents and standards bodies were **not** searched. Any later novelty wording must
say so, and the search must be completed before submission anywhere.

---

## 2. Novelty matrix — nearest work per hypothesis

| hyp | nearest work (verified ID / DOI) | mechanism overlap | difference I can still claim | risk |
|---|---|---|---|---|
| **H1** budget necessity | classical covering; Panter–Dite high-resolution quantisation (`1008.1744`, `1010.4248`) | covering/mass argument over a code set | only the *statement for formats as a diagnostic tool* | **kill as a claim**; keep as a tool |
| **H2(i)** attainability by companding | `1008.1744`, `2603.19559` (closed-form densities), 2026 Hadamard companding (exact minimax) | `Q^{-1}` codebook construction is textbook | nothing new | **kill** |
| **H2(ii)** dyadic staircase loss | `2605.07662` quantifies a suboptimality gap for *product-structured* codes | same *style* of result, different object (directions in ℝ^d vs the real line) | in 1-D with dyadic codes the gap may be provably zero or exactly computable — **not found** | **narrow — survives as a lemma** |
| **H3** three-way frontier `(u, Δe, M)` | WINT `2607.09775` ((m,e) analytics); *Supernormals* `10.14288/1.0452063` (precision↔range trades); takum `2404.18603` | design-space analytics | a *law/impossibility* rather than a family analysis; and the exactness term | **narrow, and my own theorem collapsed (§3)** |
| **H4** arithmetic-closure penalty | Kulisch/accumulator literature; `1605.05436` parallel summation | exact sums force a lattice | the *penalty expressed in code-budget bits* | **not found — the strongest survivor** |
| **H5** ordering is free | trivial | — | nothing; it is a discipline note | trivial, keep as a note |

---

## 3. Phase 3: the theorem that died, and the one that held

### 3.1 What I set out to prove (H3)

> For a 32-bit format: `Δe·ln2/(2u) + (M+1)/2 ≤ N` — relative accuracy, octave coverage and
> integer exactness are three draws on one code budget.

### 3.2 What the computation showed

`discovery/phase3/exactness.py` computes `(u, Δe, M, N, η)` with **integers and Fractions only**
(no floating point in the measurement path), and it computes `M` by **two independent code paths**
(exhaustive enumeration of the code set, and a closed form) with an assertion that they agree.

| format | p | octaves | N (finite codes) | u | M (exact integers) | η | headroom (bits) | `1/(2uM)` | paths agree |
|---|---|---|---|---|---|---|---|---|---|
| b8-p4 (toy, emax=3) | 4 | 6 | 111 | 2⁻⁴ | 15 | 0.2997 | 1.738 | 0.533 | ✓ |
| b8-p5 (toy, emax=3) | 5 | 6 | 223 | 2⁻⁵ | 15 | 0.2984 | 1.745 | **1.067** | ✓ |
| fp8-e4m3 | 4 | 14 | 239 | 2⁻⁴ | 16 | 0.3248 | 1.622 | 0.500 | ✓ |
| fp8-e5m2 | 3 | 30 | 247 | 2⁻³ | 8 | 0.3368 | 1.570 | 0.500 | ✓ |
| bfloat16 | 8 | 254 | 65 279 | 2⁻⁸ | 256 | 0.3452 | 1.534 | 0.500 | ✓ |
| binary16 | 11 | 30 | 63 487 | 2⁻¹¹ | 2048 | 0.3354 | 1.576 | 0.500 | ✓ |
| **binary32** | 24 | 254 | **4 278 190 079** | 2⁻²⁴ | **16 777 216** | **0.3452** | **1.534** | 0.500 | closed form only¹ |

¹ The enumeration path stops at `p = 11` (4.3 × 10⁹ lookups exceed this session's budget) — stated,
not hidden. `M = 2²⁴` for binary32 is the standard fact that all integers up to 2²⁴ are representable.

**The theorem I wanted is false, and the table is why.** `1/(2uM) = 0.5` for every well-formed format
means `u·M = 1` **exactly**: the exact-integer range and the relative precision are the *same* `p` bits.
So there is no separate "exactness budget" to trade against relative accuracy — it is the same budget.
My additive form `Δe·ln2/(2u) + (M+1)/2 ≤ N` **double-counts** the integers: they are already inside
the relative service's mass, as I suspected in `RESEARCH_PLAN.md` §E.5(c) but had not verified.

The toy row with `emax = 3` makes the boundary explicit: there `M` is limited by *range*
(`max finite = 15.5`), not by precision, and `1/(2uM) = 1.067 > 1` — i.e. the coupling statement needs
the hypothesis "the exponent range is not the binding constraint". Without it the inequality is false.
**That counterexample is now part of the record.**

**What survives from H3** is a much smaller and fully defensible statement:

> **Proposition (exactness is not free beyond `1/u`).** For any format, integers exactly representable
> up to `M` require the spacing at `M` to be exactly 1, hence a cell half-width of `1/2`, hence
> `u ≥ 1/(2M)`. For IEEE-style binary formats the bound is attained with a factor 2 of slack:
> `u·M = 1`. Therefore a format claiming exactness to `M ≫ 1/u` (the "near-integer hull" strategy of the
> BZT family) is **not extending** the exactness service — it is **redistributing** codes from the
> relative service to specific neighbourhoods of integers.

That is a correct, useful, and *small* result. It also explains, without any benchmark, why the BZT
audit measured the hull's advantage as zone-limited and paid for elsewhere.

### 3.3 The measured headroom, and what it means for any 32-bit design

`η = 0.3452` for binary32 against the pure-relative requirement over 254 octaves means the format spends
**34.5 % of its code budget** satisfying "relative error ≤ 2⁻²⁴" and the other 65.5 % on everything else
(octave-top over-service, exact integers, subnormals, ±0, ±∞/NaN). Equivalently
**1.534 bits** of relative accuracy are theoretically available to a design that serves *only* relative
error. This is the quantitative ceiling on *any* tapered format's "more accuracy per bit" claim at
32 bits — and it is close to what takum/posit actually deliver, which is consistent with the literature
rather than a discovery of mine.

---

## 4. Two of my own errors, caught by the cross-check (kept in the record)

| # | error | how it was caught | fix |
|---|---|---|---|
| 1 | `M` not clamped by the maximum finite value ⇒ toy formats reported `M = 16, 32` where the true answers are `15` | assertion that enumeration and closed form agree | clamp with `max_finite` |
| 2 | `N` was the positive-only code count ⇒ `η` inflated by 2× (`0.693` instead of `0.345`) | recomputing the budget mass by hand | full finite count `2·(oct+1)·2^(p−1) − 1` |

Both were found *before* any number was reported upward. This is the mechanism the brief demands
(cross-implementation, adversarial self-check); it is also why I do not trust single-path numbers.

---

## 5. Decision: **PIVOT the primary** (brief §Phase 9)

| option | evidence | choice |
|---|---|---|
| CONTINUE P-01 as "a new law" | four 2024–2026 works cover the framing; my own additive law is false | **rejected** |
| REVISE P-01 to a measurement contribution | holds, but small; risk of being "yet another format-comparison table" | **keep as a secondary deliverable** |
| **PIVOT to H4 (arithmetic-closure penalty)** | the one hypothesis with **no** direct hit in 26 queries; provable; cheap to test | **new primary candidate** |
| PIVOT to P-08 (KV-cache bound) | high impact, but not yet searched and needs `torch` | hold until searched |
| PIVOT to P-03 (exact precision allocation) | `2503.05924` (Satire) is close | needs its abstract read first |

**Proposed next step (needs your go-ahead, no compute cost):**
1. Search H4 properly (`exact accumulation`, `reproducible reduction`, `Kulisch`, `block-scaled
   exactness`, plus patents) — 1 session.
2. If clean: formalise the penalty theorem and test it on 8-bit worlds where all formats are
   enumerable (E5 in the plan) — provable and *falsifiable in one afternoon*.
3. Publish the service-vector table (binary32/16, bfloat16, fp8-e4m3/e5m2 measured exactly; posit32,
   takum32, A21H14 pending, needing reference implementations — `libtakum` exists, so this is feasible
   but is its own session, and until validated those cells stay **UNKNOWN**).

---

## 6. Claims register for this report

| id | claim | status |
|---|---|---|
| R-01 | P-01's framing is pre-empted by `2605.07662`, `2607.09775`, `2404.18603`, `10.14288/1.0452063`, `2603.19559` | **REPORTED** (abstracts read; full texts not) |
| R-02 | `B(F,I) = #cells` for nearest rounding | **PROVED** (one-line tiling; see plan §E.5) |
| R-03 | `u·M = 1` for IEEE-style binary formats whose range is not binding | **PROVED-by-computation** for p ≤ 11 exhaustively, closed form for p = 24; **TESTED** by cross-path agreement |
| R-04 | `η(binary32, pure relative) = 0.3452`, headroom 1.534 bits | **MEASURED** (exact rational arithmetic, `exactness.json`) |
| R-05 | my additive three-way law `Δe·ln2/(2u)+(M+1)/2 ≤ N` | **REFUTED** by my own double-counting argument |
| R-06 | exactness beyond `1/u` redistributes codes rather than extending service | **PROVED** (Proposition §3.2), *interpretation* is **HYPOTHESIS** until measured on A21H |
| R-07 | DBLP / patent search | **UNKNOWN — not performed** |
