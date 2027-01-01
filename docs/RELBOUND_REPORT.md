# RELBOUND — what does a *relative* error guarantee cost, and who else can deliver it?

**Author** Xudoyberdiyev Bekzodjon Xamroqul o'g'li (Bekzodjhon) · 2026-12-31
**Code (single source of truth)** `bekzodjhan/BZT-EC1`, `compression/loggrid.py`, PR #30
**Evidence** `archive/PHASE10_RESULTS.md` (D-01…D-09), `archive/AUDIT_FINAL.md`, this repository's
`CLAIMS.md` (C-Q11…C-Q14)

---

## 1. Question

Every lossy codec in this repository is judged by a bound. The bound in almost all of the literature
is **absolute**: `|x̂ − x| ≤ δ`. This experiment asks the other question:

> If the requirement is **relative** — `|x̂ − x| ≤ ε|x|`, so a small value must stay accurate
> relative to itself — how many bits per value does that cost, and can ZFP or block floating point
> deliver it at all?

## 2. What was built

A log-uniform codebook, `x_k = x0·(1+2ε)^k`, packed as varints and compressed with lzma. An octave
holds `ln2/(2ε)` levels instead of the `1/(2ε)` of a per-octave uniform grid.

The guarantee is checked **exactly** at encode time: the residual is compared as a `Fraction`
against `ε|x|`, the candidate level is corrected over `k−1…k+2`, and a value that would still breach
the bound is stored verbatim as an escape hatch. The guarantee therefore holds for **all** inputs.

## 3. Results — identical data, seed 20261231, N = 20 000, bound checked on every value

**A. Relative bound `ε`. ZFP is given its best possible setting for a relative target,
`tol = ε·max|x|` (its fixed-accuracy mode takes an absolute tolerance).**

| class | ε | log-grid B/value | log-grid violations | ZFP B/value | ZFP max rel. error | ZFP violations |
|---|---|---|---|---|---|---|
| log-uniform 2⁻²⁰…2²⁰ | 2⁻⁴ | 1.1616 | **0** | 0.5980 | 1.73e+10 | **17 767 (89 %)** |
| log-uniform | 2⁻⁸ | 1.6430 | **0** | 0.9940 | 7.93e+08 | **17 767 (89 %)** |
| log-uniform | 2⁻¹² | 2.4142 | **0** | 1.4388 | 5.83e+07 | **17 783 (89 %)** |
| smooth | 2⁻⁸ | 0.6098 | **0** | 1.4120 | 3.27e+00 | 1 130 (5.7 %) |
| near-integer | 2⁻⁸ | 1.1240 | **0** | 1.8328 | 7.04e+00 | 1 428 (7.1 %) |

**B. Absolute bound `δ` on data in [0,1] — the regime where ZFP and block floating point live.**

| δ | log-grid B/value (violations) | ZFP B/value | ZFP violations | bfp B/value | bfp violations |
|---|---|---|---|---|---|
| 1e−02 | 1.1214 (0) | 1.5892 | **0** | **0.8125** | **0** |
| 1e−03 | 1.1214 (8 000) | 1.9640 | **0** | **1.1875** | **0** |
| 1e−04 | 1.1214 (17 614) | 2.4640 | **0** | **1.6875** | **0** |
| 1e−05 | 1.1214 (19 623) | 2.8392 | **0** | **2.0625** | **0** |

## 4. Findings

1. **A relative guarantee is a different product, not a smaller one.** ZFP is *smaller* in every row
   of table A and *wrong* in every row: an absolute tolerance of `ε·max|x|` erases the small values,
   and the relative error reaches 10¹⁰. The two codecs are not competing on size; only one of them
   delivers what the requirement asks.
2. **On absolute bounds the ordering reverses.** This repository's own block floating point is
   cheapest (0.8125–2.0625 B/value), ZFP second (1.5892–2.8392), and the log grid is the wrong tool.
   Each codec wins in its own regime; no single winner exists.
3. **The theoretical codebook advantage is 0.5288 bits/octave** (`ln2` of every octave's codes), and
   it is *lost* at power-of-two ε in a fixed-width packing (0 bits at all 13 tested values) — it is
   paid back only by entropy coding, in 61 % of the ε band, as one whole bit.

## 5. Limitations

- One machine (AMD EPYC 9B14, 4 vCPU, 15 GB), one seed, one entropy coder (`lzma` preset 9).
- **SZ3, SPERR, MGARD are not measured** — only ZFP was installable in this environment.
- The log grid is lossy by construction and refuses `ε` that is not `2^-k`.
- Timings are reported as ranges, never as reproducible constants; determinism is claimed only for
  the decision path.

## 6. Reproduction

```bash
# the measurement lives with the code:
git clone https://github.com/bekzodjhan/BZT-EC1 && cd BZT-EC1 && git checkout feature/bzt-loggrid
python3 -m pytest tests/test_loggrid.py -q
python3 tools/loggrid_audit.py                                   # vs bfp
/workspace/project/.venv-zfp/bin/python tools/loggrid_vs_zfp.py  # vs ZFP (needs zfpy, numpy<2)

# the whole research record in this repository:
cd archive && ./RUN_ALL.sh                                       # 14/14 PASS
```

**Signed:** Bekzodjhon · 2026-12-31
