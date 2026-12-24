# Our own measurement was wrong: the keys were paid for and never used

**Bekzodjon Teoriyasi / BZT-X-QDI · 24 December 2026 · Xudoyberdiyev Bekzodjon Xamroqul o'g'li**

Every KV-cache quality number published between v0.5 and v0.8 was measured on a harness that
called `kv_store` **after** the attention scores were already formed. The keys were encoded,
counted in the bytes, and then ignored. This report states the bug, the corrected numbers, the
verdicts that moved, and the three attacks that were launched on top of the fix.

## 0. O'zbekcha xulosa (asosiy)

**Nuqson:** `model.forward` da `kv_store(...)` chaqiruvi **attention skorlari hisoblangandan
keyin** turgan edi. Shuning uchun kalitlar kodlanib, baytlarda sanalib, keyin **ishlatilmasdi**.
Ya'ni v0.5–v0.8 dagi barcha sifat raqamlari faqat **value** kvantlashini o'lchagan.

**Qanday topildi:** "end-to-end taqsimotchi" tajribasida **kalitlarga** berilgan qo'shimcha bit
har safar **aynan +0.00e+00** foyda berdi. Aynan nol — tasodif emas, alomat.

**Tuzatildi:** chaqiruv skorlardan **oldin**ga ko'chirildi + 4 ta regressiya testi
(`test_kv_ordering.py`): kalitni nolga qo'yish logitlarni o'zgartirishi **shart**.

**O'zgargan hukmlar (tuzatilgan o'lchov bilan):**

| savol | v0.6–v0.8 | tuzatilgan |
|---|---|---|
| 6 bitda int6 ustunligi | 4.8× | **3.5×** (1.27e-3 vs 4.42e-3) |
| eng yaxshi blok | 192 (2.1×) | **128** (1.8×) |
| `qalloc` (query bo'yicha) | foyda yo'q | **kichik foyda**: 2.11e-4 vs 2.55e-4 |
| hull kodek int8 ga | yutqazadi | **yutqazadi** (o'zgarmadi) |

**Uch hujum natijasi:** (1) end-to-end taqsimotchi ham **yiqildi** — sabab o'lchandi: KL
qatlamlar bo'yicha **qo'shilmaydi** (nazariya −5.39e-3, o'lchov **+1.19e-3**). (2) "Kafolatni
sotish" **yiqildi**: int8 ning chegarasi (5.2e-2) biznikidan **qattiqroq** (median 1.5e-1), lekin
o'lchangan eng yomon attention xatosi bizda **3.2× kichik** — ya'ni qiymat chegarasi oqibatni
bashorat qilmaydi. (3) **Yutuq:** format **v1 muzlatildi**, 20 test vektori va **mustaqil
dekoder** (spetsifikatsiyadan yozilgan) bayt-baytga mos.

## 1. The defect

```python
scores = q @ k.transpose(0, 2, 1) / np.sqrt(d)   # exact keys
probs  = softmax(scores)
...
if kv_store is not None:
    k, v = kv_store(k, v, L)                     # too late: k is not used again
out = probs @ v                                   # only v mattered
```

Consequences, in order of severity:

1. **Quality was optimistic for every store**, because real key noise was never applied.
2. **The byte accounting stayed correct** — keys were encoded and paid for — so bits/value was
   honest while the KL attached to it was not.
3. **The defect was symmetric**: int8, bf16, the hull codec and flat were all measured on values
   only, so the *ordering* of the comparison survived. The magnitudes did not.

It was found by anomaly, not by reading: an end-to-end allocator that probed every
(layer, key/value) group returned **exactly zero** gain for every key group and a real gain for
every value group. A number that is exactly zero, 12 times in a row, is a bug report.

Fixed in `experiments/ai_attention/model.py` (the store is applied before the scores) with four
regression tests in `experiments/ai_attention/tests/test_kv_ordering.py`: a store that zeroes the
keys must change the logits, one that zeroes the values must too, an identity store must change
nothing, and a coarse key quantiser must visibly move the attention rows.

## 2. The corrected table (GPT-2 config-b; 512 tokens; 4,718,592 cached values)

| store | bits/value | ΔNLL | per-token KL |
|---|---|---|---|
| bfloat16 | 16.00 | +0.00003 | 1.17e-5 |
| **int8** | **8.06** | −0.00069 | **7.68e-5** |
| int6 | 6.06 | +0.00471 | 1.27e-3 |
| int4 | 4.06 | +0.03917 | 1.80e-2 |
| hull (BZT-2L) 1e-2 | 10.96 | +0.00180 | 3.00e-3 |
| flat 1e-1 | 6.80 | +0.00608 | 2.24e-3 |
| flat 3e-2 | 8.53 | +0.00029 | 2.55e-4 |
| flat 1e-2 | 10.09 | −0.00002 | 2.08e-5 |
| flat 3e-2 + qalloc | 8.50 | +0.00113 | **2.11e-4** |

1024 tokens reproduces the same order (int8 9.54e-5, int6 — not run, int4 2.64e-2, flat 3e-2
2.61e-4, flat 1e-1 2.45e-3). Every verdict that mattered survived; three magnitudes changed.

## 3. Verdicts that moved

| verdict | before | after the fix |
|---|---|---|
| int8 versus the hull codec | 8.06 bits / 3.8e-5 against 10.96 / 1.87e-3 | 8.06 / **7.68e-5** against 10.96 / **3.00e-3** — the gap widened |
| six-bit gap to int6 | 4.8× | **3.5×** (b128 3.57e-3 against int6 1.27e-3) |
| best block size | 192, 2.1× over 64 | **128**, 1.8× over 64 (192 is now slightly worse than 128) |
| clipping | hurts | hurts, worse (1.38e-1 at block 192) |
| `qalloc` | no gain (0.03 bits, identical KL) | **small win**: 17 % lower KL at the same bits — it was invisible because it only reallocates *keys*, which were never used |
| tensor-level allocation from a local derivative | catastrophic (2.85) | still catastrophic (**3.29**) — the diagnosis stands |

## 4. Strike 1 — an end-to-end allocator: measured, and still a loss

The six-bit report's diagnosis said the fix was to stop extrapolating a derivative. So the
allocator was rebuilt around the measured quantity: for each of the 24 (layer, key/value) groups,
**give it one more bit and run a full forward pass**. 26 forwards, one baseline, one final.

| configuration | bits | KL |
|---|---|---|
| uniform, block 192 | 6.07 | 3.23e-3 |
| **allocated** (top 12 groups +1 bit, bottom 12 −1 bit) | 6.06 | **4.42e-3** |
| int6 | 6.06 | **1.27e-3** |

Measuring harder made it worse. The probes explain why, and the explanation is the result:

* the best group gains **8.86e-4** for one bit, the median **1.68e-4**, and one group even
  *loses* (−7.15e-5) when given a finer quantiser;
* summing the twelve best gains predicts a KL drop of **5.39e-3**, i.e. almost perfect recall —
  the measurement instead **rose by 1.19e-3**, off by an order of magnitude;
* values matter 3× more than keys (mean gain 3.64e-4 against 1.20e-4), which `qalloc` exploits
  *inside* a tensor, where additivity holds far better.

**Conclusion, stated plainly:** per-layer KL contributions are **not additive**, and at a fixed
budget the cost of removing a bit exceeds the gain of adding one. Uniform allocation is at a
local optimum for this cache. Beating int6 requires a different *quantiser*, not a different
*allocation* — and three attempts at the quantiser (clipping, blocks, allocation) have now been
measured and failed.

## 5. Strike 2 — the bound audit: the claim died, a new fact survived

The plan was to sell the guarantee instead of the bits. Measured on all 73,728 attention rows
and every cached value, at comparable bit counts:

| store | stated per-value bound | worst value error | worst score error | worst row L1 | top-1 flips |
|---|---|---|---|---|---|
| int8 (8.06 bits) | **5.24e-2** | 5.24e-2 | 3.40e-1 | 6.73e-2 | 306 / 73 728 |
| flat, ~8 bits | 1.18 (max block) | **1.74e-2** | **1.05e-1** | **3.66e-2** | **269** |
| flat, ~7 bits | 2.36 (max block) | 3.73e-2 | 2.10e-1 | 7.73e-2 | 647 |

**The defeat:** flat's per-value bound is *looser* than int8's — median 1.5e-1, and **no value**
gets a bound below 1e-2. Its block-relative bound is large because KV channels have heavy tails
inside every block. So "we offer a tighter worst-case bound" is **false**, and the product story
built on it is dead.

**The fact that survives, and it is more interesting than the claim:** the tighter stated bound
does **not** predict the downstream worst case. int8 has the tighter per-value bound and yet
**3.2× worse worst-case score error** and **1.8× worse worst-case attention-row drift**, with
18 % more top-1 flips. Value-space bounds are a poor proxy for attention damage: what matters is
how the error aligns with the query, which no per-value bound can see.

## 6. Strike 3 — format v1 frozen, with an independent decoder

`docs/FORMAT_V1.md` specifies `bzt-flat-v1` completely: block header (`lo`, `hi`, `bits`,
`count`), MSB-first bit packing, the constant-block rule, the matrix wrapper, the optional CRC32,
and the exact bound semantics. `experiments/robustness/vectors_v1.json` holds **20 vectors** —
sines, steps, a single outlier, offsets around 1000, block sizes 1…255, tolerances 1e-5…0.5,
lengths 3…5000, sealed and unsealed.

The decoder in `experiments/robustness/vectors.py` was written **from the spec** and does not call
`bztqdi.flat`. It reproduces all twenty `decoded_sha256` digests exactly
(`test_twenty_vectors_exist_and_each_decodes_to_its_digest`). The format is now something another
team can implement without our code.

## 7. What the three strikes leave standing

1. **The KV cache is not our win on bits.** Three quantiser attempts, one allocation family and
   one bound argument have all been measured and lost to int8/int6. Saying otherwise would be
   the marketing this programme exists to refuse.
2. **The bound is not the product either** — not in a KV cache, where block-relative bounds are
   loose. It remains the right tool for *channels* whose scale is known, which is the telemetry
   case where the ledger already shows a 45.9 % saving.
3. **Our measurements needed a bug fix to be true**, and the bug was found by an anomaly we
   could have explained away. That is the part worth repeating.

## 8. Reproduce

```bash
python3 -m experiments.kv_squeeze.run         # corrected quality table, ~4 min
python3 -m experiments.kv_squeeze.sweep       # corrected six-bit grid, ~6 min
python3 -m experiments.kv_squeeze.bound       # bound audit, ~1 min
python3 -m experiments.kv_squeeze.alloc_e2e   # 26 forwards, ~6 min
python3 -m experiments.robustness.vectors     # 20 spec vectors + independent decoder
python3 -m pytest experiments -q              # 110 tests
```

## 9. Checks

| check | what it pins |
|---|---|
| `test_quantised_keys_change_the_logits` | the v0.5–v0.8 bug cannot come back |
| `test_kv_quality_claim_is_pinned` | the corrected table: int8 7.68e-5, hull 3.00e-3, flat 6.80 bits, qalloc a small win |
| `test_six_bit_sweep_is_pinned` | b128 beats b64 by >1.7×, clipping worse everywhere, int6 3.5× ahead, allocation 100× worse |
| `test_bound_audit_is_pinned` | int8's stated bound is tighter, flat's measured worst case is better |
| `test_twenty_vectors_exist_and_each_decodes_to_its_digest` | the spec and the code agree, byte for byte |
