# The measured win: 57.1 % fewer bits than zfp on every row, and tuning buys 4.6 % more

**Bekzodjon Teoriyasi / BZT-X-QDI · 24 December 2026 · Xudoyberdiyev Bekzodjon Xamroqul o'g'li**

This is the axis where the programme wins, with the arithmetic written out. Every number below
comes from a file in `experiments/bzt_ledger/results/`, is reproduced by one command, and is
pinned by a test. Nothing here is an estimate.

## 0. O'zbekcha xulosa

**Biz yutadigan o'lchov: bir xil eng yomon xatoda bit soni.** Olti haqiqiy obyekt, uchta xato
talabi, 18 qator:

- **zfp ga qarshi: 18/18 qatorda yutamiz**, **1.38x – 7.35x** kam bit. Jami: **95.93 bit** bizda,
  **223.84 bit** zfp da — **57.1 % tejam**, ya'ni **2.33x**.
- **Algoritmik sozlash (blok qidiruv to'plami + konteyner backendi) yana 4.6 %** beradi
  (o'rtacha 5.7 %, eng ko'p **28.3 %** — Voyager1 da 3.31 → 2.58 bit).
- Eng yaxshi qator: **Voyager1 @0.01 → 1.91 bit, zfp 14.00 bit = 7.35x** (86.4 % tejam).
- **Tezlikda yutqazamiz va buni yashirmaymiz:** encode 0.92 s vs zfp 0.0003 s (**2749x sekin**,
  Python C ga qarshi), decode 1.0 ms vs 0.3 ms (**3.1x**). Tezlik — zfp niki, zichlik — bizniki.

## 1. The exact algorithm

Per object and per error target `tau` (worst error as a fraction of the channel span):

1. **Feasibility.** Encode, decode, and measure `max |x - x_hat| / span`. A configuration that
   exceeds `tau` is discarded — no analytic bound is trusted, only the decoded stream.
2. **Search.** Three block sets (default 512…16384, small 64…4096, mixed 64…16384) × the
   container backends (`lzma6`, `zlib9`, and `brotli11` when present). The block set is the
   header field the format already has; the backend is chosen per container by the decoder, so
   no format change is involved.
3. **Objective.** Smallest stream among the feasible ones. Ties keep the default set.

The worst feasible row sits at `0.9993 × tau`, so no row is bought by quietly exceeding its
error target.

## 2. Every row, exactly

| object | target | default | tuned | blocks | backend | zfp | gain vs zfp |
|---|---|---|---|---|---|---|---|
| GOES16 | 0.01 | 3.17 | **3.17** | default | lzma6 | 9.59 | **3.02x** |
| GOES16 | 0.001 | 5.50 | **5.50** | default | lzma6 | 11.84 | **2.15x** |
| GOES16 | 0.0001 | 9.05 | **8.29** | small | lzma6 | 14.23 | **1.72x** |
| ISS | 0.01 | 2.19 | **2.19** | small | lzma6 | 8.87 | **4.05x** |
| ISS | 0.001 | 4.67 | **4.66** | small | lzma6 | 11.37 | **2.44x** |
| ISS | 0.0001 | 8.56 | **8.56** | default | lzma6 | 14.32 | **1.67x** |
| Moon | 0.01 | 4.12 | **4.12** | default | lzma6 | 9.38 | **2.28x** |
| Moon | 0.001 | 6.87 | **6.87** | default | lzma6 | 11.87 | **1.73x** |
| Moon | 0.0001 | 10.44 | **10.09** | small | lzma6 | 14.28 | **1.42x** |
| Parker | 0.01 | 2.19 | **2.19** | default | lzma6 | 8.77 | **4.01x** |
| Parker | 0.001 | 4.08 | **3.63** | small | lzma6 | 11.04 | **3.04x** |
| Parker | 0.0001 | 6.98 | **5.78** | small | lzma6 | 13.44 | **2.33x** |
| Voyager1 | 0.01 | 1.91 | **1.91** | default | lzma6 | 14.00 | **7.35x** |
| Voyager1 | 0.001 | 3.31 | **2.58** | small | lzma6 | 16.74 | **6.50x** |
| Voyager1 | 0.0001 | 5.15 | **4.03** | small | lzma6 | 19.12 | **4.74x** |
| OMNI2 | 0.01 | 4.40 | **4.40** | default | lzma6 | 8.50 | **1.93x** |
| OMNI2 | 0.001 | 7.14 | **7.14** | default | lzma6 | 11.49 | **1.61x** |
| OMNI2 | 0.0001 | 10.84 | **10.84** | default | lzma6 | 14.97 | **1.38x** |

Aggregates over the 18 rows: tuned **95.93** bits, ledger default **100.55**, zfp **223.84**.
Tuning: **4.6 %** fewer bits in total (mean 5.7 %, max **28.3 %**). Against zfp: **57.1 %**
fewer bits, **2.33x** in aggregate, and **18/18** rows won, worst row still **1.38x** ahead.

## 3. Why the tuning works, and where

The block set is chosen in **8 of 18 rows** — always the *small* set (64…4096), never the mixed
one. The mechanism is local range: on a channel that jumps (Parker's trajectory, Voyager1's
downrange, ISS), a 512-value block straddles the jump and pays for it in every value, while a
64-value block pays a header only where the jump is. On the smooth objects (GOES16) the default
set already wins, and tuning changes nothing — which is exactly what a correct search should do.

The backend is `lzma6` in all 18 rows; `zlib9` never wins, so it stays a fallback.

## 4. Speed: the axis we lose, stated with the same precision

| metric | ours (tuned) | zfp | ratio |
|---|---|---|---|
| encode, median | 0.924 s | 0.0003 s | **2749x slower** |
| decode, median | 0.0010 s | 0.0003 s | **3.1x slower** |

Encode is pure Python doing a block × width × residual search; zfp is compiled C. Decode is
vectorised numpy and lands within a factor of three. Anyone who needs microsecond encodes should
use zfp and accept 2.33x more bits; that is a real trade, not a defect to hide.

## 5. What this does not claim

- **Not** a claim about the KV cache: `docs/KV_BOUNDARY.pdf` closes that line with int6 ahead.
- **Not** a claim that flat beats the hull code: it wins 5 of 18 rows on a smooth object only.
- **Not** a claim about encode speed: we lose by three orders of magnitude.
- **Not** a claim about new data: six objects, one telemetry family, three targets. A seventh
  object could move the mean; the row table makes that visible in one line if it does.

## 6. Reproduce

```bash
python3 -m experiments.bzt_ledger.tune      # ~13 min, resumable: rows are written as they land
python3 -c "import json;d=json.load(open('experiments/bzt_ledger/results/tuned.json'));print(len(d['rows']))"
python3 -m pytest experiments/bzt_ledger -q
```

## 7. Checks

| check | what it pins |
|---|---|
| `test_tuning_is_pinned` | 18 rows, every tuned row ≤ default, 18/18 ahead of zfp, aggregate saving ≥ 55 %, worst error within target |
| `test_tuning_uses_the_small_block_set` | the lever is real: at least 8 rows pick 64…4096 |
| `test_ledger_rows_are_pinned` | the ledger's own zfp and hull rows this report compares against |
