# The KV cache is closed: six families, two contexts, one irregular winner

**Bekzodjon Teoriyasi / BZT-X-QDI · 24 December 2026 · Xudoyberdiyev Bekzodjon Xamroqul o'g'li**

This is a **boundary result**, not a victory lap. Six quantiser families have been measured on
the same cache, with a corrected harness, at two context lengths. One of them — plain per-channel
symmetric integers — wins, and it is not ours. The line is now closed, and closing it is the
deliverable: no further claim about the KV cache can be made from this repository without a new
measurement that beats the numbers below.

## 0. O'zbekcha xulosa

**KV-kesh bizning maydonimiz emas.** Olti oila o'lchandi (hull kod, flat blok, clip, qatlam
taqsimoti, K/V assimetriyasi, per-dimension qalloc), ikkita kontekstda. 6 bitda g'olib —
**oddiy per-channel int6** (KL **1.27e-3** / **1.65e-3**), bizning eng yaxshi rejamiz
3.57e-3 dan 2.8× yaxshiroq.

**Bu bosqichning yangi o'lchovi:** kalitlar va qiymatlarga har xil bit berish (k4/v8, k5/v7) —
**yomonlashtiradi** (1.02e-2 va 2.50e-3). "Qiymat 3× muhim" degan marginal fakt bitlarni
bo'lishga **o'tmaydi**: 6→5 bit yo'qotish, 6→7 bit yutishdan qimmat.

**Xulosa:** formatimiz keshda emas, **kanallarda** kuchli (telemetriya: 45.9 % tejam, o'lchangan).
Keyingi zarba shu yerda.

## 1. The frontier at six bits (512 tokens, 4,718,592 cached values)

| family | what it does | bits | per-token KL |
|---|---|---|---|
| **int6** (per-channel) | 63 uniform levels per channel, no header | **6.06** | **1.27e-3** |
| int5 / int7 split | k5/v7 | 6.06 | 2.50e-3 |
| int4 / int8 split | k4/v8 | 6.06 | 1.02e-2 |
| int3 / int9 split | k3/v9 | 6.06 | 5.71e-2 |
| int8 / int4 split | k8/v4 | 6.06 | 7.09e-3 |
| flat, block 128 | per-block min/max, tolerance bound | 6.15 | 3.57e-3 |
| flat, block 128 + clip 0.995 | quantile range | 6.10 | 7.03e-2 |
| flat + per-layer allocation | 24 measured probes | 6.06 | 4.42e-3 |
| hull (BZT-2L) | side bit + exponent + mantissa | 10.96 | 3.00e-3 |

1024 tokens (int family only, same order): k6/v6 **1.65e-3**, k5/v7 4.72e-3, k8/v4 8.70e-3,
k4/v8 2.18e-2, k3/v9 1.27e-1.

## 2. Why the simple thing wins

Three mechanisms, each measured rather than assumed:

1. **No header.** At block 128 the flat header costs 0.31 bit/value — 5 % of a six-bit budget
   removed from every value. int6 spends 0.06 bit/value on one float32 scale per channel.
2. **The right granularity.** A channel has one scale over all 512 positions; a block of 128 pays
   for local range that is barely narrower, but pays for it in bits.
3. **Symmetry is fine.** The cache is not so skewed that asymmetric precision pays: k4/v8 loses
   because keys at four bits break the attention scores, and the value gain cannot compensate.
   Marginal-gain numbers measured around six bits (values 3.64e-4, keys 1.20e-4 per bit) do not
   describe the 6→5 loss, which is much steeper. This is the same **non-additivity** that killed
   the layer allocator in `HARNESS_FIX_REPORT`.

## 3. What we keep from the cache line

| item | status |
|---|---|
| `bztqdi/flat.py` | shipped, bounded, spec frozen (`docs/FORMAT_V1.md`), 20 vectors, independent decoder |
| `bztqdi/stable.py` | shipped: the residual survives at margin 130 in float32 |
| the harness | fixed; four regression tests; CI asserts `kv_store` runs before the scores |
| six families, two contexts | measured and committed; the frontier is a file, not a claim |
| our KL numbers | worse than int6 at 6 bits and than int8 at 8 — stated in three reports |

## 4. What would have to be true to reopen the line

1. A quantiser that spends **less than 0.1 bit** of structure per value (no headers, no side
   channels) *and* adapts to outliers — otherwise it starts 5 % behind int6.
2. A measurement at **more than one model and one text**, since a cache-specific win found on
   GPT-2 alone would repeat the mistake this repository keeps catching.
3. A **worst-case** argument that survives the audit in `HARNESS_FIX_REPORT` §5 — a tighter
   per-value bound is not one, because int8's bound is already tighter and loses the downstream
   comparison anyway.

Absent all three, the honest statement is the one in this document: the cache is int8 at 8 bits,
int6 at 6, and our format is for bounded channels.

## 5. Strike 5 — flat v1 on real telemetry, against zfp at the same worst error

The obvious next question: is the new format worth anything on the data where the programme
already wins? Six ledger objects, three error targets each, two block sizes, flat's tolerance
calibrated to zfp's *measured* worst error so no row is flattered:

| object | flat beats zfp | flat vs the hull code |
|---|---|---|
| GOES16 (smooth orbital) | **5 / 6 rows**, up to 1.63x fewer bits | loses, except at the tightest target |
| ISS (jumpy orbital) | 0 / 6 | loses everywhere (2.3 – 8.6 bits against 16 – 17) |
| OMNI2 (solar wind, fill values) | 0 / 6 | loses everywhere (4.4 – 10.8 against 15 – 17) |

**The verdict:** flat v1 is a *narrow* tool — it wins on a smooth object and loses badly on a
jumpy one, because a block that straddles a jump pays for the jump. The hull code (BZT-2L) wins
every row against zfp, by 1.4x to 4.3x, which is the 45.9 % saving the ledger reports.

**One exception worth recording:** at the tightest target on GOES16, flat needs **8.71 bits**
where the hull code needs **9.45** — the hull code's own 9-bit floor (`SIX_BIT_REPORT` §2) shows
up at the bottom of the range. So the two modes are complementary at the *extremes*: flat below
the hull's floor, the hull everywhere else.

**A defect found by this run:** `flat.encode_channel` accepted NaN and inf and encoded them as
garbage (a `RuntimeWarning` during the OMNI2 fit exposed it, because OMNI2 carries fill values).
It now raises `ValueError`, and `test_flat_refuses_non_finite_values` holds it.

## 6. Where the next strike goes

The only axis with a measured win over a baseline is **bounded telemetry with the hull code**
(45.9 % against zfp, every object, every target). Format v1 is frozen and has an independent
decoder, so the next stage is a pilot on someone else's data — with our numbers attached, or no
claim at all.

## 7. Reproduce

```bash
python3 -m experiments.kv_squeeze.mixed        # the K/V split table, both contexts
python3 -m experiments.kv_squeeze.run          # the family table, 512 and 1024
python3 -m experiments.kv_squeeze.telemetry_flat  # flat v1 against zfp on real telemetry
python3 -m pytest experiments/kv_squeeze -q    # 12 tests, every verdict pinned
```

## 8. Checks

| check | what it pins |
|---|---|
| `test_mixed_split_is_pinned` | at six bits, k6/v6 beats all four asymmetric splits, at both contexts; flat loses too |
| `test_kv_quality_claim_is_pinned` | int8 7.68e-5, hull 3.00e-3, flat 6.80 bits, qalloc a small win |
| `test_six_bit_sweep_is_pinned` | block 128 > 64 by 1.7×, clipping worse, int6 ahead, allocation worse |
| `test_bound_audit_is_pinned` | the tighter stated bound loses the measured worst case |
| `test_flat_on_telemetry_is_pinned` | flat beats zfp on 5/18 rows, the hull code beats it everywhere except where the 9-bit floor shows |
| `test_flat_refuses_non_finite_values` | NaN and inf are refused instead of encoded |
