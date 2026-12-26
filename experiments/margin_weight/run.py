"""The margin weight: allocate bits where the argmax is actually undecided.

WP-15/18 showed that `Var_p(q)` -- a KL sensitivity -- does not carry an edge across texts. Top-1,
however, is not decided by the KL: it is decided by the *margin* between the first and the second
key. For row i let `m_i = s_(1) - s_(2) = log(p_(1)/p_(2))`, and let `dq_c = q_(1),c - q_(2),c`.
A channel error `delta_c` shifts that margin by `dq_c delta_c / sqrt(d)`, so the flip scale is set by
`(dq_c / m_i)^2`. That gives a derived weight:

    w_c = sum_rows (q_(1),c - q_(2),c)^2 / m_i^2

which is water-filled like every other weight: `b_c = 1/2 log2(w_c) + const`.

Measured at 4 bits, cross-text (calibrated on ALICE_LONG, evaluated on ALICE), against `rel` and
against the variance weight of WP-14b.
"""
from __future__ import annotations

import json
import pathlib

import numpy as np

from bztqdi import bound_alloc as A
from experiments.ai_attention.model import GPT2, Tokenizer
from experiments.ai_attention.text import ALICE, long_text
from experiments.closed_loop.run import T, bits_from_weights
from experiments.three_bits.run import nll, rel_store

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
BUDGET = 4


def capture(model, ids):
    qs: list = []
    attn = model.forward(ids, want_attention=True, capture_q=qs)[1]
    return attn, qs


def variance_weights(attn, qs) -> np.ndarray:
    w = np.zeros((len(attn), qs[0].shape[-1]))
    for L in range(len(attn)):
        for h in range(attn[L].shape[0]):
            p = attn[L][h]
            qh = qs[L][h]
            w[L] += np.maximum((p @ (qh ** 2)) - (p @ qh) ** 2, 0.0).sum(axis=0)
    return w


def margin_weights(attn, qs) -> np.ndarray:
    w = np.zeros((len(attn), qs[0].shape[-1]))
    for L in range(len(attn)):
        for h in range(attn[L].shape[0]):
            p = attn[L][h]
            qh = qs[L][h]
            order = np.argsort(-p, axis=1)
            top1, top2 = order[:, 0], order[:, 1]
            p1 = np.take_along_axis(p, top1[:, None], axis=1)[:, 0]
            p2 = np.take_along_axis(p, top2[:, None], axis=1)[:, 0]
            with np.errstate(divide="ignore", invalid="ignore"):
                margin = np.log(p1) - np.log(p2)          # = s1 - s2
            ok = np.isfinite(margin) & (margin > 0)
            dq = qh[top1] - qh[top2]                      # (rows, dim)
            w[L] += (dq[ok] ** 2 / margin[ok, None] ** 2).sum(axis=0)
    return w


def evaluate(model, ids, stores: dict) -> dict:
    base = model.forward(ids)
    base_nll = nll(base, ids)
    base_top = np.argmax(base, -1)
    out = {"tokens": len(ids), "baseline_perplexity": float(np.exp(base_nll)), "stores": {}}
    for name, store in stores.items():
        logits = model.forward(ids, kv_store=store)
        n = nll(logits, ids)
        out["stores"][name] = {
            "perplexity": float(np.exp(n)),
            "perplexity_ratio": float(np.exp(n - base_nll)),
            "top1_agree": float(np.mean(np.argmax(logits, -1) == base_top)),
        }
        e = out["stores"][name]
        print(f"  {name:8s} ppl {e['perplexity']:.3f} (x{e['perplexity_ratio']:.3f})  "
              f"top1 {e['top1_agree']:.4f}", flush=True)
    return out


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    tok, model = Tokenizer(), GPT2()
    ids_calib = tok.encode(long_text())[:T]
    ids_eval = tok.encode(ALICE)

    attn, qs = capture(model, ids_calib)
    w_var = variance_weights(attn, qs)
    w_margin = margin_weights(attn, qs)
    print(f"margin weight span {np.log2(w_margin.max() / w_margin.min()):.2f} bits, "
          f"variance span {np.log2(w_var.max() / w_var.min()):.2f} bits", flush=True)

    rel = np.full(w_var.shape, BUDGET, dtype=np.int64)
    stores = {
        "rel": rel_store(rel),
        "var": rel_store(bits_from_weights(w_var, BUDGET, 1, 12)),
        "margin": rel_store(bits_from_weights(w_margin, BUDGET, 1, 12)),
    }
    out = {"budget": BUDGET, "calibrated_on": "ALICE_LONG", "evaluated_on": "ALICE",
           "margin_span_bits": float(np.log2(w_margin.max() / w_margin.min())),
           "variance_span_bits": float(np.log2(w_var.max() / w_var.min()))}
    out.update(evaluate(model, ids_eval, stores))
    (RESULTS / "margin_weight.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
