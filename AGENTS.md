# AGENTS.md

Repository notes for AI agents and contributors. Read this before touching code.

## What this is

`Bekzodjon-BZT-X-QDI` — a measurement-first research repository. Two experiments live here,
each with its own report, figures, results and tests:

| Experiment | Question | Report |
|---|---|---|
| `experiments/softmax_cliff/` | where does a probability die inside a number format? | `docs/SOFTMAX_CLIFF_REPORT.pdf` |
| `experiments/bzt_ledger/` | how many bits does BZT-2L need to reach a stated error, and what does that cost? | `docs/BZT_LEDGER_REPORT.pdf` |
| `experiments/kv_squeeze/` | quality per bit on the KV cache: our codec against int8/int4 | `docs/KV_SQUEEZE_REPORT.pdf` |
| `experiments/ai_attention/` | what does 4-byte storage cost inside a real transformer? | `docs/AI_ATTENTION_REPORT.pdf` |
| `experiments/bzt_fast/` | can the encoder be fast enough for its own saving to pay? | `docs/STAGE_REPORT_v0.4.pdf` |
| `experiments/bztr32_boundary/` | how many bits of `u = min(f, 1−f)` does each 32-bit format keep on real fractions? | `docs/BZTR32_BOUNDARY_REPORT.pdf` |

`bztqdi/` holds the formats (`formats.py`), the Decimal reference (`gold.py`), and the
BZT-2L codec vendored unchanged from the parent repository (`twolayer.py`, `container.py`).

## Commands

```bash
pip install -r requirements.txt
pip install -r requirements-bench.txt             # optional competitors (zfpy, brotli, zstandard)
python3 -m pytest experiments -q                 # 118 tests, ~5 min
python3 -m experiments.softmax_cliff.run         # -> experiments/softmax_cliff/results/
python3 -m experiments.bzt_ledger.run            # -> experiments/bzt_ledger/results/ (~2.5 min)
python3 -m experiments.bzt_ledger.charts         # -> docs/figures/
python3 -m experiments.bztr32_boundary.run       # boundary experiment (~1 s)
python3 -m experiments.bztr32_boundary.charts    # layout, curve, decision map
python3 scripts/md2pdf.py docs/BZT_LEDGER_REPORT.md docs/BZT_LEDGER_REPORT.pdf "title"
```

## Invariants

- **No randomness, ever.** Tests and the CI step grep for `random`/`np.random`/`default_rng`
  outside `tests/`. Sample sets are deterministic; corpora are fixed files pinned by SHA-256.
- **No unmeasured claim.** Every number in a report must be regenerable by one command, and
  every figure must read from `results/`, never from a hardcoded constant.
- **Limits ship with wins.** A new result is only accepted with the sentence that says where
  it stops being true (see `docs/BZT_LEDGER_REPORT.md` §5).
- **Lossless and lossy are never mixed.** BZT-2L is error-bounded; a lossless backend is a
  baseline, not a variant of the codec.
- Money is never float-multiplied in a report: `cost.py` is the only place prices enter, and
  every price is a named constant in `cost.PRICES`.

## bzt_ledger specifics

- **`zfpy` 1.0.1 crashes the interpreter.** Fixed-rate mode segfaults on the *second* call in
  one process, and mixing modes segfaults at exit. Every ZFP measurement therefore runs in its
  own child process (`zfp_worker.py`, one mode+param per process, exits via `os._exit`).
  Never import `zfpy` into the measurement process. `zfpy` is an **optional** dependency: it
  has no sdist-friendly build (needs system libzfp) and pip sometimes falls back to the
  source build, so CI installs `requirements-bench.txt` best-effort. Without it the ledger
  records the ZFP rows as skipped rather than failing, and the ZFP tests skip.
- The rate–accuracy comparison is **interpolated at equal achieved error**
  (`ledger.bits_at_error`), never compared at equal *requested* tolerance: ZFP over-delivers
  accuracy in fixed-accuracy mode, and comparing requested tolerances flatters BZT.
- Missing samples are masked and the mask is **charged to every codec equally**
  (`datasets.clean`). Bytes are always per *original* sample.
- The speed numbers are from a Python reference implementation and are labelled as such.
  Break-even is 0.26 MB/s against ZFP; do not quote the asymptote (≈ 50 % cheaper) without
  saying which encoder speed it assumes.
- `data/` is 2.1 MB of real data (SGP4 trajectories + NASA OMNI2) and therefore committed.
  Do not add anything bigger without a reason that survives review.

## the bit law (WP-2)

- `experiments/bit_law/model.py` is the only place that predicts a stream size. It must stay in
  step with the formats: the constants are the formats' own fields (1 side bit, 5 exponent bits,
  `mbits >= 2`, 16 B/block hull, **10 B/block flat**, 46 B per stream).
- **Units differ by codec.** `twolayer` takes `tau` relative to the channel span; `flat` takes it
  absolute. Comparing the two directly is how the first version of this law was off by 2.7 bits.
- **Hull width law**: `w = 6 + max(2, ceil(log2(M(B)/(tau*S))) - 2)` with
  `M(B) = max_i d_i * rng_b` computed from the data. `M` is a max over the channel, not a mean
  over blocks: the encoder's guarantee is a channel-wide max.
- **Flat law is exact**: `sum_b [80 + 8*ceil(count_b*bits_b/8)] / n`, `bits_b` clamped to 16.
  If you change `flat.HEADER`, update `FLAT_HEADER_BITS` or the law silently drifts by 16/B.
- **Floor**: `8 + 128/B + 368/n` (8 = 1 + 5 + 2). The 8.97 pinned by
  `test_hull_floor_is_structural` is 8 + 0.25 + 0.72 at B = 512, n = 512.
- **No universal optimal block.** `B* = h*ln2/alpha` is a continuum approximation; `alpha` spans
  0.15..1.02 across the six objects, so `B*` spans 87..573, and the discrete optimum can sit two
  octaves away (ISS: 218 vs 2048). Quote the discrete argmin of the law, never the closed form.
- **"Optimal block 128" is a distortion claim, not a bit claim** (KV sweep: 192 is 0.06 bits
  smaller and 7 % worse KL). Choosing B for quality belongs to WP-3.

## random access (v0.13, WP-1)

- `bztqdi/blockindex.py` is the only place that knows how to read one block. `parse()` reads the
  header geometry without decoding a value; `BlockReader` parses once and serves `block(i)`;
  `decode_block(blob, i)` is the one-shot wrapper and pays the parse every call.
- **The base layer needs no index.** With `planes=True`, block `i` sits at
  `[p*n + i*block, ...)` in each of the `width` bit planes, so `width*ceil(block/8)` bytes suffice.
  Do not add an offset table for the base layer; it would be dead weight.
- **v2 only changes the residual layer** (`encode_indexed`): residuals are grouped per block,
  each chunk is `varint(count) + varints(block-relative index) + u32 codes`, and the chunk lengths
  form a varint index. Cost measured at **+2 B/block, +0.134 % bits**; on 4 of 102 channels v2 is
  smaller than v1 because block-relative indices need shorter varints.
- **v1 is frozen.** `encode()` still writes v1 bytes; `test_v1_bytes_are_unchanged` re-derives the
  60 sha256 hashes. Never make `encode_indexed` the default.
- **Block reads do not verify the CRC by default**: the checksum covers the whole stream, so
  verifying it defeats random access. `BlockReader(blob, verify_crc=True)` and `decode()` do verify.
  A corrupted index is caught either by the length-sum check or by the per-chunk count check.
- **Use `BlockReader` only when `nblocks >= 8`.** Measured: on `n >= 20 000` a block read costs
  17.8 % of a full decode; on `n < 2 000` it costs 106.6 % (the search picks 1-2 blocks for density).
- **Granularity costs bits**: OMNI2 V_sw, block 128 -> 8192 moves 15.00 -> 14.02 bits/value and
  the touched stream 1.0 % -> 9.4 %. Quote both sides or neither.
- `flat` is block-contiguous already: `flat_decode_block` needs no index and costs 16 % of a full
  decode (median over 68 streams).

## the speed strike (v0.12)

- `bztqdi/twolayer.py`: `encode()` is a thin wrapper over `_encode_ex()`, which also returns the
  worst error a decoder will see. The search prunes on that number; `encode_best` still decodes
  the one stream it ships. Do not remove that final decode.
- `_put_varints` / `_get_varints` are the vectorised LEB128 for residual indices (the old loop was
  one Python call per value, twice per candidate). `_put_varint` / `_get_varint` stay for callers
  and tests; both pairs must produce the same bytes.
- `encode_best` memoises `(block, bits, residual)`, hot-starts the width bisection from the
  previous block, and never tries a residual layer at or above the residual-free width.
- `experiments/bzt_ledger/results/encode_hashes.json` is the sha256 fixture: 60 real channels,
  pinned by `test_search_bytes_are_unchanged`. Any optimisation must keep those hashes.
- Measured: search 0.298 -> 0.044 s on ISS X at 1e-3 (6.8x, identical bytes). Container end to end
  only 1.37x because the default path scores every candidate with lzma6; `fast=True` scores by raw
  size and is **26.7x faster for +6.9 % bits** (median +4.1 %), still 18/18 rows ahead of zfp at
  1.35x - 7.49x. `results/fast_path.json`, `test_fast_path_is_pinned`.

## the measured win (v0.11)

- `experiments/bzt_ledger/tune.py` searches block sets (512..16384, 64..4096, 64..16384) x
  container backends per object and target, keeps only configurations whose **decoded** worst
  error is within the target, and writes `results/tuned.json` incrementally (resumable).
- Result, pinned by `test_tuning_is_pinned`: 18/18 rows ahead of zfp, 1.38x - 7.35x; aggregate
  95.93 bits against zfp's 223.84 (57.1 %). Tuning itself buys 4.6 % (max 28.3 %).
- The lever that works is the **small** block set, chosen in 8 of 18 rows, always on jumpy
  channels. `lzma6` wins every row; `zlib9` never does.
- Speed is zfp's: encode 2749x slower (Python), decode 3.1x slower. Say both in the same table.
- OMNI2 carries 1771 non-finite fill values; the codec refuses them, so they are masked before
  encoding and the count is recorded per row.

## the KV line is closed (v0.10)

- The cache frontier is a file, not a claim: `experiments/kv_squeeze/results/{quality,sweep,
  mixed,bound,telemetry_flat}.json|csv`. At six bits int6 wins (1.27e-3 at 512, 1.65e-3 at
  1024); our best is 3.57e-3. Do not publish a cache claim that does not beat those files.
- Asymmetric K/V precision does not work here: values gain 3x more per bit at the margin, but
  removing a bit from keys costs more than that. Same non-additivity as the layer allocator.
- `flat` is a narrow tool: it beats zfp only on a smooth object (5/18 rows) and loses to the hull
  code everywhere except below the hull's 9-bit floor. Telemetry stays BZT-2L's business.
- `flat.encode_channel` refuses NaN/inf now; OMNI2's fill values are what exposed it.

## the harness bug (v0.5 - v0.8) and what it taught

- `GPT2.forward` applies `kv_store` **before** the attention scores. It used to be after, so
  quantised keys were paid for and never used; every KL from v0.5 to v0.8 was values-only.
  `experiments/ai_attention/tests/test_kv_ordering.py` makes that unrepeatable: zero the keys
  and the logits must move.
- A metric that returns **exactly zero** twelve times is a bug, not a finding.
- Allocation is exhausted: per-layer KL is not additive (sum of best gains predicted -5.39e-3,
  measured +1.19e-3), so uniform is a local optimum. Do not re-run an allocator without a new
  quantiser underneath it.
- Per-value bounds do not predict attention damage: int8 states the tighter bound and has the
  worse measured worst case (score error 3.2x, row drift 1.8x). Report both, claim neither alone.
- `docs/FORMAT_V1.md` is frozen; `experiments/robustness/vectors.py` holds an independent
  decoder for its 20 vectors. Change the spec only by adding a v2.

## robustness and the shipped recipe

- `experiments/robustness/fuzz.py` uses a hand-written xorshift64*, never `random`: the CI rule
  forbids an RNG in non-test code, and a seeded mutation stream is reproducible anyway.
- `flat` has **no integrity check by default**: 74 % of corrupted streams decode silently. Pass
  `checksum=True` when a stream crosses a boundary (4 bytes per channel); `fast2l` and the
  container already carry their own checks.
- `bztqdi/stable.py` is the only correct way to keep a residual: store `log q`, recover with
  `expm1`. Never compute `1 - p` in a narrow format and call the result a gradient.
- Roadmap statuses live in `docs/ROADMAP_CLOSURE.md`; when an item changes state, update that
  table rather than adding a new one.

## kv_squeeze specifics (the correction)

- `bztqdi/flat.py` is the block-uniform mode: 8 header bytes per 64 values, `bits` chosen from
  the tolerance, packed bitstream. Its bound is `|x - x_hat| <= tol * block_span`.
- The hull codec (`twolayer`) has a **structural floor near 9 bits/value** (side + 5 exponent +
  >=3 mantissa); do not promise low-bit KV compression with it. `test_hull_floor_is_structural`
  keeps that honest.
- int8 per-channel beats the hull codec on a KV cache at equal quality. That is measured and
  pinned in `test_kv_quality_claim_is_pinned`; do not "fix" the report to say otherwise.
- Query-weighted allocation (`qalloc`) bought nothing on this cache (0.03 bits, identical KL).
  It stays in `variants.py` as a measured negative result.
- Block size is a real lever at low bit counts (64 -> 192 is 2.1x better KL at six bits); the
  format refuses blocks above 255 because the block count is a uint8.
- Percentile clipping (`flat.encode_channel(..., clip=...)`) made quality worse at every block
  tested. It stays because it is measured and because `outlier_fraction()` reports the coverage
  it costs; do not enable it by default.
- Per-tensor allocation from local sensitivity is **not** a valid allocator: it extrapolates a
  derivative measured at 1e-2 over a 4x range where the softmax saturates (KL 2.85 / 2.54e-2
  against 2.96e-3 for uniform). End-to-end sensitivity is the roadmap fix.

## ai_attention specifics (GPT-2, numpy)

- `data/gpt2/` (548 MB) is downloaded, never committed. Model tests skip without it; the pinned
  claims read `results/*.csv`, which are committed.
- The forward is float64 numpy on purpose: it is the reference for a *storage* question. Never
  turn it into a throughput claim about inference.
- `test_model_perplexity_is_in_the_published_band` (2..5 nats) is the canary for a broken
  forward pass — a wrong attention orientation or a missing LayerNorm fails it immediately.
- The verdict on attention maps is **negative for BZT-R32** (posit32 is 7-20x better) and pinned
  by `test_attention_map_claim_is_pinned`. Do not soften it; the KV-cache win is the AI result.
- `kv.quantise_block` uses `fast2l` per channel with block sizes <= T, because the container's
  default block list starts at 512 and a 256-token cache has none of them.

## bzt_fast specifics (the vectorised encoder)

- `bztqdi/fast2l.py` must stay **byte-identical** to `bztqdi/twolayer.py` for the same input and
  tolerance, including the residual layer. `identity()` in `experiments/bzt_fast/run.py` checks
  102 configurations; a mismatch is a bug, not a tolerance.
- Candidate scoring must replicate the reference's *decision*, which means: residualised values
  are scored by their post-bzt32 error (the reference verifies after decoding), and ties keep
  the earlier candidate. Getting either wrong changes the bytes.
- The prune (`base size >= best -> break`) is sound because the residual layer only adds bytes.
  Do not "improve" it with a heuristic.
- `container.encode_object(..., fast=True)` ranks candidates by raw size, not LZMA size, so it
  can be up to ~8 % larger. That is the documented trade-off; the default path is unchanged.
- Never quote the fast-path speed without the machine: `results/meta.json` records platform and
  versions next to the numbers.

## bztr32_boundary specifics

- The metric is `bits = log2(u / |û − u|)` with `u = min(f, 1−f)`, capped at 0 and at the
  format's significand width. Never report a format's bits without the cap: an exact
  round-trip would otherwise "keep" 60 bits.
- The dashed theory line is a **one-ulp floor** (`log2(u) + p`), not a fit. Measured points
  sit 1-2 bits above it; a point *below* it by more than a bit means a bug.
- posit32 wins in the middle (`u ≥ 0.05`) and the report says so — `test_headline_numbers_are_pinned`
  fails if that stops being true. Do not "fix" the test by loosening the claim.
- Fraction channels come from the same hashed corpus as the ledger; `coverage` uses
  `np.isfinite` (the OMNI2 gaps are NaN, not 0.0 — a `> 0` test silently reports 46 %).

## Adding an experiment

Create `experiments/<name>/{run.py,charts.py,results/}`, write the report to
`docs/<NAME>_REPORT.md`, add a `tests/` suite that pins the claims the report makes, and add a
CI step that re-runs it and asserts one or two headline numbers. A figure that cannot be
regenerated from `results/` is a bug.
