# The speed strike: 26.7x faster at +6.9 % bits, and still 54.2 % denser than zfp

**Bekzodjon Teorijasi / BZT-X-QDI · 24 December 2026 · Xudoyberdiyev Bekzodjon Xamroqul o'g'li**

Two axes, one table. Density was already ours (`docs/TUNING_REPORT.pdf`); this report takes the
axis we were losing — time — and measures what it costs to win it.

## 0. O'zbekcha xulosa

- **Tez yo'l (fast path): o'rtacha 26.7x tez**, faqat **+6.9 % bit** evaziga (median +4.1 %).
  Jami **102.54 bit**, zfp da **223.84** — ya'ni **54.2 % tejam (2.18x)**, va bu **tez** yo'lda.
- **18/18 qatorda baribir zfp dan yutamiz**, **1.35x – 7.49x**.
- **5 qatorda bit umuman o'zgarmaydi**, tezlik esa **8x – 12x** oshadi (GOES16, Moon, OMNI2 @1e-3).
- **Kodek qidiruvi 6.8x tezlashdi va bitlar bayt-baytiga bir xil** (60 oqim, sha256 bilan qulflandi).
- **Bitta qator tez yo'lda kichikroq**: Voyager1 @0.01 — 1.87 bit, sozlangan 1.91 o'rniga.
- **Halol chegara:** konteyner standart yo'lda har bir nomzodni lzma6 bilan siqib o'lchaydi;
  shuning uchun "sozlangan" yo'l sekin. Tez yo'l shu devorni chetlab o'tadi — farq o'lchandi.

## 1. Three points on the same 18 rows

| path | total bits | vs zfp | median encode | what it does |
|---|---|---|---|---|
| zfp | 223.84 | — | 0.0003 s | reference |
| **hull, fast** | **102.54** | **54.2 % fewer** | **0.03 s** | scores candidates by raw size |
| hull, tuned | 95.93 | 57.1 % fewer | 0.92 s | scores candidates by lzma6 size |

The fast path gives up **6.9 %** of the density and buys **26.7x** of the time. The tuned path
keeps the last 2.9 points of density and pays 30x for them. Both are published so a caller can
choose with numbers instead of adjectives.

| object | target | zfp | fast | tuned | fast vs zfp | fast vs tuned | fast speed |
|---|---|---|---|---|---|---|---|
| GOES16 | 0.01 | 9.59 | **3.17** | 3.17 | **3.02x** | +0.0% | 0.03s (8x) |
| GOES16 | 0.001 | 11.84 | **5.50** | 5.50 | **2.15x** | +0.0% | 0.03s (9x) |
| GOES16 | 0.0001 | 14.23 | **9.05** | 8.29 | **1.57x** | +9.1% | 0.03s (30x) |
| ISS | 0.01 | 8.87 | **2.48** | 2.19 | **3.58x** | +13.2% | 0.09s (28x) |
| ISS | 0.001 | 11.37 | **5.04** | 4.66 | **2.26x** | +8.0% | 0.13s (34x) |
| ISS | 0.0001 | 14.32 | **8.96** | 8.56 | **1.60x** | +4.7% | 0.16s (27x) |
| Moon | 0.01 | 9.38 | **4.12** | 4.12 | **2.28x** | +0.0% | 0.02s (9x) |
| Moon | 0.001 | 11.87 | **6.87** | 6.87 | **1.73x** | +0.0% | 0.02s (12x) |
| Moon | 0.0001 | 14.28 | **10.44** | 10.09 | **1.37x** | +3.6% | 0.03s (29x) |
| Parker | 0.01 | 8.77 | **2.40** | 2.19 | **3.65x** | +10.0% | 0.03s (13x) |
| Parker | 0.001 | 11.04 | **4.19** | 3.63 | **2.63x** | +15.3% | 0.05s (25x) |
| Parker | 0.0001 | 13.44 | **7.31** | 5.78 | **1.84x** | +26.6% | 0.05s (38x) |
| Voyager1 | 0.01 | 14.00 | **1.87** | 1.91 | **7.49x** | -1.9% | 0.02s (11x) |
| Voyager1 | 0.001 | 16.74 | **3.31** | 2.58 | **5.06x** | +28.3% | 0.02s (26x) |
| Voyager1 | 0.0001 | 19.12 | **5.14** | 4.03 | **3.72x** | +27.5% | 0.03s (34x) |
| OMNI2 | 0.01 | 8.50 | **4.45** | 4.40 | **1.91x** | +1.1% | 0.53s (22x) |
| OMNI2 | 0.001 | 11.49 | **7.14** | 7.14 | **1.61x** | +0.0% | 0.70s (32x) |
| OMNI2 | 0.0001 | 14.97 | **11.11** | 10.84 | **1.35x** | +2.5% | 0.91s (42x) |

## 2. The optimisation inside the search, byte for byte

`encode_best` was 0.298 s on ISS X at 1e-3. It is now **0.044 s (6.8x)** and produces **identical
bytes** on all 60 streams in `results/encode_hashes.json` (sha256 pinned by a test).

Four changes, each verified against that fixture:

1. **Vectorised LEB128.** The residual index list cost one Python call per value, twice per
   candidate (write and read): 104 653 calls per search. `_put_varints` / `_get_varints` write the
   same bytes with numpy scatter and read them back by locating continuation bits.
2. **Memoised candidates.** The bisection and the residual scan both asked for `(block, free,
   residual=False)`; the second call now reuses the first answer.
3. **Hot-started bisection.** The previous block's width seeds the bracket, so the bisection runs
   in ~2 steps instead of ~5. Feasibility is monotone in width, so the fixed point is unchanged.
4. **Pruned residual scan.** A residual layer at or above the residual-free width can only be
   larger than a base stream that already fits, so those widths are no longer encoded.

The verification did not move: `encode_best` still decodes the stream it ships and raises if the
decoded error exceeds the target. What changed is that the *search* no longer decodes every
candidate — it prunes on the encoder's own exact post-decode error, and the one stream that ships
is checked by a real decode.

## 3. What the container still costs, measured

`container.encode_object` scores every candidate by its **lzma6** size (`wrap=backends()[backend]`).
That is why the tuned path is slow, and it is not the codec's fault: for ISS at 1e-3 the codec
search is 0.27 s and the per-candidate compression is ~1.7 s. The fast path sets `score_wrap=None`
and scores by raw size, which is the 26.7x.

## 4. Where we still lose, exactly

| metric | ours (fast) | zfp | ratio |
|---|---|---|---|
| encode, median | 0.03 s | 0.0003 s | **100x slower** |
| decode, median | 0.0011 s | 0.0003 s | **3.7x slower** |

zfp remains three orders of magnitude faster to encode. Our win is density at a matched error
bound: **54.2 % fewer bits even on the fast path**. A caller who needs microseconds should use
zfp and accept 2.18x more bits.

## 5. Reproduce

```bash
python3 -c "from bztqdi import container; from experiments.bzt_ledger.datasets import objects; \
import time; o={k:v for k,v in objects()['ISS'].items()}; t=time.perf_counter(); \
b=container.encode_object(o,1e-3,fast=True); print('%.2fs'%(time.perf_counter()-t))"
python3 -m pytest experiments/bzt_ledger -q
```

## 6. Checks

| check | what it pins |
|---|---|
| `test_search_bytes_are_unchanged` | the 60 sha256 hashes: the optimised search ships the same streams |
| `test_fast_path_is_pinned` | 18 rows: fast beats zfp on every row, overhead ≤ 30 %, median speedup ≥ 20x |
| `test_tuning_is_pinned` | the tuned path's own numbers (`docs/TUNING_REPORT`) |
