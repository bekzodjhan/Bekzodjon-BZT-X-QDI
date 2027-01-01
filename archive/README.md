# BZT Research Archive

Research record for the BZT programme — **Bekzodjhon** (Xudoyberdiyev Bekzodjon Xamroqul o'g'li).
Every experiment here is deterministic, seeded, and re-runnable with:

```bash
./RUN_ALL.sh          # 12 archive experiments + the BZT-EC1 package checks -> ALL PASS
```

Two interpreters are used: a plain venv for pure Python and a `z3` venv for the SMT proofs
(`phase5/verify.py`, `phase5/verify3.py`). The takum32 sweep is a separate C build (`phase6/README.md`,
~6.5 min).

## Index

| file | content |
|---|---|
| `REPORT.md` | the technical report (v1.5): abstract, related work, Theorem 1, results, negative results, 15 self-caught errors, claims register, limitations, reproduction |
| `AUDIT_FINAL.md` | final audit: 7 document-level findings, all fixed or documented; verification log |
| `RESEARCH_PLAN.md` | problem landscape (18 problems), 5 hypotheses, 38 prior-art searches, status updates |
| `PROTOCOL.md` (in `phase8/`) | the common measurement protocol every number obeys |
| `PHASE2_3_REPORT.md` | prior art + the conservation identity + the refutation of the additive three-way law |
| `PHASE4_RESULTS.md` | exact 8-bit experiment: structure costs 0.4658 → 0.5288 bits; dyadic staircase ≤ 0.027 bits |
| `PHASE5_RESULTS.md` | H32 codec verification (z3 V1–V8) + findings F1 (a class bit = 25 % of code space) and F2 (monotonicity forces the class assignment) |
| `PHASE6_RESULTS.md` | takum32 externally validated: 510 octaves, u = 2⁻²¹ global / 2⁻²⁸ on [1,2), 100 % finite codes |
| `PHASE7_RESULTS.md` | A21H v1.4 measured independently: 16/16 golden vectors, 0/200 000 mismatches; u = 2⁻¹⁸·⁵⁸, near-integer 2⁻⁵⁰ |
| `PHASE8_RESULTS.md` | compression: the varint+lzma bug that killed the process, and the first measured win |
| `PHASE9_RESULTS.md` | algebra (Bareiss wins, my modular hypothesis lost) and spatial (float wrong on 19.4 % of near-degenerate triples) |
| `PHASE10_RESULTS.md` | compression deepened: 25 cells, log codebook wins 23; the hybrid idea refuted 0/25 |
| `PLAN_REMAINING.md` | work packages with acceptance criteria and gates |
| `CHANGELOG.md` | versioned record of every phase |

## What is claimed, and what is not

Claims carry one of: **PROVED** (z3/hand with proof), **TESTED**, **MEASURED** (exact arithmetic),
**UNKNOWN**. Nothing is claimed for quantum hardware or new physics — this archive has no data for
either, and a claim from this machine would be fabricated.

## The delivered package

The compression result lives in the `BZT-EC1` repository: `compression/loggrid.py`,
`tests/test_loggrid.py`, `tools/loggrid_audit.py`, `docs/BZT_LOGRID.md` (PR #30).

**Signed:** Bekzodjhon · 2026-12-31
