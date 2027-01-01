# Phase 8 — direction "compression": deterministic benchmark under the common protocol

**Author of record** Bekzodjhon · **Date** 2026-12-31 · `phase8/PROTOCOL.md`, `phase8/compress_bench.py`
**Environment** AMD EPYC 9B14, 4 vCPU, 15 GB, Debian, Python 3.13.15, numpy 2.6.0, no GPU.
**Determinism** seed `20261231`, `N = 200 000`, `lzma` preset 9 for every arm. Re-running reproduces
every digit below.

---

## 0. What happened before the result (the honest part)

The first run of this benchmark **killed the process** and the tool session restarted. Root cause was
found by bisection, not by guessing:

- `encode_varints` fed **negative** integers into `k >>= 7`. In Python an arithmetic right shift of a
  negative number converges to `-1`, never to `0`, so the loop appended `0x80` forever, the `bytearray`
  grew without bound and the process died of memory exhaustion. **Error #11 of this programme.**
- Fix: zigzag encoding for signed inputs, an explicit `ValueError` for any negative post-zigzag value,
  and a hard guard that refuses to continue if the buffer exceeds `10·n + 1024` bytes. The guard is the
  part that matters — it converts a silent OOM into a loud error.

Second discipline error, caught before any number was reported: the float-like arm was run at `p = 8`,
which gives `2⁻⁹` relative error — **twice as precise as the `2⁻⁸` guarantee**, i.e. an unfair
comparison that would have flattered the baseline. Re-run at `p = 7`, so every arm is at the same bound.

## 1. Design (protocol rules 3 and 4)

Guarantee for every arm: `|x̂ − x| ≤ ε·|x|` with `ε = 2⁻⁸`, **checked on every one of the 200 000
values**; violations are counted, not assumed away. Data: fixed-seed mixture — 50 % log-uniform over
`2⁻²⁰…2²⁰`, 30 % near-integer clusters (`n ± 1e-3`), 20 % uniform in `[−1,1]`; `min|x| = 9.54e−7`,
`max|x| = 1.05e+6`.

## 2. Results — identical data, bound, and entropy coder

| arm | raw B/value | after lzma | max rel. error | bound | violations |
|---|---|---|---|---|---|
| **budget-optimal (per-octave log levels)** | 1.9915 | **1.5445** | 3.899e−3 | 3.906e−3 | **0** |
| float-like `p = 7` (per-octave uniform) | 3.0000 | 1.8469 | 3.891e−3 | 3.906e−3 | 0 |
| bfloat16 | 2.0000 | 1.7034 | 7.752e−3 | 3.906e−3 | **56 383 (28 %)** |
| float32 | 4.0000 | 3.6902 | 5.953e−8 | 3.906e−3 | 0 (over-precise by ~16 bits) |
| fixed-point (step from the worst case) | 4.8190 | 4.4383 | 3.884e−3 | 3.906e−3 | 0 |

**Bit accounting, exact:** `ln2/(2ε) = 88.723` levels per octave `= 6.4712 bits`; per-octave uniform
`= 128 = 7.0000 bits`; difference **0.5288 bits** — the constant measured in `phase3/eightbit.py`,
reproduced here to four decimals.

## 3. Verdict, and what is and is not being claimed

**Measured win, same conditions:** among the arms that actually honour `2⁻⁸`, the budget-optimal
construction is smallest — **1.5445 B/value**, versus 1.8469 (float-like), 3.6902 (float32) and 4.4383
(fixed-point). Against float32 that is **17.2 bits/value**; against the tuned float-like baseline,
**2.42 bits/value**. bfloat16 is smaller than float32 but **fails the guarantee on 28 % of values** and
is therefore not a valid competitor at this bound.

**What is *not* claimed:**
- The 2.42 bits/value gap is **not** the theory's contribution. The theory contributes exactly
  **0.5288 bits/octave** (verified). The rest of the gap comes from varint encoding large indices and
  from lzma finding more structure in the log-optimal stream — an *encoding* effect, reproducible but
  not derived.
- One error bound, one data distribution, one coder. At `ε = 2⁻⁴` or on smooth time series the ranking
  may change; that experiment is not run.
- float32 is not "beaten" as a format: it is over-precise by ~16 bits for this task, and comparing bytes
  at equal error is the only fair comparison — which is exactly what protocol rule 3 requires.

## 4. Direction roadmap (all requested directions, with honest gates)

| direction | status here | gate |
|---|---|---|
| **compression** | **DONE** — measured win at equal bound (above) | more ε values, more data classes |
| **algebra** (exact linear algebra) | **FEASIBLE** — exact rational rank/determinant vs Bareiss; measurable in bit-growth and time | needs only this machine |
| **spatial measurements** (robust geometry) | **FEASIBLE** — exact orientation/incircle predicates vs float, adversarial inputs, measured failure rate | needs only this machine |
| **algorithms** (general) | **NO MEASURABLE CLAIM YET** — "better algorithm" needs a problem with a reference implementation; picking one arbitrarily would be a benchmark, not a result | needs a named problem |
| **quantum** | **BLOCKED** — no quantum hardware, no simulator budget for anything meaningful; any "quantum advantage" claim from this machine would be fabricated | real device or a cited simulator run |
| **fundamental physics / cosmology** | **BLOCKED for new physics** — no data, no theory licence; the only honest work is a numerical-methods comparison (e.g. Friedmann ODE integration: interval/compensated vs RK45 error control), which is a methods result, not a physics result | a named model + reference solution |
| **quantum-inspired classical** | **FEASIBLE but low value** — tensor-network contraction benchmarks reproduce known results | — |

**Determinism statement.** Every number above comes from a seeded generator and a deterministic coder;
the two runs performed (before and after the `p = 7` correction) are both recorded, and the corrected
one is the only one quoted.

## 5. Claims register

| id | claim | status |
|---|---|---|
| C-01 | the budget-optimal coder honours `2⁻⁸` on all 200 000 values | **MEASURED** (0 violations) |
| C-02 | it is the smallest arm among those honouring the bound (1.5445 B/value) | **MEASURED** |
| C-03 | its theoretical advantage over per-octave uniform is 0.5288 bits/octave | **MEASURED** (exact) + **PROVED** (`phase3`) |
| C-04 | bfloat16 cannot guarantee `2⁻⁸` (28 % violations) | **MEASURED** |
| C-05 | the observed 2.42 bits/value gap is entirely theoretical | **REFUTED** — 0.53 is theory, the rest is encoding |
| C-06 | any quantum or new-physics claim | **NOT MADE** — no hardware, no data |

**Signed:** Bekzodjhon · 2026-12-31
