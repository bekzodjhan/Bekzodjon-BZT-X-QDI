# What attention costs when it is stored — inside GPT-2 124M

**Bekzodjon Teoriyasi / BZT-X-QDI · 24 December 2026 · Xudoyberdiyev Bekzodjon Xamroqul o'g'li**

The first AI measurement in this programme, and the first one that returns a **verdict against
our own format**. Everything is measured inside the published `gpt2` checkpoint (548 MB, 12
layers, 12 heads), a real byte-level BPE tokenizer and 256 tokens of public-domain prose; the
forward pass is written in numpy in this repository (`experiments/ai_attention/model.py`), so
the storage layer sits *inside* the model and the logits are compared afterwards.

## 0. O'zbekcha xulosa (asosiy)

**1. Yadro (A1).** BZT-R32 10 million qiymatda: **enkod 57.7 ms (1.39 GB/s), dekod 38.9 ms**,
etalon bilan **bit-aynan**. (Reja maqsadi <50 ms edi — enkodda yetilmadi, yozib qo'ydik.)

**2. KV-cache (asosiy yutuq).** GPT-2 ning kalit/qiymat keshi BZT-2L bilan saqlanganda:
**11.93 bit/qiymat** (float32 dan **2.68× kichik**), model buni **sezmaydi**: o'rtacha NLL
3.1815 → 3.1817 (**+0.00026 nat/token**), oxirgi pozitsiyada **top-1 javob o'zgarmadi**.
1e-3 toleransda: 14.94 bit/qiymat (2.14×), NLL +0.00124.

**3. Attention xaritalari — halol mag'lubiyat.** Bu yerda BZT-R32 **yutmadi**:
36 ta (qatlam, bosh) xaritasida u **aynan binary32** (13 tasida farq 0.0), eng yaxshi holatda
47 % yaxshi, eng yomonida 6 % yomon. **posit32 esa 7–20× yaxshiroq** — 4 baytda.
Ya'ni "BZT-R32 ni attention ehtimollari uchun ishlatamiz" degan gipoteza **rad etildi**;
KV-kesh uchun esa BZT-2L ishlaydi. Ikkalasi ham o'lchandi, ikkalasi ham hisobotda.

## 1. Setup

| element | what it is |
|---|---|
| model | `gpt2` (124M), safetensors, float64 forward written here |
| tokenizer | published byte-level BPE (`vocab.json`, `merges.txt`); "Hello world" → `[15496, 995]` |
| text | public-domain prose (Alice, first 256 tokens), SHA-256 recorded in `results/meta.json` |
| context | 256 tokens for the KV cache, all layers; attention rows sampled at stride 16 |
| baseline | base NLL **3.1815 nats/token**, a plausible value for GPT-2 small on English prose |

The model is not trained, fine-tuned or approximated here: it is the reference architecture run
in double precision. The only thing this report changes is **how a stored tensor is stored**.

## 2. The kernel (roadmap A1)

![kv](figures/ai_kv_cache.png)

*Figure 1 — KV cache at two tolerances: bits per value, and what the model thinks of it.*

`bztqdi/fast32.py` is the BZT-R32 arithmetic arranged for throughput. 10 million values
(half of them within 1e-6 of 1.0, which is the interesting half):

| operation | measured | throughput |
|---|---|---|
| encode | **57.7 ms** | 1.39 GB/s |
| decode | **38.9 ms** | 2.06 GB/s |
| byte identity vs `formats.bzt32_encode` | **exact** on all 10 M codes | — |
| decoded max abs gap | **0.0** | — |

Roadmap A1 asked for under 50 ms. Encoding is 57.7 ms, so the target is **not met** and the
number is reported as measured; the kernel is still ~173 M values/s.

## 3. The KV cache (roadmap A3a) — the part that worked

Each layer's key matrix and value matrix is reshaped into 768 channels of 256 values and
encoded with the shipped container codec (`fast2l`, tolerance absolute in each channel's span).
The model is then run again with the quantised cache:

| tolerance | bits/value | vs float32 | mean NLL | Δ NLL | logit rel. L2 | top-1 |
|---|---|---|---|---|---|---|
| 1e-2 | **11.93** | **2.68× smaller** | 3.1817 | **+0.00026** | 6.5e-3 | same |
| 1e-3 | 14.94 | 2.14× smaller | 3.1827 | +0.00124 | 9.0e-4 | same |

4 718 592 cached values at 256 tokens. A 0.00026-nat change in mean NLL is 0.008 % of the
model's own loss — the cache is effectively free at 2.68× compression. This is the shape a
usable result should have: **an error bound you choose, a bits/value you can quote, and an
end-to-end effect you can see.**

## 4. The attention maps (roadmap A3b) — the part that did not

![maps](figures/ai_attention_maps.png)

*Figure 2 — attention probabilities stored in four 4-byte formats, 36 (layer, head) maps.*

| format | relative output error (median) | verdict |
|---|---|---|
| bfloat16 (2 B) | 6.6e-4 | unusable for this |
| binary32 (4 B) | 9.6e-9 | baseline |
| **BZT-R32 (4 B)** | **8.9e-9** | binary32, moved |
| posit32 (4 B) | **8.4e-10** | **7–20× better than binary32** |
| binary64 (8 B) | 1.5e-16 | reference |

Per head, BZT-R32 vs binary32: **13 of 36 heads are bit-exactly identical** (its maths is
binary32 below 0.5), 21 are better, the best is **47 % better**, the worst is **6 % worse**,
and heads whose dominant weight exceeds 0.5 gain **9 % in the median**.

**My hypothesis was that concentrated attention would be BZT-R32's home.** It is half true —
the gains do appear in concentrated heads — and it does not matter, because **posit32's 30-bit
significand beats both by an order of magnitude in the same four bytes**. A format whose
advantage is 24 bits of a residual cannot beat a format that simply has more bits of
significand when the weights are mid-range.

**The honest conclusion: for attention maps, use posit32. For the KV cache, use BZT-2L.
BZT-R32 stays where the residual *is* the quantity — probabilities near 1 and fractions near a
boundary — which is what the boundary report measured.**

## 5. What this changes in the programme

1. The flagship (BZT-R32) is **not** an AI-attention format. The claim is now conditional and
   measured: telemetry fractions near 0/1, and probability tails in softmax.
2. The AI product line is **KV-cache compression with BZT-2L**: 2.68× at a chosen error bound,
   with a measured NLL cost.
3. `posit32 for attention` becomes a positive result for the programme even though it is not our
   format: it is the answer to the question we asked, and it is now in the repository with data.

## 6. Limits

1. **One model, one text, 256 tokens.** GPT-2 small is the smallest useful transformer; longer
   contexts and larger models are roadmap items, not claims.
2. **No GPU, no PyTorch.** The forward is float64 numpy; this is the right reference for a
   storage question and the wrong tool for a throughput claim about inference.
3. **NLL and top-1 only.** No generation quality, no long-range recall tests.
4. **Per-channel tolerance is absolute in the channel's span**, the same rule the ledger uses.
5. **posit32 is a scalar Python reference** — its accuracy is measured, its speed is not.
6. **The KV numbers are for the cache only**, not for weights, activations or optimiser state.

## 7. Reproduce

```bash
# 548 MB of weights, not committed
mkdir -p data/gpt2 && for f in model.safetensors vocab.json merges.txt; do
  curl -sSL -o data/gpt2/$f https://huggingface.co/gpt2/resolve/main/$f; done
python3 -m experiments.ai_attention.run      # ~2.5 min: kernel, KV cache, attention maps
python3 -m experiments.ai_attention.charts   # the two figures above
python3 -m pytest experiments/ai_attention -q # 9 tests (model tests skip without weights)
```

## 8. Checks behind every number here

| check | what it pins |
|---|---|
| `test_kernel_is_bit_identical_to_the_reference` | 200 k values, exact codes |
| `test_kernel_speed_is_pinned` | 58 ms encode / 39 ms decode on the recording machine |
| `test_tokenizer_matches_the_published_gpt2_ids` | `[15496, 995]` for "Hello world" |
| `test_model_perplexity_is_in_the_published_band` | NLL between 2 and 5 nats — a broken forward fails |
| `test_model_predicts_plausible_next_tokens` | " Paris"/" France" in the top 5 |
| `test_kv_quantisation_honours_its_bound` | per-channel error ≤ tolerance × span |
| `test_kv_claim_is_pinned` | 11.93 bits, 2.68×, ΔNLL < 0.002, top-1 preserved |
| `test_attention_map_claim_is_pinned` | posit32 7–20× better; BZT-R32 = binary32; bf16 unusable |
| `test_bits_on_u_reads_the_residual_not_the_value` | the metric itself |
