"""The span rule as a predictor: measure the span, then measure whether the gain is there.

An integer-bit allocation can only help if the log2 span of its weights exceeds ~1 bit (WP-14b).
That was established on one level (the attention row). This script tests it as a *predictor* on
four different targets of the same model:

    keys     weight_c = sum_rows Var_p(q_.c)              (derived second-order sensitivity)
    values   weight_c = (sum_rows p_i v_{i,c})^2          (the relative error of v survives as a mean)
    c_fc     weight_c = ||column||_2                       (heuristic: energy of the output unit)
    row      weight_i = d_i^2/(2 p_i)                      (the Bekzodjon bound itself)

For each target: the span, how many distinct bit counts the allocation produces, and the measured
change in loss and top-1 against a uniform relative store at the same average budget. The rule
predicts a no-op exactly when the allocation collapses to a single bit count.
"""
from __future__ import annotations

import json
import pathlib

import numpy as np

from bztqdi import bound_alloc as A
from experiments.ai_attention.model import GPT2, Tokenizer
from experiments.ai_attention.text import long_text
from experiments.closed_loop.run import CALIB, T, bits_from_weights, variance_weights

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
BUDGET = 8


def loss_of(logits, ids) -> float:
    z = logits[:-1]
    z = z - z.max(-1, keepdims=True)
    logp = z - np.log(np.exp(z).sum(-1, keepdims=True))
    return float(-np.mean(logp[np.arange(len(ids) - 1), np.asarray(ids)[1:]]))


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    tok, model = Tokenizer(), GPT2()
    ids = tok.encode(long_text())[:T]

    qs: list = []
    attn = model.forward(ids, want_attention=True, capture_q=qs)[1]
    base = model.forward(ids)
    base_loss = loss_of(base, ids)
    base_top = np.argmax(base, -1)

    # per (layer, channel): the store is applied layer by layer, so the bits must be too
    w_keys = np.zeros((len(attn), attn[0].shape[-1] // attn[0].shape[0] * 0 + qs[0].shape[-1]))
    w_vals = np.zeros_like(w_keys)
    cap: list = []
    model.forward(ids, capture_kv=cap, want_attention=False)
    for L, ((k, v), probs) in enumerate(zip(cap, attn)):
        for h in range(v.shape[0]):
            p = probs[h][:CALIB]
            qh = qs[L][h]                          # every key, calibration is over rows
            var = np.maximum((p @ (qh ** 2)) - (p @ qh) ** 2, 0.0).sum(axis=0)
            w_keys[L] += var
            w_vals[L] += ((p @ v[h]) ** 2).sum(axis=0)

    w_fc = np.linalg.norm(model.w["h.0.mlp.c_fc.weight"], axis=0)   # one column per output unit

    p_rows = np.concatenate([m.reshape(-1, m.shape[-1]) for m in attn])
    c_rows = np.maximum(np.where(p_rows > 0, (1.0 - p_rows) ** 2 / (2.0 * p_rows), np.nan), 1e-300)
    with np.errstate(invalid="ignore"):
        row_spans = np.nanpercentile(np.log2(c_rows), 99, axis=1) - np.nanpercentile(np.log2(c_rows), 1, axis=1)

    out: dict = {"tokens": T, "calib": CALIB, "budget": BUDGET, "baseline_loss": base_loss,
                 "targets": {}}

    def record(name: str, weight: np.ndarray, kind: str) -> None:
        bits = bits_from_weights(weight, BUDGET)
        uniform = np.full(weight.shape, BUDGET, dtype=np.int64)
        span = float(np.log2(weight.max() / weight.min()))
        uniq = int(np.unique(bits).size)

        if kind == "kv":
            def make_store(which, b):
                def kv_store(k, v, L):
                    if which == "keys":
                        k = A.store_relative_signed(k, b[L])
                    else:
                        v = A.store_relative_signed(v, b[L])
                    return k, v
                return kv_store
            logits_u = model.forward(ids, kv_store=make_store(kind_key, uniform))
            logits_a = model.forward(ids, kv_store=make_store(kind_key, bits))
        else:
            key = "h.0.mlp.c_fc.weight"
            def with_bits(b):
                w = dict(model.w)
                w[key] = A.store_relative_signed(model.w[key], b[None, :])
                return GPT2(w)
            logits_u = with_bits(uniform).forward(ids)
            logits_a = with_bits(bits).forward(ids)

        e = {
            "weight_span_bits": span,
            "unique_bit_counts": uniq,
            "loss_uniform": loss_of(logits_u, ids),
            "loss_allocated": loss_of(logits_a, ids),
            "top1_uniform": float(np.mean(np.argmax(logits_u, -1) == base_top)),
            "top1_allocated": float(np.mean(np.argmax(logits_a, -1) == base_top)),
        }
        e["gain"] = e["loss_uniform"] - e["loss_allocated"]
        e["predicted_no_op"] = bool(uniq == 1)
        e["actually_no_op"] = bool(abs(e["loss_uniform"] - e["loss_allocated"]) < 1e-12)
        out["targets"][name] = e
        print(f"  {name:8s} span {span:6.2f} bits  uniq {uniq:3d}  "
              f"loss uniform {e['loss_uniform']:.6f} alloc {e['loss_allocated']:.6f}  "
              f"gain {e['gain']:+.6f}  top1 {e['top1_uniform']:.4f} -> {e['top1_allocated']:.4f}  "
              f"no-op {e['actually_no_op']}", flush=True)

    for kind_key in ("keys", "values"):
        record(kind_key, w_keys if kind_key == "keys" else w_vals, "kv")
    record("c_fc", w_fc, "weight")

    out["row_target"] = {
        "weight_span_bits_p50": float(np.median(row_spans)),
        "weight_span_bits_p10": float(np.percentile(row_spans, 10)),
        "note": "row weights span 13 bits; the WP-13 allocation measured a 99x KL gain there",
    }
    (RESULTS / "span_rule.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("row span p50 %.2f" % out["row_target"]["weight_span_bits_p50"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
