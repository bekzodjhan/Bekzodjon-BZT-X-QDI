# Roadmap — what is left, what it costs, and how we will know it worked

**v0.3.0 draft · 24 December 2026 · Bekzodjon Teoriyasi / BZT-X-QDI**

Every line below has an **acceptance test**: a number, a command, or an artifact that either
exists or does not. Nothing here is a wish. Effort is in focused days for one person plus an
agent; the dependency column says what must be true first.

Rule kept from v0.1: **old checks stay**. Every item that touches a measured claim keeps its
existing test, and adds a new one.

## A. BZT-R32 — the flagship

| # | Work | Acceptance (measured) | Effort | Depends on |
|---|---|---|---|---|
| A1 | **BZT-R32 as a numpy kernel**: vectorised pack/unpack without Python loops, `side` handled arithmetically | round-trip of 10 M values < 50 ms; bit-identical to `bzt32_roundtrip`; new test | 3-5 d | — |
| A2 | **`BZT-R32P` pair codec**: 4 B value + 4 B residual for engineering quantities (position + deviation) | on ISS state, deviation error ≤ 1e-9 relative at 8 B/value; beats `f32 + f32 residual` at equal bytes | 5 d | A1 |
| A3 | **KV-cache format**: attention weights and keys stored as BZT-R32 | on a real open model (GPT-2 124M, safetensors), attention-output error at 4 B/weight ≤ 1e-6 relative, and the long-context tail keeps ≥ 20 bits while binary32 keeps < 10 | 8 d | download of model weights, A1 |
| A4 | **Distillation buffer**: teacher logits' residuals stored as BZT-R32 | student recovers teacher signal at margin 20 (already 1e-6 in softmax report); now at 4 B *per sample* in a batch pipeline | 4 d | A3 |
| A5 | **GPU path**: CUDA/Triton kernel profiling | measured throughput on one GPU, tables in the report; no claim until measured | 10 d | CUDA machine |
| A6 | **Bit-exactness under batching**: does a batched kernel produce the same bytes as the reference? | property test over 10^5 random inputs, 0 mismatches | 2 d | A1 |

## B. BZT-2L — compression

| # | Work | Acceptance | Effort | Depends on |
|---|---|---|---|---|
| B1 | **Compiled encoder** — the ledger's break-even is 0.257 MB/s, the reference is 0.231 | ≥ 5 MB/s encode, ≥ 100 MB/s decode, **byte-identical** to the Python encoder on all six objects; CI re-checks identity | 10-15 d | — |
| B2 | **Learning the coefficients**: replace the fixed hull code with a per-channel learned transform (the P4 item) | at equal error, ≥ 10 % fewer bits than BZT-2L on the six objects; else the item is recorded as a negative result | 15 d | B1 |
| B3 | **Streaming / fuzzing**: arbitrary-length, corrupted-stream recovery | fuzz suite (10^5 mutated streams) → no crash, bounded memory; container spec frozen v1 | 5 d | — |
| B4 | **Third object family**: radar/IMU/vibration data from a public source | ledger extended, numbers regenerate, report updated; if data cannot be obtained, the item stays open (no synthetic filler) | 5 d | — |

## C. AI integration

| # | Work | Acceptance | Effort | Depends on |
|---|---|---|---|---|
| C1 | **`log_softmax + expm1` recipe as a library**: the softmax report's B-fix, shipped | 10-line API, cliff removed at margin 130 in binary32, test proves it | 2 d | — |
| C2 | **Attention-fidelity benchmark**: a public, reproducible harness (weights + prompts) | a table of bits/weight vs attention-output error for f32/bf16/BZT-R32/BZT-2L; someone else can rerun it | 8 d | A3 |
| C3 | **KV-cache compression with BZT-2L** (error-bounded, not just residual) | 1e-3 relative error on cached keys/values at ≤ 8 bits/value; measured on the same harness as C2 | 10 d | C2, B1 |
| C4 | **Honest AI claims page**: what we measured, what we did not | no marketing sentence without a `results/` file behind it | 1 d | C2, C3 |

## D. Verification and product surface

| # | Work | Acceptance | Effort | Depends on |
|---|---|---|---|---|
| D1 | **PyPI packages** `bztcodec` (BZT-2L) and `bztr32` | `pip install` works on 3.10-3.13, Linux+macOS wheels for any compiled part | 3 d | B1 |
| D2 | **Independent reproduction**: a second person/machine reruns all three reports | reproducibility log committed, differences explained or fixed | 3 d | D1 |
| D3 | **Container format spec v1** (RFC-style, with test vectors) | spec + 20 test vectors; two independent decoders agree bit-exactly | 5 d | B3 |
| D4 | **Docs site**: one page per result, one 10-minute explainer | published, linked from README | 3 d | — |

## E. Papers and credibility

| # | Work | Acceptance | Effort |
|---|---|---|---|
| E1 | arXiv preprint 1: softmax precision cliff | submitted, ID recorded | 3 d |
| E2 | arXiv preprint 2: rate-accuracy/cost ledger + BZT-R32 boundary result | submitted, ID recorded | 4 d |
| E3 | Reproducibility appendix for both (data hashes, commands, versions) | already mostly done — audit and freeze | 2 d |

## F. Business (only after A/B/C land)

| # | Work | Acceptance | Effort |
|---|---|---|---|
| F1 | **One smallsat operator pilot**: compress their real telemetry, measure their bytes | signed pilot or a written "no"; numbers from their data, not ours | 20 d + outreach |
| F2 | **Licensing decision**: MIT core + commercial support, or dual licence | a decision recorded with the reasoning | 2 d |
| F3 | **Pricing from the cost model**: the ledger's USD/year table is the price floor argument | a one-page offer with measured numbers only | 3 d |

## Order of work (next three weeks)

1. **B1 compiled encoder** — it is the single number that turns the ledger from "cheaper
   storage" into "cheaper system", and every business line depends on it.
2. **A1 + A3** — make BZT-R32 a real kernel and measure it in a real model; this is the
   flagship's honest test.
3. **D1 + E1/E2** — make the work installable and citable. Credibility is the asset.

## What this roadmap refuses to do

* Promise a valuation. Value comes from someone paying for a measured saving; the roadmap
  produces the measurement, not the cheque.
* Claim a speed or accuracy number before it is in `results/`.
* Drop an old check to make a new claim look better.
