# Final audit — everything produced in this programme

**Auditor** AI agent (OpenHands), on behalf of **Bekzodjhon** · **Date** 2026-12-31
**Scope** 13 documents, 12 experiment scripts, 1 repository package (`BZT-EC1`), 2 external
dependencies (z3, libtakum).
**Method** re-execute every script (`./RUN_ALL.sh`), recompute every load-bearing number, diff the
documents against the fresh output, and attack the package at its edges.

---

## 1. Verification log (what was actually re-run, and what it proved)

| check | result |
|---|---|
| `RUN_ALL.sh` — 12 archive experiments + package tests + audit tool | **14/14 PASS** |
| `BZT-EC1` full test suite with the new package | **518 passed** |
| takum32 sweep rebuilt from source (`phase6/takum_sweep.c`) | **reproduced every digit**: 2 147 483 648 distinct values, 510 octaves, `u = 2⁻²¹`, `u[1,2) = 2⁻²⁸`, `M = 2²⁴`, `u·M = 8`, `η = 0.0863`, 3.534 bits from the frontier |
| log-grid: escape-hatch claim (`exceptions = 0`) | **verified** on 16 (class, ε) cells, N = 20 000 |
| log-grid: bytes/value table in `docs/BZT_LOGRID.md` | **matches the fresh run to 4 decimals** |
| log-grid: values below the codebook base | **hatch used, 0 violations** |
| log-grid: ε edge cases (`2⁻¹`, `2⁰`, non-power-of-two) | accepted / rejected as documented |
| log-grid: header round-trip for ε = 2⁻¹…2⁻²⁰ | **all within bound** |

## 2. Errors found and fixed

| # | finding | severity | fix |
|---|---|---|---|
| **A-1** | `PHASE10_RESULTS.md` said "0 violations in all **50** reported cells"; the sweep has 25 (class, ε) cells = **100 arm runs** | number wrong | corrected to 25 cells / 100 runs |
| **A-2** | float32 range quoted as **3.31–3.96 B/value** in `PHASE10` and `REPORT`; the table's actual range is **2.863–3.957** (the 2.863 is the smooth class) | number wrong | corrected in both documents and in the D-05 claim |
| **A-3** | "**30×** less than float32" on smooth data; 2.863/0.120 = **23.9×** | number wrong | corrected in both documents |
| **A-4** | `PHASE8` (1.5445 B/value) and `PHASE10` (1.6330) both describe "log-uniform at ε = 2⁻⁸" but use **different corpora** (Phase 8 = mixture, Phase 10 = pure class) — a reader could read this as a contradiction | ambiguity | explicit data note added at the head of `PHASE10_RESULTS.md` |
| **A-5** | the takum32 harness existed **only in `/tmp`** and was lost when the sandbox cleaned it — the Phase 6 numbers were **not reproducible from the archive** | reproducibility gap | harness restored as `phase6/takum_sweep.c` + `phase6/README.md`; rebuilt and re-run; output stored in `phase6/takum_sweep.out` |
| **A-6** | `docs/BZT_LOGRID.md` did not state the container's **fixed overhead** (24-byte header + lzma framing ≈ 60 bytes), so a 2-value input shows 42 B/value | missing caveat | overhead note added |
| **A-7** | `discovery/` is **not under version control**; a future `git clean` would delete the whole archive | risk, not an error | recorded here as an open recommendation (§4) |

**Not errors, checked and left alone:** the H32 codec's `±0` tie (documented in `PHASE5`), the A21H
`n = 0` non-canonical ring codes (documented as defect F-S2 in the repository's own spec), the
`ceil()` loss of the 0.5288-bit advantage at power-of-two ε (a finding, D-01).

## 3. Errors found in *code* during this programme (cumulative, all caught before reporting)

13 in the research archive (`PHASE2_3` ×2, `PHASE4` ×4, `PHASE5` ×2, `PHASE8` ×2, `PHASE9` ×2,
`PHASE10` ×1) and 3 in the delivered package (test assertions that demanded exactness from a lossy
codec; a `list.append((a, b))` arity bug; and a **zero/`k=0` code collision** that decoded `-0.0` as
`+2⁻³⁰`). Every one was caught by an assertion, a cross-path comparison, or a test — none reached a
reported number.

## 4. Open recommendation (not blocking)

`discovery/` should be versioned. It is 13 documents plus 12 scripts and represents the entire
research record; the only copy is this sandbox. Suggested: `git init` inside it and push to a
`BZT-Research-Archive` repository, or copy it into `BZT-EC1/docs/research/`.

## 5. Verdict

**Ready.** Every experiment re-runs from `./RUN_ALL.sh` in under 45 s (the takum sweep, 6.5 min, is
separate because it needs a C build). Every load-bearing number in the documents was either
recomputed here or is explicitly marked as measured-once with its harness preserved. The seven
document-level defects above are fixed. The delivered package passes its own tests and the
repository's full suite.

**Signed:** Bekzodjhon · 2026-12-31
