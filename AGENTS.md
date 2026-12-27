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
python3 -m pytest experiments -q                 # 329 tests, ~40 s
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
- **Every ratio states its protocol, and every table is checked against `results/`.**
  A comparison is only fair at the same stage on both sides: an entropy backend applied to one
  codec and not the other is not a win, and a per-element exponent counted for one format and
  given away for the other is not a bit count (`experiments/byte_table/packed_rel.py` is the
  file-based answer for the relative store). `test_the_readme_tables_match_the_results` parses
  the byte-table rows in both READMEs and fails when a hand-edited number drifts from the JSON.
- **One results file, one producer.** `results/*.json` is written by a single module; if a row
  needs a second script, fold it into that module instead (the byte table used to need
  `add_5bit.py`, which silently left the JSON in a half-written state).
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

## the attention metric (WP-3)

- `experiments/attention_metric/` measures 73 728 attention rows and says the row damage is set by
  the **coherent score error** `E = max_i |e_i|` (the error times the value norm), not by the
  stated per-value bound. `spearman(KL, E)` is 0.748 for int8 against 0.348 for flat.
- **A stated bound orders stores backwards.** int8 looks 3.10x safer per value (0.0524 against
  0.0169) and is 3.03x worse in KL (2.348e-3 against 7.757e-4). Never quote a per-value bound as a
  quality claim; quote KL on rows.
- Pinsker (`KL >= ||p-q||_1^2/2`) and the shift lemma were checked, not assumed: 0 violations in
  both stores, median slack 1.65x. Report the slack; the inequality is loose, not decorative.
- Row-shift invariance is what lets a store be used without recalibration, and it is the reason
  `exp/dot` is the wrong plane to compress.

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

## additivity (WP-4)

- `experiments/additivity/results/per_group.json` holds, for every one of the 24 (layer, kind)
  groups, the end-to-end KL at 5, 6 and 7 bits with only that group quantised. Re-run with
  `python3 -m experiments.additivity.run` (72 forward passes, ~18 min; it resumes).
- **KL is convex in bits here**: removing a bit costs 3.0-7.7x (median 4.4x) what adding one
  gains, in 24 of 24 groups. Any allocator must price both sides; a one-sided gain probe
  mis-allocates by construction. The recorded failure (+1.19e-3 KL against uniform) is predicted
  to +1.48e-3 by summing costs on the lowered half and gains on the raised half.
- **Layers amplify but that is not the main story**: `sum_g KL_g(6)` is 0.886x the joint KL
  (kappa = 1.13). Quote kappa, but do not blame the allocator's loss on it — 13 % is not 100 %.
- The allocator in `alloc_e2e.py` raised the top half by one-sided gain;
  `test_the_allocator_chose_by_gain_alone` pins that so the mistake stays visible.

## break-even (WP-5)

- `experiments/breakeven/model.py` is the closed form for "how slow may the encoder be":
  `v_be = 8/(8/(v_rival*1e6) + (b_rival-b_bzt)/8*P_byte/(P_cpu/3600))/1e6`. It reproduces the
  pinned 0.256651 MB/s in `cost_fast.json`; a test fails if the two ever disagree by > 1e-4.
- **The bar is scale-free**: storage, egress and CPU all scale with samples, so the break-even
  speed does not depend on fleet size; only the dollar saving does ($0.58 -> $579.84 over the
  three workloads). Do not quote a break-even "for a constellation" — it is per value.
- Elasticities are exact and worth quoting instead of re-deriving: CPU price +1.00, storage
  -0.43, egress -0.57, `bits_rival` -2.01, `bits_bzt` +1.01, rival speed +0.0008 (negligible).
- The model assumes one encode, list prices, 12-month retention and 4 passes/year. Re-encoding
  divides the bar; contract prices belong in `PRICES`, not in a new script.

## the formal bound (WP-6)

- `proofs/round_bound.py` is the only machine-checked claim in the repo:
  `python -m proofs.round_bound` must print `PROOF OK`, and CI runs it. A `sat` or `unknown` is a
  failure, never a pass.
- **The level count must be an integer.** Z3 finds a counter-example without it
  (`n = 3/2, y = 3/2, c = 2`), so `n = 2**bits - 1` is a hypothesis, not a detail.
- **`flat`'s promise is `tol*span + header_slack(lo, hi)`**, not `tol*span`: the header stores
  `lo` and `hi` as float32. Use `flat.stated_bound(lo, hi, tol)` when quoting a bound and
  `flat.bound_reachable(lo, hi, tol)` before encoding. The naive bound is false on real data
  (Voyager-1 `VY` at 1e-4: promised 5.4e-9, delivered 2.7e-5) and a test keeps it false.
- The taper half of the hull code is proved for `k in 1..32`, `m in {2,3,7,15,31}`; the float32
  and float64 terms are analytic bounds only (see the PROOF GAP in `docs/FORMAL_BOUND.md`).

## prior art (WP-7)

- `experiments/prior_art/sources.json` is the only place a citation may live; `run.py` generates
  `docs/PRIOR_ART.md` from it, so the table cannot drift from the checked list.
  `check_sources.py` re-fetches every URL (arXiv API for IDs, DOI for journals) and must be run by
  hand after edits.
- **Never invent a URL.** Every row carries `verified` (date + method). The test suite checks shape
  and honesty, not the network; a stale link is found by running the checker.
- **The honest count is 10 KNOWN / 6 PARTLY NEW / 0 NEW.** Block-floating-point, error-bounded
  compression, tapered exponents, 6-bit KV, Pinsker and formal FP bounds all belong to someone
  else; `docs/PRIOR_ART.md` section 4 lists what this repo must stop claiming.
- When adding a claim to a report, add the closest prior art first. If there is none, say so
  explicitly — "no prior art found" is a claim that needs the same evidence as any other.

## synthesis and quality (v0.13)

- `docs/SYNTHESIS.md` is the entry point: seven claims with evidence and boundaries, five
  refusals, the five strongest objections, and eight open problems each with the measurement that
  would settle it. `experiments/synthesis/tests/test_consistency.py` recomputes every headline
  number from the JSON it came from, so the report cannot drift from the data.
- **Coverage is a claim too**: 86 % of `bztqdi/` (container 74 %, blockindex 78 %, flat 98 %).
  Run `python3 -m pytest experiments -q --cov=bztqdi --cov-report=term-missing` before claiming a
  module is tested.
- Two defects found by the v0.13 deep pass and fixed with tests: `encode_object(backend=...)`
  raised `KeyError` instead of `ValueError`, and `encode_best` could not encode a channel shorter
  than the smallest candidate block at any tolerance (it now uses a block of the channel's own
  length; n = 1..511 measured against the bound).
- `parse` in `blockindex` is a header probe: a stream whose base layer fits parses even when the
  tail is truncated, and the decoder is what refuses it (checksum). Do not "fix" parse to reject
  that — the split is deliberate and pinned by `test_index_contract.py`.

## the two-sided allocator (WP-8, v0.14)

- `experiments/allocator/` holds the exact solver (`margins.dp_allocate`, verified against brute
  force), the closed form (`margins.closed_form`: `b_g = (log2(gamma_g A_g) - log2 lambda)/gamma_g`),
  and the measured comparison of three 132-bit plans against uniform 6 (144) and uniform 5 (120).
- **The measured result is a flat optimum**: all three selective plans land within 4.4 % of each
  other, the DP's predicted 0.5 % edge reversed in measurement, and the first-order model's error
  (1.6-3.5 % on sparse plans, 7.4-11.5 % on dense ones) is larger than the plan differences. Do not
  claim an ordering below ~5 %; `test_measured.py` pins the defeat so nobody "fixes" the data.
- `results/tolerances.json` caches the bits->tolerance calibration; delete it to recalibrate. The
  run is ~40 s with the cache, ~6 min without.
- The cost sign convention is load-bearing: `cost = kl[5] - kl[6]` (damage of lowering). A flipped
  sign silently turns water-filling into anti-water-filling and made an early run report an
  eight-fold win that did not exist.

## the flat header contract (WP-9, v0.14)

- `flat.encode_channel(x, tol)` takes an **absolute** tolerance (`bits = log2(span/tol)`); the
  contract is `flat.stated_bound(lo, hi, tol)`, not `tol` and never `tol*span`. The old `tol*span`
  phrasing in the docs was a unit error: on Voyager VY it is 1.9e4x stricter than the encoder ever
  promised. `relative_bound`/`relative_bits` state what a relative contract would cost.
- `stated_bound` = `|dlo| + |d(hi-lo)| + 0.5(span + |d(hi-lo)|)/(2**bits - 1)`. Do not "simplify"
  it back to `max(|dlo|, |dhi|)`: opposite-sign rounding then understates by up to 3x (measured on
  10 377 of 20 859 corpus blocks, up to 2.72x). `test_opposite_sign_rounding_breaks_the_old_bound`
  pins the counter-example.
- `bound_reachable` answers the absolute question (`stated_bound <= tol`). The two real limits are
  the 16-bit cap (8 673 blocks) and the header term on large-offset channels (up to 1006 counts);
  both are reported by `stated_bound` instead of being hidden.
- `twolayer` and the indexed format store `lo`/`hi` as float64, so their header term is zero.
  `experiments/header/` re-runs the census (~90 s).

## formats: posit reference and BZT-D (v0.15)

- The vendored posit reference had four defects, all fixed and pinned: negatives were encoded by
  shifting the sign into the payload (every negative round-tripped positive), code 0 decoded as
  4.7e-38, the encoder refused the extremes the decoder accepts (`encode(decode(c))` must be `c`),
  and the decoder rounded through float64, which capped every format at 53 bits.
  `posit_decode_exact` returns a `Fraction`; use it for any 64-bit comparison.
- `bztd_encode/decode` is **BZT-D**: `f` in [0,1] is stored as `+d` for `f <= 1/2` and `-d` for
  `f > 1/2`, `d = min(f, 1-f)`, with the sign bit carrying the hull side. `f = 1` maps to `-minpos`
  because a posit has one zero. Never compare formats on `u_bits` alone: it is symmetric in
  `f` and `1-f`, so a decoder that loses the side scores perfectly. `experiments/head_to_head/`
  reports `value_err` and `side_flip` next to it.
- On float64 inputs a 64-bit comparison is vacuous (the input is the answer); `rational_probe`
  in the same experiment separates 53-bit from 62-bit formats with exact rationals.

## distance arithmetic (v0.16)

- `bztqdi/bztd_math.py` is the arithmetic half of BZT-D. The Bernoulli KL depends only on the
  distances: `KL(p||q) = d_p log(d_p/d_q) + (1-d_p)(log1p(-d_p) - log1p(-d_q))`. It is invariant
  under complementing both arguments; do not "simplify" it back to `p log(p/q) + ...`.
- The rewrite rule is mechanical: `1-f -> d` (flag flip), `log f -> log1p(-d)` for `f = 1-d`,
  `f/(1-f) -> (1-d)/d`, `f union g -> 1 - d_f d_g`. Any expression that forms `1-f` as a value
  loses the tail at 32 bits, no matter which format stored `f`.
- Storage alone is not the contribution: `bztd32` with the value-first formula measures exactly
  like float32 (`test_the_storage_alone_does_not_help`). Report the pair.
- Honest cost: for `logit`/`odds` in the representable regime the value-first form is up to 4x
  more accurate (one log instead of two). `test_the_value_first_form_is_competitive_while_it_lasts`
  pins both sides of that boundary.
- Everything in `experiments/bztd_arithmetic/` is deterministic: inputs are `2**-k`, `sin`,
  golden-ratio fractions. No RNG, and a test asserts it.

## the Bekzodjon bound (v0.18)

- `bztqdi/distance_bound.py`: for a row `p` and its store `q`, `KL = sum (p-q)^2/(2p) + O(d^3)`
  because the linear term cancels (`sum delta = 0`); strict form `KL <= sum (p-q)^2/p` while
  `|p-q| <= p/2`. The leading term is the classical chi-square relation: do not present it as new
  mathematics.
- Consequence that matters: an absolute per-value promise `u` promises `u^2 sum 1/(2p)`, which is
  unbounded as `p -> 0`. That is why ranking stores by a stated absolute bound orders them
  backwards. Rank by `sum delta^2/p`.
- `kl_categorical` is hybrid on purpose: distance form for `p >= 1/2`, value form below it. One
  coordinate for both halves returns `-inf - -inf = nan` on a 1e-20 tail.
- `experiments/kv_bound/` reuses the GPT-2 attention pipeline from `kv_squeeze`; the test reads
  `results/kv_bound.json` only. A row store spends bits per probability, a key store per key value:
  say so when comparing.

## bound-driven bit allocation (v0.19)

- `bztqdi/bound_alloc.py`: `c_i = d^2/(2p)`, water filling `b_i = 1/2 log2 c_i + const`. Bits go to
  the *tail*, not the head: an `amax` scale (protect the largest) buys nothing on KL. Do not
  "fix" the rule to protect large values.
- `round_trip_row` applies one `floor` (1e-12) to every store: a positive mass stored as zero makes
  the KL infinite and infinities cannot be ranked. Keep the floor identical across allocations.
- `kl_categorical` returns `+inf` when a positive mass is stored as zero; do not silently drop
  non-finite terms, that is how a KL turns negative.
- Mixed-precision KV is prior art (KIVI, KVQuant). The claim is the allocation rule and its
  measurement, never the idea of spending bits unevenly.

## span rule (v0.20.1)

- An integer-bit allocation can only help if the log2 span of its weights exceeds ~1 bit. Row
  weights `d^2/(2p)` span ~13 bits (allocation pays 99x); channel weights
  `sum_rows Var_p(q_.c)` span 0.68 bits (one unique value -> the allocation is a no-op).
  Measure the span before claiming an allocation win.
- `experiments/closed_loop/`: calibration is over *rows* only (`probs[:CALIB]`); the key axis spans
  the whole sequence (`q[h]`, never `q[h][:CALIB]`). Slicing the key axis was a real bug that made
  the weights look wide and the allocation lose.
- The derived second-order channel sensitivity is `Var_p(q_.c)` (the linear term cancels because p
  is normalised), not `p(1-p)q^2`.
