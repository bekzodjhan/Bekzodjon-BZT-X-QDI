# Roadmap closure: what is done, what is partial, what is missed, what is blocked

**Bekzodjon Teoriyasi / BZT-X-QDI · 24 December 2026 · Xudoyberdiyev Bekzodjon Xamroqul o'g'li**

`docs/ROADMAP_0.3.md` listed 24 work items, each with an acceptance test. This page closes the
book on that list before the next plan starts: **every item gets a status and the evidence that
justifies it**, including the ones that failed and the ones this environment cannot run.

## 0. O'zbekcha xulosa

**24 banddan: 6 bajarildi, 2 qisman, 1 bajarilmadi, 6 ochiq, 9 to'silgan.**

- **Bajarildi:** A3 (KV-kesh, tuzatish bilan), A6 (batching bit-aynan), B3 (fuzzing — 100 000
  mutatsiya, 0 nuqson), C1 (`bztqdi/stable.py`), C2 (attention harness), C4 (halol da'volar).
- **Qisman:** A1 (bit-aynan ✓, 57.7 ms vs <50 ms ✗), B1 (bayt-aynan ✓, dekod 118.6 MB/s ✓,
  enkod 3.28 vs ≥5 MB/s ✗).
- **Bajarilmadi (o'lchandi, tuzatildi):** C3 — 1e-3 da ≤8 bit talab qilingan edi, 11.93 bit
  chiqdi; v0.6 da int8 bilan taqqoslab tuzatdik.
- **Ochiq:** A2 (juft kod), A4 (distillash buferi), B2 (o'rgangan koeffitsient — KV da rad
  etildi, olti obyektda sinalmagan), B4 (yangi obyekt oilasi), D3 (spetsifikatsiya v1),
  D4 (docs sayt).
- **To'silgan:** A5 (GPU yo'q), D1 (e'lon qilish huquqi), D2 (ikkinchi mashina), E1–E3 (maqola
  topshirish), F1–F3 (mijoz/biznes).

**Muhim yangi topilma (B3):** `flat` rejimida yaxlitlik tekshiruvi yo'q edi — buzilgan
oqimlarning **74 %** jimgina dekodlanadi. Endi ixtiyoriy **CRC32** bor (kanaliga 4 bayt,
qiymatiga 0.06 bit), va test bu farqni qulflaydi.

## 1. A — BZT-R32 (the flagship)

| # | Status | Evidence |
|---|---|---|
| A1 numpy kernel | **partial** | `bztqdi/fast32.py`: 10 M values, encode 57.7 ms (1.39 GB/s), decode 38.9 ms, **bit-identical**; the <50 ms target is **missed** and reported as such (`docs/AI_ATTENTION_REPORT.pdf` §2) |
| A2 `BZT-R32P` pair codec | **open** | not attempted; acceptance kept: deviation ≤1e-9 relative at 8 B/value, beats f32+f32 residual at equal bytes |
| A3 KV-cache format | **done, corrected** | attention-output error 8.9e-9 ≤ 1e-6 at 4 B/weight (`docs/AI_ATTENTION_REPORT.pdf`); the same stage showed **int8 wins on the cache itself**, so the claim was corrected in `docs/KV_SQUEEZE_REPORT.pdf` |
| A4 distillation buffer | **open** | — |
| A5 GPU path | **blocked** | no CUDA machine in this environment; no claim made |
| A6 bit-exactness under batching | **done** | 100 000 values through 6 batch shapes (1…99 999), 0 mismatches; `fast2l` byte-identical to `twolayer` on a real channel (`test_batching_is_bit_exact_for_bzt_r32`) |

## 2. B — BZT-2L (compression)

| # | Status | Evidence |
|---|---|---|
| B1 compiled encoder | **partial** | byte-identical to the reference on 102/102 streams, decode 118.6 MB/s; encode **3.28 MB/s against a ≥5 MB/s target** — 15.5× over the old 0.212, still short (`docs/STAGE_REPORT_v0.4.pdf`) |
| B2 learning the coefficients | **negative in the KV setting, open on the six objects** | Hadamard, delta, per-channel relative and query-weighted allocation all failed to beat the plain code at equal error (`docs/KV_SQUEEZE_REPORT.pdf` §5, `docs/SIX_BIT_REPORT.pdf` §4) |
| B3 streaming / fuzzing | **done, with a fix** | 100 000 mutated streams, **0 defects**, worst case 0.6 ms, reproducible from a seed; found that `flat` accepted 74 % of corrupted streams silently → optional CRC32 added (`test_checksum_catches_corruption_that_flat_would_otherwise_accept`) |
| B4 third object family | **open** | needs a public radar/IMU dataset; synthetic filler is refused by the programme's own rule |

## 3. C — AI integration

| # | Status | Evidence |
|---|---|---|
| C1 `log_softmax + expm1` recipe | **done** | `bztqdi/stable.py`: at margin 130 a float32 store of `log q` keeps `q` to <1e-4 relative while `1-p` in float32 gives exactly 0; 7 tests |
| C2 attention-fidelity benchmark | **done** | `experiments/ai_attention/`: GPT-2 124M, numpy forward, 81 tests at the time, results and figures committed |
| C3 KV compression ≤8 bits at 1e-3 | **missed** | 11.93 bits/value at 1e-3, and the correction then showed int8 is better at equal quality; the six-bit attempt also lost (`docs/SIX_BIT_REPORT.pdf`) |
| C4 honest AI claims page | **done** | this page plus the three reports: every claim links to a `results/` file |

## 4. D — verification and product surface

| # | Status | Evidence |
|---|---|---|
| D1 PyPI packages | **blocked** | publishing needs credentials this environment does not hold; packaging is a later job |
| D2 independent reproduction | **blocked** | needs a second machine/person by definition |
| D3 container spec v1 + 20 vectors | **open** | — |
| D4 docs site | **open** | — |

## 5. E and F — papers, business

E1–E3 (arXiv) and F1–F3 (pilot, licensing, pricing) are **blocked**: they need the author's
name on a submission and a counterparty, neither of which an agent can supply. The measurements
they would cite are in `docs/`.

## 6. What this closure changes about the next plan

The old roadmap ordered work by *what makes the story complete*. The measurements say something
sharper: the hull format is strongest where **a bound is the product** (telemetry, probability
tails) and weakest where **bits are the product** (a KV cache against int8). The next plan
therefore attacks on the axis we can win, and it has three numbered strikes:

1. **End-to-end sensitivity allocator.** The diagnosis in `SIX_BIT_REPORT` names the defect: a
   derivative measured at 1e-2 cannot be extrapolated over 4×. The fix is 288 forward passes per
   map. Target: beat int6 at six bits, or record a second, better-diagnosed negative.
2. **Sell the bound, not the bits.** Keep per-value error ≤ τ in a KV cache at ~7 bits and show
   the *worst-case* attention drift against int8, whose worst case is unbounded. A guarantee is
   a property int8 cannot state, and it is measurable.
3. **Telemetry, where we already win.** Take the measured 45.9 % cost saving, freeze format v1
   with test vectors (D3), and put it in front of data, not adjectives.

Every one of the three keeps the programme rule: a number, a command, or an artifact — or it
does not go in the report.
