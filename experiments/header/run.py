"""WP-9: the header's rounding error, counted on the corpus.

`flat` stores each block's `lo` and `hi` as float32. This run answers four questions with counts,
not adjectives:

  1. How often does the *provable* bound (header terms + half a step) exceed the bound the code
     shipped before (`half a step + max(|dlo|, |dhi|)`)? The smaller expression is not a theorem:
     when the endpoints round in opposite directions the decoded value picks up both errors.
  2. Did the old bound ever actually fail on the corpus, or did it survive by luck?
  3. How often can the requested absolute tolerance not be honoured at all, and why (the 16-bit
     ceiling)?
  4. What would the *relative* contract (`tol * span`) cost instead, in bits per value?

`twolayer` and the indexed format store `lo`/`hi` as float64, so their header is exact; the run
reports their header term as zero to make the contrast explicit.
"""
from __future__ import annotations

import json
import pathlib

import numpy as np

from bztqdi import flat
from experiments.bzt_ledger.datasets import objects

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
TOLS = (1e-2, 1e-3, 1e-4)
BLOCK = 64


def old_stated_bound(lo: float, hi: float, tol: float) -> float:
    """The bound shipped before WP-9: half a step plus the larger endpoint error."""
    span = hi - lo
    if span <= 0.0:
        return flat.header_slack(lo, hi)
    levels = float(2 ** flat.bits_for(span, tol) - 1)
    return 0.5 * span / levels + flat.header_slack(lo, hi)


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    state = {
        "block": BLOCK, "tolerances": list(TOLS), "blocks": 0, "objects": {},
        "exact_exceeds_old": 0, "max_exact_over_old": 0.0, "max_delivered_over_old": 0.0,
        "max_delivered_over_stated": 0.0, "absolute_violations": 0, "relative_violations": 0,
        "capped_at_max_bits": 0, "max_header_term": 0.0, "max_span_term": 0.0,
        "relative_extra_bits_per_value": {}, "worst_block": None,
    }
    for name, channels in objects().items():
        per_object = {"blocks": 0, "exact_exceeds_old": 0, "absolute_violations": 0,
                      "relative_violations": 0, "capped": 0}
        for channel, values in channels.items():
            x = np.asarray(values, dtype=float)
            x = x[np.isfinite(x)]
            for tol in TOLS:
                rec = flat.decode_channel(flat.encode_channel(x, tol, block=BLOCK))
                for start in range(0, x.size, BLOCK):
                    blk, got = x[start:start + BLOCK], rec[start:start + BLOCK]
                    if blk.size < 2:
                        continue
                    lo, hi = float(blk.min()), float(blk.max())
                    span = hi - lo
                    if span <= 0.0:
                        continue
                    err = float(np.max(np.abs(got - blk)))
                    stated = flat.stated_bound(lo, hi, tol)
                    old = old_stated_bound(lo, hi, tol)
                    dlo, dspan = flat.header_terms(lo, hi)
                    state["blocks"] += 1
                    per_object["blocks"] += 1
                    if stated > old * 1.0000001:
                        state["exact_exceeds_old"] += 1
                        per_object["exact_exceeds_old"] += 1
                    state["max_exact_over_old"] = max(state["max_exact_over_old"], stated / old)
                    state["max_delivered_over_old"] = max(state["max_delivered_over_old"], err / old)
                    state["max_delivered_over_stated"] = max(state["max_delivered_over_stated"],
                                                             err / stated)
                    state["max_header_term"] = max(state["max_header_term"], dlo)
                    state["max_span_term"] = max(state["max_span_term"], dspan)
                    if err > tol * 1.0000001:
                        state["absolute_violations"] += 1
                        per_object["absolute_violations"] += 1
                    if err > tol * span * 1.0000001:
                        state["relative_violations"] += 1
                        per_object["relative_violations"] += 1
                    if flat.bits_for(span, tol) == flat.MAX_BITS:
                        state["capped_at_max_bits"] += 1
                        per_object["capped"] += 1
                    if state["worst_block"] is None or err / stated > state["worst_block"]["ratio"]:
                        state["worst_block"] = {
                            "object": name, "channel": channel, "offset": start, "tol": tol,
                            "span": span, "lo": lo, "delivered": err, "stated": stated,
                            "ratio": err / stated,
                        }
                    key = f"{tol:g}"
                    extra = max(0, flat.relative_bits(tol) - flat.bits_for(span, tol))
                    row = state["relative_extra_bits_per_value"].setdefault(key, [0, 0])
                    row[0] += extra * blk.size
                    row[1] += blk.size
        state["objects"][name] = per_object
    state["relative_extra_bits_per_value"] = {
        key: total / n for key, (total, n) in state["relative_extra_bits_per_value"].items()}
    (RESULTS / "census.json").write_text(json.dumps(state, indent=2), encoding="utf-8")
    print(json.dumps(state, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
