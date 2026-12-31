# Open gaps (state: 2026-12-27)

Re-checked against `main` after the history was rewritten: Q1 (a packed file for the `token`
store) and Q5 (unpinned library versions) are still open — `experiments/packed_format` covers the
BFP and microfloat formats, not the `rel`/`token` stores, and no results file records the library
versions it was produced with. The other rows stand as written.

The queue for the next rounds. Each row: **what is wrong → what it costs → next step → how it
is verified**. A closed row stays here with `done` and the reason, so the record is not lost.

## Measurement protocol

| # | Gap | Why it matters | Next step | Verify | State |
|---|---|---|---|---|---|
| Q1 | Only the `rel` store has a packed file. `token 5` (the "33 % of fp16" row) is still a *model* number | the product claim has no file behind it; the same defect that broke WP-24 is still open for `token` | pack the per-channel bit widths too (a 4-bit width per channel in the header, then the same `packed_rel` payload) | a new row `token 4 total packed` in `byte_table.json`, `kind: file` | open |
| Q2 | The exponent is a **fixed** 5-bit field per vector (`E` in the header) | a gamma or rice code would be cheaper on flat vectors and is the obvious next experiment; `E = 5` is measured, not optimal | add `encode_gamma()` to `packed_rel.py`, compare bytes at equal top-1 | bit/element column for a fourth packed row | open |
| Q3 | int8 is compared **raw only**; its LZMA/brotli size is not measured | the symmetric-protocol rule cuts both ways: int8 could also shrink, and then the gap widens | compress `amax_store` codes with the same backends | `amax 8 total` gets `*_packed` rows | open |
| Q4 | One corpus (ALICE, 663 tokens), one model (GPT-2 124M), one probe | every byte-table number inherits that | run the same table on ALICE_LONG and on a second checkpoint (distilgpt2, 82 M parameters) | `results/byte_table_long.json`, `byte_table_distil.json` | open |
| Q5 | Every number is unpinned against library versions (CI installs latest `numpy`, `zfpy`, …) | a numpy update changes a size and no test notices | write `lib_versions` into each results JSON and fail CI on an unexpected change | `tools/ci_versions.py` diff | open |
| Q6 | Tests pin *conclusions* (`assert int8 wins`), not the exact bytes | a slow drift can flip a conclusion before a test notices | assert `bits_per_element` to 2 decimals for every row, as `test_the_readme_tables_match_the_results` does for the README | parametrised test over `byte_table.json` | open |

## Experiments that are one text away from being a claim

| # | Gap | Why it matters | Next step | Verify | State |
|---|---|---|---|---|---|
| Q7 | `kv_squeeze`, `ai_attention` measure quality but not **latency**; the papers say so | a KV store that is cheaper but 3x slower decode is not shippable | time decode per element with the same protocol as `bzt_fast` | `results/kv_speed.csv` | open |
| Q8 | `bf16/posit32` numbers come from a scalar Python reference | "accuracy measured, speed not" is honest but incomplete | vectorise posit32 or drop the speed column entirely | — | open |
| Q9 | `experiments/robustness` fuzzes 100 k streams in the report, 6 k in CI | the report's confidence is not what CI enforces | raise CI count to 100 k on the weekly schedule only | `schedule:` job | open |
| Q10 | The ZFP child-process workaround (`zfp_worker.py`, `os._exit`) is load-bearing and undocumented in CI logs | if `zfpy` ever stops segfaulting, the workaround hides a regression; if it changes, rows silently skip | record `zfp_mode: worker|inproc` in results | results JSON field | open |

## Docs and provenance

| # | Gap | Why it matters | Next step | Verify | State |
|---|---|---|---|---|---|
| Q11 | `README.md` and `README.uz.md` share the byte table by hand-maintained duplication (only byte_table is checked) | any other number in the two READMEs can drift | render both tables from one function, like `bztx.render_tables` does | a marker-based test in `tests/` | open |
| Q12 | `docs/AI_ATTENTION_REPORT.md` etc. are hand-built PDFs; nothing regenerates them in CI | md and PDF diverge | `scripts/md2pdf.py` in CI + hash check | `sha256sum docs/*.pdf` | open |
| Q13 | Lint: 96 items repo-wide (style only: RUF100, I001, F401, B023 in figure scripts) | noise hides a real defect | `per-file-ignores` for the `charts.py`/figure scripts and `tools/` | `python3 -m ruff check .` | open |

## Rule this round produced

A new algorithm is not finished when it is faster; it is finished when a **file** exists, a
**test** re-derives its size, and a **gap row** says where it stops being true. Anything less is
a new claim, and a new claim is new debt.
