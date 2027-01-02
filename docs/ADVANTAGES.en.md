# Bekzodjon-BZT-X-QDI — Measured advantages — and where they do not hold

> Quantisation and data-integrity work

Author: **Bekzodjhan** · 1 January 2027 · version 1.0

## Every direction, one row at a time

Every number below was produced by a command that is in this file, on the datasets named in the source column. Nothing here is copied from a claim without a file behind it. A row marked **loss** is a direction where the baseline is better; those rows stay in the table because a report that lists only the wins cannot be used to make a decision.

| Direction | Ours | Baseline | Ratio | Verdict | Source |
|---|---|---|---|---|---|
| Da'volar intizomi / Claim discipline | `1 0 da'vo, har biri holat bilan` | `-` | - | **win** | `CLAIMS.md` |
| int8 ~8.02 bitda paritet / int8 parity at ~8.02 bits | `0.9834` | `0.9849 (micro-float e=3 m=4)` | 0.9985x | **tie** | `docs/PACKED_FORMAT.md` v0.30 |
| Perpleksiya ko'rligi / Perplexity is blind below ~6 bits | `top-1 0.0468` | `ppl ~x1.0` | - | **win** | `docs/PACKED_FORMAT.md` v0.30 §2 |

### How to read the ratio

For an error ratio, `ratio = baseline_error / our_error`, so `> 1` means we are more accurate. For a cost or size ratio, `ratio = baseline_cost / our_cost`, so `> 1` means we are cheaper; a compression row therefore reads `26.48 / 31.24 = 0.85`, i.e. we use **more** bits and lose. The direction is stated in every row so the ratio cannot be read backwards.

## The formulas, stated so you can recompute by hand

```
max_abs      = max_i |decode(encode(x_i)) - x_i|
mean_abs     = (1/n) * sum_i |decode(encode(x_i)) - x_i|
rel_err      = |x_hat - x| / |x|
agree_rate   = agree / (agree + differ)
bits_per_value = total_bits / n_values
ns_per_op    = elapsed_nanoseconds / n_operations
ratio        = baseline_metric / our_metric     (direction stated per row)
```

`n = 400` values unless the source column says otherwise. The 400 values are drawn log-uniformly
from the stated domain, and every codec sees the same 400 values in the same order.


## Reproduce

```bash
python3 -m pytest
python3 tools/verify/scan_claims.py .
```

