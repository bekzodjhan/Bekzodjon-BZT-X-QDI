# Changelog — discovery programme

## 1.0 — 2026-12-31
- `REPORT.md`: consolidated technical report (abstract, related work, Theorem 1, results, 4 negative
  results, 9 self-caught errors, claims register, limitations, reproduction).
- `phase5/verify2.py`: exhaustive exponent-lattice proof of L1–L3 (185 pairs, exact Fractions),
  rounding operator with nearestness + bound checks, arithmetic-closure measurement
  (RING 100.00 %, BODY 0.05 %).
- `PHASE5_RESULTS.md`: H32 verification, findings F1 (class bit = 25 % of code space) and F2
  (monotonicity forces the class assignment).
- `phase5/h32.py`, `phase5/verify.py`: codec + z3 proofs V1–V8.
- `PHASE4_RESULTS.md`, `phase3/eightbit.py`, `phase3/convergence.json`: exact 8-bit experiment
  (structure cost 0.4658 → 0.5288 bits, staircase ≤ 0.027 bits, greedy = DP).
- `PHASE2_3_REPORT.md`, `phase3/exactness.py`: prior-art verdicts (4 works pre-empt the framing) and
  the refutation of the additive three-way law (`u·M = 1`).
- `RESEARCH_PLAN.md` v0.1 + §K/§L status updates: 18 problems ranked, 5 hypotheses, 38 searches.

## 1.1 — 2026-12-31 (WP-1…WP-4)
- `PLAN_REMAINING.md`: professional plan for the open work (7 WPs, gate rules, risk register).
- `phase5/verify3.py`: **WP-1** — L1–L3 proved by SMT over the full exponent range (exact integer
  encoding, 200-bit bit-vector). No paper step left.
- **WP-2** — `libtakum` built and used as an oracle over all 2³¹ positive takum32 codes: 510 octaves,
  `u = 2⁻²¹` global / `2⁻²⁸` on [1,2), `M = 2²⁴`, `u·M = 8`, 100.00 % of codes finite. First
  externally validated row of the service-vector table.
- **W-04 metric correction**: global `u` penalises tapered formats by construction ⇒ per-octave
  reporting required. binary32's 1.53-bit headroom is unaffected.
- `phase5/mul.py` + `round_h32` moved into `h32.py`: **WP-3** — H32 multiplication correctly rounded
  (20 000 pairs), monotone (20 000 triples), edge-safe.
- **WP-4** — Google Patents: 3 queries, 238 hits, no blocking patent (`JP7967530B2`, `US8874794B2`
  closest). Espacenet 403, PatentsView blocked ⇒ gap narrowed, not closed.
- `REPORT.md` v1.1 addendum; `PHASE6_RESULTS.md` with the W-01…W-06 claims register.

## 1.2 — 2026-12-31 (WP-7)
- `phase7/a21h14.py`: **independent** A21H v1.4 decoder written only from `docs/FORMAT_SPEC.md`.
- Validation: **16/16** golden vectors (`spec/golden_vectors.csv`), **0/200 000** mismatches against
  the repository's own decoder (`core/registry.py`).
- `phase7/measure_a21h.py`: worst relative half-gap **2⁻¹⁸·⁵⁸**, near-integer **2⁻⁵⁰**, 276 octaves,
  `M = 2²²`, `u·M = 10.7`, 74.90 % finite codes, headroom 6.42 bits. Hull ring monotone over all 2²²
  codes, gaps `2⁻⁴⁹ … 2⁻¹⁷`.
- `PHASE7_RESULTS.md`; `REPORT.md` v1.2 addendum; `PLAN_REMAINING.md` WP-7 marked done.
- **Interpreter note**: `phase5/verify*.py` need `z3` (`.venv-proof`); everything else runs on the
  baseline venv. Verified: 7/7 scripts pass with the documented interpreter.

## 1.3 — 2026-12-31 (Phase 8, direction "compression", signed Bekzodjhon)
- `phase8/PROTOCOL.md`: common measurement protocol (determinism, exact instrument, equal conditions,
  guarantee verified on every value, both directions reported, environment recorded).
- `phase8/compress_bench.py`: deterministic error-bounded compression benchmark, eps = 2^-8, N = 200000,
  seed 20261231, identical lzma for all arms.
- Result: budget-optimal 1.5445 B/value (0 violations), float-like p=7 1.8469, bfloat16 1.7034 but
  56 383 violations, float32 3.6902, fixed-point 4.4383. Bit accounting: 0.5288 bits/octave exactly.
- Error #11: negative varint input -> k >>= 7 loops at -1 -> unbounded buffer -> OOM -> process kill.
  Fixed with zigzag + explicit guard. Found by bisection, not guesswork.
- Discipline error: float-like arm was run at p=8 (2^-9, twice as precise as the 2^-8 bound) - corrected
  to p=7 before reporting; the unfair run is recorded, not quoted.
- `PHASE8_RESULTS.md`: results + direction roadmap with feasibility gates (quantum and new physics
  explicitly NOT claimed).

## 1.4 — 2026-12-31 (Phase 9, algebra + spatial, signed Bekzodjhon)
- `phase9/algebra.py`: exact determinant by Fraction Gauss / Bareiss / modular+CRT, n = 6..40, seed
  20261231. All three agree exactly. **Bareiss fastest at every size** (0.0070 s at n=40 vs 0.0483
  Fraction, 0.0460 modular). My modular/CRT hypothesis lost -> reported as a negative result.
- `phase9/geometry.py`: exact orient2d vs naive double, 100 000 triples per family per scale.
  **Float wrong on 18.52 / 19.26 / 19.37 %** of near-degenerate triples at scales 1 / 1e6 / 1e15;
  exact 0/600 000. Cost 55-70x. Does **not** beat Shewchuk's adaptive predicates -> stated.
- `PHASE9_RESULTS.md`: results, direction scoreboard, claims register G-01..G-06.
- Determinism check corrected (error #12): hashing timings is not a determinism test. Decision-only
  hashes are identical across runs; determinants listed in PHASE9_RESULTS.md section E.

## 1.5 — 2026-12-31 (Phase 10, compression deepened, signed Bekzodjhon)
- `phase10_sweep.py`: eps = 2^-4..2^-12 x 5 data classes x 4 arms, N=50k, 0 bound violations in 50 cells.
- `phase10b_hybrid.py`: fine eps grid + per-block hybrid.
- Findings: fixed-width saving 0 bits at every power-of-two eps, but 1 bit on 61.00% of the eps band
  (mean 0.610 vs theory 0.5288). Log codebook wins **23/25** cells; loses only at eps=2^-12 on Pareto
  and uniform. float32 costs 3.31-3.96 B/value where log needs 0.120-2.369 (30x on smooth data).
- **Hybrid idea REFUTED**: 0/25 wins, 0.001-0.044 B/value worse than the fixed choice. Reported as a
  failed improvement with its diagnosis (block flags + lost continuity + preset mismatch).
- `PHASE10_RESULTS.md`: D-01..D-07 claims register + the four-rule recommendation.
