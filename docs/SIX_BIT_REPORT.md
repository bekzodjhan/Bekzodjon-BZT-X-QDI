# The six-bit target: set in advance, missed, and three measured reasons why

**Bekzodjon Teoriyasi / BZT-X-QDI · 24 December 2026 · Xudoyberdiyev Bekzodjon Xamroqul o'g'li**

v0.6 ended with a promise: **beat int6 (6.06 bits, per-token KL 6.2e-4) at six bits**, using
clipping, better blocks and per-tensor precision. This report keeps the target, reports the
result and shows the three levers that did not deliver it.

> **CORRECTION (v0.9.0, 24 December 2026).** The harness behind the tables below called
> `kv_store` *after* the attention scores were formed, so quantised **keys were counted in the
> bytes and then ignored**. Every quality number in this report was therefore measured on values
> only, and is optimistic. The tables stay as published; the corrected numbers, the regression
> tests and the flipped verdicts are in `docs/HARNESS_FIX_REPORT.pdf`. Two verdicts moved:
> int6 at six bits wins by **3x** (not 4.8x), and query-weighted allocation is a **small win**
> (2.11e-4 against 2.55e-4 at the same bits), not a no-op.

## 0. O'zbekcha xulosa (asosiy)

**Maqsad bajarilmadi.** 6 bitda eng yaxshi `flat` natijasi — **KL 2.96e-3** (blok 192), int6
esa **6.2e-4**. Ya'ni int6 hali ham **4.8× yaxshiroq**. Buni yozib qo'ydik.

**Nima ishladi:** blok o'lchami. 64 → 192 o'tish bir xil bitda sifatni **2.1×** yaxshiladi
(6.22e-3 → 2.96e-3).

**Nima ishlamadi (o'lchandi):**
1. **Percentile clipping** (0.995 markaziy oraliq) — uchta blokda ham **yomonlashtirdi**
   (6.22e-3 → 7.18e-3; 3.92e-3 → 9.16e-3; 2.96e-3 → 1.93e-2). Gipoteza rad etildi.
2. **Sezgirlik bo'yicha bit taqsimoti** — chegara bilan ham, chegarasiz ham **halokat**
   (KL 2.85 va 2.54e-2). Sababi pastda (§4).

**Yangi kod:** `flat` rejimiga `clip` parametri va `outlier_fraction()` qo'shildi — chegara
buzilgan qiymatlar ulushi **yashirilmaydi, o'lchanadi**.

## 1. The target and the grid

Everything below is one full forward pass of GPT-2 124M per point, 512 tokens of public-domain
prose, calibrated so that every row costs **6.0 ± 0.2 bits per cached value**.

| configuration | bits/value | per-token KL | verdict |
|---|---|---|---|
| flat, block 64 | 6.11 | 6.22e-3 | |
| flat, block 64, clip 0.995 | 6.07 | 7.18e-3 | clipping hurt |
| flat, block 128 | 6.14 | 3.92e-3 | |
| flat, block 128, clip 0.995 | 6.08 | 9.16e-3 | clipping hurt |
| **flat, block 192** | **6.08** | **2.96e-3** | best of ours |
| flat, block 192, clip 0.995 | 6.01 | 1.93e-2 | clipping hurt badly |
| flat, per-tensor allocation | 5.99 | **2.85** | broken, see §4 |
| **int6 (per-channel integer)** | **6.06** | **6.20e-4** | **the winner** |

## 2. What the block size bought, and why it stops where it does

A block shares one min/max header; a big block wastes precision on a range that does not fit
its values, a small block pays 8 bytes of header too often (at block 64 that is a full
bit/value). The measured optimum at six bits is **192**: header cost 0.33 bit/value, ranges
narrow enough to matter. 64 → 192 is a **2.1×** quality gain at the same budget. Block 255 is
the format's limit (the count is a uint8), and the sweep stayed inside it.

## 3. Clipping: a good idea that this data refuses

The hypothesis was standard and plausible: a few outliers per block widen the quantiser for
everybody, so cut the range at a central 99.5 % quantile and clamp the rest. Measured at three
block sizes, clipping was **worse every time**, and worst at the best block size (2.96e-3 →
1.93e-2). The reason is visible in the numbers: at six bits the quantiser is already coarse, so
clamped outliers are no longer outliers — they are large values moved by many steps, and in a
KV cache a single wrong key can dominate a whole attention row. The bound is also lost for those
values, which is why `outlier_fraction()` exists and is reported rather than assumed.

## 4. The allocation attempt: a local derivative is not an allocator

The plan was to give each (layer, head, key/value) tensor its own tolerance, inversely
proportional to a measured sensitivity — the tensor-wise version of "spend bits where they
matter". Sensitivity was measured the honest way: apply the real quantisation error to one
tensor, recompute that layer's attention output, record the relative change. The spread is
large (**55× between the median tensor and the most sensitive one**), which is exactly why the
idea looked good.

It failed twice:

| allocation | bits | KL |
|---|---|---|
| unbounded inverse sensitivity | 5.99 | **2.85** |
| bounded to ±1 bit around the median | 5.99 | **2.54e-2** |
| uniform (best block) | 6.08 | **2.96e-3** |

**Diagnosis.** The sensitivity is a *derivative*: it answers "how much does the output move for
a small error", measured at a 1e-2 tolerance. The allocator then hands the least sensitive
tensors a tolerance up to 4× coarser — and in that regime the response is no longer linear: the
attention weights saturate, the softmax output collapses onto one key, and the error is no
longer proportional to the perturbation. A local derivative cannot be extrapolated over a 4×
range in this model, and a per-tensor allocation built on it is worse than doing nothing.

**What would be needed** (roadmap, not a claim): end-to-end sensitivity — measure the KL change
per tensor with a real forward pass, or use the gradient of the loss with respect to the cached
tensor — and an allocator restricted to ±1 step with the *nonlinear* response measured, not
assumed. That is 288 forward passes per candidate map, which is why it is not in this release.

## 5. Why int6 keeps winning at six bits

int6 gives 63 uniform levels over each channel's own range: no header, no block structure, one
scale in float32. At six bits per value, a header of 0.33 bit/value (block 192) is 5 % of the
budget, and the block range is not 5 % better than the channel range. Our format's advantages —
a guaranteed bound, heterogeneous channels, a continuous knob — are real, but none of them is
worth 4.8× in KL, and no amount of block tuning changes that. The honest state of the art for
this cache is: **int8 for quality, int6 for size, our flat mode when a bound is required.**

## 6. Limits

1. One model, one text, 512 tokens, float64 numpy forward.
2. Six bits is one point on a curve; the sweep calibrates each row separately to 6.0 ± 0.2 bits.
3. Clipping was tested at 99.5 % only; 99.9 % and 99.99 % are untested, and the mechanism that
   hurt here (clamped values dominating an attention row) suggests they may behave differently.
4. The allocation map is local and per tensor; cross-layer propagation is excluded by design and
   named as the likely cause of the failure.
5. int6/int8 use one float32 scale per channel; group-wise scales would widen the gap further.

## 7. Reproduce

```bash
python3 -m experiments.kv_squeeze.sweep     # the table above, ~6 min
python3 -m pytest experiments/kv_squeeze -q # 10 tests, the verdict pinned
```

## 8. Checks

| check | what it pins |
|---|---|
| `test_six_bit_sweep_is_pinned` | block 192 beats 64 by > 1.8×; clipping worse at every block; int6 > 3× better than our best; allocation > 100× worse |
| `test_clip_trades_coverage_for_bits` | clip=1.0 loses no value; clip=0.99 loses < 5 % and says so |
| `test_block_size_is_limited_by_the_uint8_count` | the format refuses a block it cannot address |
| `test_flat_bound_is_honoured` / `test_flat_stream_round_trip` | the guarantee and the bitstream from v0.6 still hold |
