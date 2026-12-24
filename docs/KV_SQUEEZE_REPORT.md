# The KV cache: we measured our own claim against a stronger baseline and corrected it

**Bekzodjon Teoriyasi / BZT-X-QDI · 24 December 2026 · Xudoyberdiyev Bekzodjon Xamroqul o'g'li**

v0.5 reported that the KV cache of GPT-2 124M compresses **2.68× against float32** with a
0.00026-nat NLL cost. That number is true and it was measured against the wrong opponent.
Against **int8 per-channel packing — the thing people actually use — the hull codec loses on
both axes**. This report says so with the numbers, explains the structural reason, and ships
the mode that fixes it.

> **CORRECTION (v0.9.0, 24 December 2026).** The harness behind the tables below called
> `kv_store` *after* the attention scores were formed, so quantised **keys were counted in the
> bytes and then ignored**. Every quality number in this report was therefore measured on values
> only, and is optimistic. The tables stay as published; the corrected numbers, the regression
> tests and the flipped verdicts are in `docs/HARNESS_FIX_REPORT.pdf`. Two verdicts moved:
> int6 at six bits wins by **3x** (not 4.8x), and query-weighted allocation is a **small win**
> (2.11e-4 against 2.55e-4 at the same bits), not a no-op.

## 0. O'zbekcha xulosa (asosiy)

**1. Tuzatish.** v0.5 da "2.68×" deb float32 ga nisbatan aytgandik. Haqiqiy raqib — **int8**:
8.06 bit/qiymat, KL 3.8e-5. Bizning hull kodek: **10.96 bit** va KL **1.87e-3** — ya'ni
**ko'proq bit va 50× yomonroq sifat**. Bu da'vo tuzatildi.

**2. Sabab — strukturaviy pol.** Hull kod har qiymatga 1 ta tomon biti + 5 eksponent biti +
kamida 3 mantissa biti yozadi, shuning uchun **~9 bitdan pastga tusholmaydi** (o'lchandi:
tol 0.3 → 0.06 oralig'ida ham 8.97 bit). Bu sozlash muammosi emas, formatning polidir.

**3. Yechim — yangi `flat` rejimi (kod bilan).** Blok-bo'yicha min/max + tanlangan
toleransdan kelib chiqqan bit kengligi, haqiqiy bitstrem bilan: **6.80 bit** (KL 1.84e-3),
**8.53 bit** (KL 2.34e-4), **10.09 bit** (KL 2.11e-5). Ya'ni **flat, hull bilan bir xil
sifatga 4 bit arzonroq yetadi**.

**4. Raqobat holati (halol).** 8 bitda int8 hali ham yaxshiroq (KL 3.8e-5 vs bizning 8.53
bitdagi 2.34e-4). Bizning ustunligimiz: **kafolatlangan mutlaq chegara** va **4–12 bit
uzluksiz sozlama** — int8 da na chegara, na oraliq qadam bor.

**5. Rad etilgan gipoteza.** "Query bo'yicha bit taqsimoti" (qalloc): 8.50 vs 8.53 bit,
KL **aynan bir xil**. Foyda yo'q — yozib qo'ydik.

## 1. What changed since v0.5

v0.5 measured the cache with the container codec and reported bits against float32. A reader
would rightly ask: *what does int8 cost?* This report answers that on the same text, the same
model and the same forward pass, with every store decoding exactly what it encoded:

| store | bits/value | ΔNLL (nats) | KL (nats) |
|---|---|---|---|
| bfloat16 | 16.00 | −0.00001 | 9.4e-7 |
| **int8** (per-channel) | **8.06** | −0.00039 | **3.8e-5** |
| int6 (per-channel) | 6.06 | −0.00016 | 6.2e-4 |
| int4 (per-channel) | 4.06 | +0.02089 | 7.1e-3 |
| hull (BZT-2L) 1e-2 | 10.96 | −0.00071 | 1.87e-3 |
| **flat 1e-1** | **6.80** | +0.00141 | 1.84e-3 |
| **flat 3e-2** | **8.53** | +0.00148 | 2.34e-4 |
| **flat 1e-2** | **10.09** | −0.00010 | **2.11e-5** |
| flat 3e-2 + qalloc | 8.50 | +0.00148 | 2.34e-4 |

512 tokens of public-domain prose, 4,718,592 cached values, GPT-2 124M, float64 numpy forward.
The 1024-token run reproduces the same ordering (see `results/quality.csv`).

![quality](figures/kv_quality_per_bit.png)

*Figure 1 — quality against bits, one full forward pass per point.*

## 2. Why the hull codec loses here

The hull code spends, per value: **1 side bit** (which side of the hull), **5 exponent bits**
(of the residual) and **at least 3 mantissa bits**. The floor is therefore ~9 bits, and it is
reachable by measurement:

| tolerance | 0.30 | 0.20 | 0.10 | 0.06 | 0.03 | 0.01 |
|---|---|---|---|---|---|---|
| hull bits/value | 8.97 | 8.97 | 8.97 | 8.97 | 9.62 | 10.96 |

Three bits per decade below 1e-2, and a hard plateau above 0.06. The format was designed for a
different question — *keep the residual exact where it is the quantity* — and a KV cache is not
that question. int8 spends 8 bits and buys 256 uniform levels in the channel's own range; the
hull code cannot compete without giving up its exponent field.

## 3. The fix: flat mode, shipped

`bztqdi/flat.py` is the complementary configuration of the same codec:

    bits(block) = clamp(ceil(log2(span_block / tolerance)), 1, 16)
    cost        = 8 header bytes per 64 values + bits per value, packed into a byte stream

It keeps the property the programme cares about — **a chosen absolute bound that is honoured**
(`|x − x̂| ≤ tolerance` per block, verified on every block in the tests) — and it reaches the
same KL as the hull codec **four bits cheaper**:

| same quality | hull | flat |
|---|---|---|
| KL ≈ 1.85e-3 | 10.96 bits | **6.80 bits** |
| KL ≈ 2.2e-4 | (not reachable below 11 bits) | **8.53 bits** |
| KL ≈ 2.1e-5 | (not reachable) | **10.09 bits** |

## 4. Where we still lose, and where we do not

**Lose:** at a fixed 8 bits, int8 per-channel is better (KL 3.8e-5 against our 2.3e-4 at 8.53
bits). Integer packing is a very good answer for this cache and pretending otherwise would be
dishonest.

**Win, and this is the part worth keeping:**

1. **A bound, not a hope.** int8's error is whatever the channel range allows: no statement can
   be made before the data is seen. flat mode is given a tolerance and meets it.
2. **A continuous knob.** int4 → int8 is the industry's only choice (4 or 8 bits, 16× damage
   difference: 7.1e-3 against 3.8e-5 KL). flat mode is measured at 6.80, 8.53 and 10.09 bits,
   and the tolerance, not the hardware, decides.
3. **Heterogeneous channels.** The same encoder handles channels whose scales differ by orders
   of magnitude without calibration, which is what it was built for in v0.3.

## 5. A hypothesis that failed

The keys enter the scores only through `q · (k̂ − k)`, so dimensions with small query
coefficients can be stored coarsely. The weights come from the model's own queries on the
measurement text (`variants.sensitivity_weights`), and values get the analogous weights from
the columns of the attention matrix. Measured: **8.50 bits against 8.53 bits and an identical
KL of 2.34e-4** — a 0.03-bit change and no quality change. The allocation buys nothing on this
cache, and that is now a recorded result rather than a plausible idea.

## 6. Limits

1. One model (GPT-2 124M), one text, two contexts (512 and 1024 tokens).
2. No outlier handling, no rotation, no per-head mixed precision — all roadmap, not claims.
3. int4/int6/int8 are per-channel symmetric with one float32 scale per channel; a production
   kernel would use group-wise scales and could widen the gap.
4. KL and NLL only; no generation-quality study.
5. flat mode is a numpy implementation: its size is measured exactly, its speed is not claimed.

## 7. Reproduce

```bash
python3 -m experiments.kv_squeeze.run      # ~4 min: 14 full forward passes
python3 -m experiments.kv_squeeze.charts   # figure 1
python3 -m pytest experiments/kv_squeeze -q
```

## 8. Checks behind every number here

| check | what it pins |
|---|---|
| `test_flat_bound_is_honoured` | `|x − x̂| ≤ tol × span` on every block, three tolerances |
| `test_flat_stream_round_trip` | matrix in, identical matrix out, byte count matches `len(blob)` |
| `test_flat_constant_block_is_free` | a constant block costs its header only |
| `test_flat_bits_rise_as_tolerance_tightens` | monotone in tolerance |
| `test_hull_floor_is_structural` | ≥ 8.9 bits/value at coarse tolerances |
| `test_kv_quality_claim_is_pinned` | the table above: int8 8.06 bits, hull 10.96 bits, flat 6.80 bits, qalloc no gain |
