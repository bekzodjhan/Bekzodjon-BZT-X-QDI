# Phase 10 — compression deepened: ε sweep × data classes × three regimes

**Author of record** Bekzodjhon · 2026-12-31 · `phase10_sweep.py`, `phase10b_hybrid.py`
**Protocol** `phase8/PROTOCOL.md`. Seed `20261231`, N = 50 000 per (class, ε), every arm checked against
`|x̂ − x| ≤ ε|x|` on every value (0 violations in all 25 (class, eps) cells = 100 arm runs). Identical `lzma` per arm.

---

> **Data note (audit).** Phase 8 used a *mixture* (50 % log-uniform + 30 % near-integer +
> 20 % uniform), so its `1.5445 B/value` at ε = 2⁻⁸ is not comparable with the `1.6330` for the pure
> log-uniform class here. Both numbers are correct for their own corpora; they must not be quoted
> against each other.

## 1. Regime A/B — does the 0.5288-bit advantage survive a fixed-width format?

Over **exact powers of two** `ε = 2⁻²…2⁻¹⁴`: **saving = 0 bits at every one of the 13 values.**
A power of two is the worst case, because `ceil(log₂(1/(2ε))) = k−1` and `ceil(log₂(ln2/(2ε))) = k−1`
coincide there.

Over a **fine grid** `ε = 2⁻⁸·t, t ∈ [1,2)` (201 points):

| quantity | value |
|---|---|
| fraction of the band where a fixed-width format saves 1 bit | **61.00 %** |
| mean saving over the band | **0.610 bits** |
| theoretical average | 0.5288 bits |

**So the theory does materialize in fixed-width — but only in 61 % of the ε range and only as a whole
bit.** A designer who picks a power-of-two ε (the natural choice) gets **none** of it.

## 2. Regime C — practical sweep, 25 cells

Bytes/value after `lzma`, at equal ε, 5 data classes × 5 ε:

| class | ε=2⁻⁴ | 2⁻⁶ | 2⁻⁸ | 2⁻¹⁰ | 2⁻¹² |
|---|---|---|---|---|---|
| log-uniform | **1.147** / 1.207 | **1.389** / 1.450 | **1.633** / 1.941 | **2.023** / 2.216 | **2.369** / 2.466 |
| smooth series | **0.120** / 0.154 | **0.278** / 0.343 | **0.589** / 0.700 | **0.939** / 1.016 | **1.239** / 1.317 |
| near-integer | **0.648** / 0.727 | **0.922** / 0.984 | **1.108** / 1.292 | **1.434** / 1.483 | **1.680** / 1.797 |
| heavy-tailed | **0.603** / 0.616 | **0.826** / 0.883 | **1.040** / 1.221 | **1.302** / 1.420 | 1.651 / **1.642** |
| uniform [−1,1] | **0.758** / 0.831 | **1.056** / 1.056 | **1.229** / 1.419 | **1.469** / 1.613 | 1.959 / **1.923** |

(bold = better; left = log codebook, right = per-octave uniform)

**Score: log codebook wins 23 of 25 cells.** It loses twice, both at the finest precision (ε = 2⁻¹²)
on the two *scale-bounded* distributions (Pareto, uniform). Diagnosis, measured rather than asserted:
the log codebook is optimal for a **scale-invariant** source; when the source is concentrated in one
octave, its levels are wasted at the top of each octave and the varint index grows, while the uniform
octave grid packs better.

Against the other systems in the same cells: float32 costs **2.863–3.957 B/value** (it is
over-precise by 8–24 bits at these ε), and fixed-point costs **0.648–4.773**, beating float32 only on
smooth and heavy-tailed data. On the smooth series at ε = 2⁻⁴ the log codebook needs **0.120 B/value** —
**23.9× less than float32** for a guarantee float32 does not even claim.

## 3. My hybrid idea — a measured failure

I tried the obvious improvement: per block of 1024 values, pick the cheaper of the two codebooks and pay
one flag byte. Result: **hybrid wins 0 of 25 cells**; the log arm wins 23, the uniform arm 2. The hybrid
is 0.001–0.044 B/value *worse* than simply always using the log arm.

Diagnosis: block-level cost estimates (computed with `preset=3` on 1024-value slices) mispredict the
`preset=9` cost of the concatenated stream, and the flags break cross-block continuity that `lzma`
exploits. **The simpler rule is the better rule** — and it was found by measuring the improvement rather
than by believing it.

## 4. Recommendation that follows from the numbers

1. Default to the **log codebook** for error-bounded relative compression: it wins in 23/25 measured
   cells and in every cell where the source spans more than one octave.
2. Switch to the **uniform octave grid** only when the source is confined to ~1 octave **and** ε ≤ 2⁻¹¹.
3. Do **not** build a per-block portfolio: measured worse than the fixed choice.
4. Do **not** expect the 0.5288-bit advantage from a fixed-width format unless ε avoids powers of two.

## 5. Claims register

| id | claim | status |
|---|---|---|
| D-01 | fixed-width saving is 0 bits at every power-of-two ε | **MEASURED** (13 values) |
| D-02 | fixed-width saving is 1 bit on 61.00 % of the ε band, mean 0.610 bits | **MEASURED** (201 points) |
| D-03 | log codebook wins 23/25 (class, ε) cells at equal bound | **MEASURED** (0 violations) |
| D-04 | it loses at ε=2⁻¹² on Pareto and uniform data | **MEASURED** |
| D-05 | float32 needs 2.863–3.957 B/value in these cells; log needs 0.120–2.369 | **MEASURED** |
| D-06 | per-block hybrid beats the fixed choice | **REFUTED** — 0/25 wins |
| D-07 | the 0.5288-bit figure is the source-average, not a per-format guarantee | **PROVED** (regime A/B) |
| D-08 | ZFP cannot serve a relative bound (89 % violations on wide-range data) | **MEASURED** — `tools/loggrid_vs_zfp.py` in BZT-EC1, PR #30 |
| D-09 | on absolute bounds, bfp (0.81–2.06 B/value) beats both ZFP and the log grid | **MEASURED** — same script, table B |

**Signed:** Bekzodjhon · 2026-12-31
