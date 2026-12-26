"""The floor: 3 and 2 bits per key element, with perplexity as the end metric.

WP-16 swept 8, 6, 4. This goes below: at what budget does each store actually break? Perplexity
`exp(mean NLL)` is reported next to top-1 because a loss delta of 0.01 is invisible in top-1 and
very visible in perplexity.

    amax    per-channel amax/(2^(b-1)-1)
    rel     every element to b bits of relative precision
    alloc   per-channel bits from the derived weight, same average budget
"""
from __future__ import annotations

import json
import pathlib

import numpy as np

from bztqdi import bound_alloc as A
from experiments.ai_attention.model import GPT2, Tokenizer
from experiments.ai_attention.text import long_text
from experiments.closed_loop.run import CALIB, T, bits_from_weights

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
BUDGETS = (3, 2)


def nll(logits, ids) -> float:
    z = logits[:-1]
    z = z - z.max(-1, keepdims=True)
    logp = z - np.log(np.exp(z).sum(-1, keepdims=True))
    return float(-np.mean(logp[np.arange(len(ids) - 1), np.asarray(ids)[1:]]))


def amax_store(bits: int):
    levels = float(max(1, 2 ** (bits - 1) - 1))

    def kv_store(k, v, L):
        amax = np.abs(k).max(axis=(0, 1), keepdims=True)
        scale = np.where(amax == 0, 1.0, amax / levels)
        return np.round(k / scale).clip(-levels - 1, levels) * scale, v
    return kv_store


def rel_store(b):
    def kv_store(k, v, L):
        return A.store_relative_signed(k, b[L]), v
    return kv_store


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    tok, model = Tokenizer(), GPT2()
    ids = tok.encode(long_text())[:T]

    qs: list = []
    attn = model.forward(ids, want_attention=True, capture_q=qs)[1]
    base = model.forward(ids)
    base_nll = nll(base, ids)
    base_top = np.argmax(base, -1)

    w = np.zeros((len(attn), qs[0].shape[-1]))
    for L in range(len(attn)):
        for h in range(attn[L].shape[0]):
            p = attn[L][h][:CALIB]
            qh = qs[L][h]
            w[L] += np.maximum((p @ (qh ** 2)) - (p @ qh) ** 2, 0.0).sum(axis=0)

    out: dict = {"tokens": T, "calib": CALIB, "baseline_nll": base_nll,
                 "baseline_perplexity": float(np.exp(base_nll)), "budgets": {}}
    print(f"baseline nll {base_nll:.4f} perplexity {np.exp(base_nll):.3f}", flush=True)

    for budget in BUDGETS:
        entry = out["budgets"][str(budget)] = {}
        alloc = bits_from_weights(w, float(budget), b_min=1, b_max=12)
        rel = np.full(w.shape, budget, dtype=np.int64)
        for name, store in (("amax", amax_store(budget)), ("rel", rel_store(rel)),
                            ("alloc", rel_store(alloc))):
            logits = model.forward(ids, kv_store=store)
            n = nll(logits, ids)
            e = {
                "nll": n, "perplexity": float(np.exp(n)),
                "perplexity_ratio": float(np.exp(n - base_nll)),
                "top1_agree": float(np.mean(np.argmax(logits, -1) == base_top)),
                "bit_counts": int(np.unique(alloc).size) if name == "alloc" else 1,
            }
            entry[name] = e
            print(f"  {budget} bit {name:6s} ppl {e['perplexity']:.3f} "
                  f"(x{e['perplexity_ratio']:.2f})  top1 {e['top1_agree']:.4f}", flush=True)

    (RESULTS / "three_bits.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
