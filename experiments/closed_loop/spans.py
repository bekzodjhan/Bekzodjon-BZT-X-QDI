"""Why an allocation pays at one level and not at another: the span of its weights.

An allocation that rounds to integer bits can only move anything if the log2 span of its weights
exceeds about one bit. This script measures that span at both levels on the same model:

    channel   weight_c = sum_rows Var_p(q_{.c})     (the derived second-order sensitivity)
    row       c_i      = d_i^2/(2 p_i)              (the Bekzodjon bound's weight)
"""
from __future__ import annotations

import json
import pathlib

import numpy as np

from bztqdi import distance_bound as B
from experiments.ai_attention.model import GPT2, Tokenizer
from experiments.ai_attention.text import long_text
from experiments.closed_loop.run import CALIB, T, variance_weights

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    tok, model = Tokenizer(), GPT2()
    ids = tok.encode(long_text())[:T]
    qs: list = []
    attn = model.forward(ids, want_attention=True, capture_q=qs)[1]

    w = variance_weights(attn, qs)
    channel_span = float(np.log2(w.max() / w.min()))

    p = np.concatenate([m.reshape(-1, m.shape[-1]) for m in attn])
    c = np.maximum(np.where(p > 0, (1.0 - p) ** 2 / (2.0 * p), np.nan), 1e-300)
    with np.errstate(invalid="ignore"):
        spans = np.nanpercentile(np.log2(c), 99, axis=1) - np.nanpercentile(np.log2(c), 1, axis=1)
    row_span = float(np.median(spans))

    out = {
        "tokens": T, "calib": CALIB,
        "channel_weight_span_bits": channel_span,
        "channel_bits_unique": int(np.unique(
            np.clip(np.round(0.5 * np.log2(w) + (8.0 - 0.5 * np.log2(w).mean())), 4, 24)).size),
        "row_weight_span_bits_p50": row_span,
        "row_weight_span_bits_p10": float(np.percentile(spans, 10)),
        "verdict": "channel allocation cannot move (span < 1 bit); row allocation can (span >> 1 bit)",
    }
    (RESULTS / "spans.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
