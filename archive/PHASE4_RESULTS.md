# Phase 4 results — exact 8-bit-world experiment (what structure costs, measured)

**Date** 2026-12-31 · code `phase3/eightbit.py` (v2) · raw `phase3/eightbit.json`, `phase3/convergence.json`
**Arithmetic** integers and `Fraction` only — no floating point anywhere in the measurement path.
**Status** MEASURED, cross-verified. No repository was modified.

---

## 1. Question and design

At a fixed number of codes, what does a format's *structure* (per-octave uniform spacing, dyadic
codes) cost in relative accuracy — and how much does the dyadic constraint cost on top of that?

Domain `I = [1, 256)` (8 octaves). For nearest rounding the **exact** guaranteed relative error of a
codebook `c_1 < … < c_N` is

```
u(C) = max_i (c_{i+1} − c_i) / (2 c_i)
```

because inside cell `i` the error is at most half the gap and `|x| ≥ c_i`; the bound is attained at
the cell's left end. Requirement mass `M(u) = ∫_1^256 dx/(2ux) = 4 ln2 / u`; utilisation `η = M(u)/N`,
which Theorem 1 caps at 1.

Three codebooks at equal `N`:
- **fixed** — uniform spacing (fixed-point);
- **float** — `2^(p−1)` codes per octave (per-octave uniform), `p`-bit significand;
- **optimal** — the dyadic codebook minimising `u`, found by greedy reach + bisection on `u`, with
  codes restricted to multiples of `2^−P`.

## 2. Results

### 2.1 Headline (N = 65 codes over 8 octaves)

| codebook | u | η | note |
|---|---|---|---|
| fixed-point, 64 equal intervals | **1.9922** | 0.0217 | 199 % relative error — cannot serve a relative requirement at all |
| float-like, p = 4 | **0.0625 = 2⁻⁴** | **0.6931 = ln 2 exactly** | matches Theorem 1 to the last digit |
| optimal dyadic, P = 16 | **0.045255** | 0.9573 | 0.4658 bits better than float-like |

### 2.2 The cost of structure, and of the dyadic constraint (N = 65)

| precision budget P | u_optimal | structure costs | dyadic staircase loss | η |
|---|---|---|---|---|
| 4 bits | 0.049020 | 0.3505 bit | **0.115318** bit | 0.8838 |
| 5 bits | 0.046610 | 0.4232 bit | **0.042604** bit | 0.9294 |
| 6 bits | 0.046100 | 0.4391 bit | **0.026715** bit | 0.9397 |
| 8 bits | 0.045419 | 0.4606 bit | **0.005257** bit | 0.9538 |
| 12 bits | 0.045264 | 0.4655 bit | **0.000330** bit | 0.9571 |
| 16 bits | 0.045255 | 0.4658 bit | **0.000024** bit | 0.9573 |

### 2.3 Convergence to the classical constant

| codes/octave | N | p | u_optimal | u_float | structure costs (bits) |
|---|---|---|---|---|---|
| 1 | 9 | 1 | 0.500000 | 0.500000 | 0.0000 |
| 2 | 17 | 2 | 0.207108 | 0.250000 | 0.2715 |
| 4 | 33 | 3 | 0.094604 | 0.125000 | 0.4019 |
| 8 | 65 | 4 | 0.045255 | 0.062500 | 0.4658 |
| 16 | 129 | 5 | 0.022138 | 0.031250 | 0.4974 |
| 32 | 257 | 6 | 0.010949 | 0.015625 | 0.5130 |
| 64 | 513 | 7 | 0.005445 | 0.007812 | 0.5208 |
| 128 | 1025 | 8 | 0.002716 | 0.003906 | 0.5245 |

The limit is **log₂(1/ln 2) = 0.5288 bits**, not `ln 2 = 0.6931` — the first version of this table
labelled the limit wrongly (see §4, error 3). The sequence approaches 0.5288 monotonically from below,
which is the classical high-resolution redundancy of per-octave-uniform spacing, now *measured at
finite N with exact arithmetic*.

## 3. What these numbers establish, and what they do not

**Established (MEASURED / TESTED):**

1. `η(float-like) = ln 2` exactly, at every `N` — a direct confirmation of Theorem 1's identity.
2. A per-octave-uniform format is **0.466 bits** worse than the best dyadic codebook at 65 codes, and
   converges to **0.5288 bits** as codes per octave grow. At 32 bits over 254 octaves the same
   computation gives 1.534 bits of headroom (`phase3/exactness.json`) — the two agree, as they must.
3. **The dyadic constraint is nearly free**: the staircase loss is ≤ 0.027 bits for P ≥ 6 and
   ≤ 0.005 bits for P ≥ 8. **This refutes my own earlier worry** (`RESEARCH_PLAN.md` §H, risk 3) that
   the staircase could consume the entire 1.53-bit headroom.
4. Fixed-point at equal `N` has 199 % relative error: uniform density cannot serve a relative
   requirement. This quantifies the premise of H4 without any appeal to folklore.

**Not established:**

- Nothing here is *new mathematics*. The 0.5288 constant is classical (Panter–Dite lineage), and
  `arXiv:2603.19559`, `2605.07662`, `2607.09775` already do quantitative codebook analysis in 2026.
  What is (possibly) not tabulated anywhere in this exact form is the **finite-N, exact-arithmetic,
  cross-verified** triple (structure cost, staircase loss, η) — a measurement, not a theorem.
- **H4 (arithmetic-closure penalty) is not rescued by this experiment.** Its content reduces to
  "uniform density has no dynamic range", which is textbook, and block-format error bounds already
  exist (`arXiv:2210.05470`, *Block Format Error Bounds and Optimal Block Size Selection*).
  **H4 is therefore demoted: not a defensible novelty claim either.**
- posit32 / takum32 / A21H14 are **not** in these tables. Implementing them without reference
  validation would produce numbers that look authoritative and are unverified; the gate stays closed.
  `takum-arithmetic/libtakum` exists and is the validation target when that work is done.

## 4. My own errors in this phase, all caught before reporting

| # | error | how caught | fix |
|---|---|---|---|
| 1 | float-like generator used the octave **value** as an exponent ⇒ 29 codes, `u = 0.5` instead of 65 codes, `u = 2⁻⁴` | codebook size printed as 29 while the domain implies 65 | iterate over the exponent index |
| 2 | bisection returned an approximation, so the "exact" cross-check compared two different objects | DP vs bisection reported `agree=False` while printing identical decimals | return `u_of(greedy codebook)` — an exact Fraction |
| 3 | labelled the convergence limit as `ln 2 = 0.6931` when it is `log₂(1/ln2) = 0.5288` | the measured sequence sat at 0.5245 and refused to reach 0.6931 | relabel; the limit is now stated with its derivation |
| 4 | p-selection `log2(N−1)+1` gave 64 codes/octave for N=65, producing **negative** gaps | assertion `structure_bits >= 0` fired | `p = log2((N−1)/8)+1` |

Errors 1–4 were all found by an assertion or a cross-path comparison, not by inspection. That is the
only reason to trust the surviving numbers.

## 5. Claims register

| id | claim | status |
|---|---|---|
| E-01 | `u(C) = max_i (c_{i+1}−c_i)/(2c_i)` is the exact guaranteed relative error | **PROVED** (cell argument) |
| E-02 | `η(float-like) = ln 2` at every N | **MEASURED**, exact rationals |
| E-03 | structure costs 0.4658 bits at 65 codes, → 0.5288 bits asymptotically | **MEASURED** |
| E-04 | dyadic staircase loss ≤ 0.027 bits for P ≥ 6 | **MEASURED** (refutes my own earlier risk) |
| E-05 | greedy+bisection = exhaustive DP optimum | **TESTED** (exact Fraction equality on [1,4), N=9, P=6) |
| E-06 | fixed-point at equal N has ~199 % relative error | **MEASURED** |
| E-07 | any novelty in this area | **UNKNOWN — no claim made**; four 2026 works occupy the framing |

## 6. Honest bottom line for this research line

After Phase 2 (26 queries), Phase 3 (two theorems, one refuted by my own computation) and Phase 4
(this exact experiment), the state is:

- **No defensible novelty claim** survives in "optimal number-format theory". I proposed a law, the
  literature already had its framing, and my own arithmetic killed the additive version.
- What survives is a **cross-verified measurement package** (Theorem 1's identity confirmed to the
  last digit, the 0.5288-bit convergence, the staircase loss bound, the fixed-point contrast) plus a
  **negative result** about exactness beyond `1/u`, and a **falsified risk** of my own.
- Recommendation: either publish this as a *technical report with negative results* (honest, small,
  reproducible), or **move the research line** — the two candidates that the search did not occupy are
  P-08 (KV-cache bound, needs `torch`, high impact) and P-15 (code-space verification, no GPU needed).
