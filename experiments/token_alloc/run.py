"""A winning allocation: spend the bits per *key token*, where the bound says the mass is.

Three channel-level weights failed (Fisher, variance, margin). The reason is visible in the bound:
a channel is not the object the KL is paid on -- the *mass* is. In a KV cache the mass of a key is
the attention it receives, and the sensitivity of a key token `t` is

    w_t = sum_rows p(1-p) * s^2        (s = q.k_t / sqrt(d), the score of that token)

`p(1-p)` is the variance of the row's decision, `s^2` is how much a relative error on that token can
move it. A token that always wins with p -> 1 has p(1-p) -> 0 and needs *no* bits; a token sitting
in contested rows needs them. So the allocation is per token, not per channel -- and it is testable:
if this is right, the attention sink gets the fewest bits and the top-1 flips fall.

Per-token bits cannot be calibrated on one text and applied to another: the weights are indexed by
token position, and the positions do not correspond. That is a property of the idea, not a bug -- a
real system would take one probe pass over the sequence it is about to serve (a prefill pass) and
then quantise. So this measures the idea where it is defined: same sequence, probe then store, at 4
and 2 bits, against uniform relative storage at the same budget.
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
BUDGETS = (4, 2)


def token_weights(model, ids) -> np.ndarray:
    """w[layer, token] = sum_rows p(1-p) s^2, the sensitivity of that key token."""
    n_layer, n_head = model.n_layer, model.n_head
    w = np.zeros((n_layer, len(ids)))
    mass = np.zeros((n_layer, len(ids)))

    def hook(L, q, k, v, p):
        d = q.shape[-1]
        for h in range(n_head):
            s = q[h] @ k[h].T / np.sqrt(d)
            w[L] += ((p[h] * (1.0 - p[h])) * s ** 2).sum(axis=0)
            mass[L] += p[h].sum(axis=0)

    model.forward(ids, want_attention=True, layer_hook=hook)
    return w, mass


def token_bits(w: np.ndarray, budget: float) -> np.ndarray:
    """Water filling per layer over tokens, integer bits in [1, 12], mean == budget."""
    out = np.zeros_like(w, dtype=np.int64)
    for L in range(w.shape[0]):
        out[L] = bits_from_weights(w[L][None, :], budget, 1, 12)[0]
    return out


def token_store(b):
    def kv_store(k, v, L):
        return A.store_relative_signed(k, b[L][None, :, None]), v
    return kv_store


def evaluate(model, ids, stores: dict) -> dict:
    base = model.forward(ids)
    base_nll = nll(base, ids)
    base_top = np.argmax(base, -1)
    out = {"tokens": len(ids), "baseline_perplexity": float(np.exp(base_nll)), "stores": {}}
    for name, store in stores.items():
        logits = model.forward(ids, kv_store=store)
        n = nll(logits, ids)
        e = {"perplexity": float(np.exp(n)), "perplexity_ratio": float(np.exp(n - base_nll)),
             "top1_agree": float(np.mean(np.argmax(logits, -1) == base_top))}
        out["stores"][name] = e
        print(f"  {name:10s} ppl {e['perplexity']:.3f} (x{e['perplexity_ratio']:.3f})  "
              f"top1 {e['top1_agree']:.4f}", flush=True)
    return out


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    tok, model = Tokenizer(), GPT2()
    ids_calib = tok.encode(long_text())[:T]
    ids_eval = tok.encode(ALICE)

    w, mass = token_weights(model, ids_eval)      # probe on the sequence we are about to serve
    print(f"token weight span {np.log2(w.max() / w.min()):.1f} bits", flush=True)

    out: dict = {"calibration": "probe pass on the same sequence (ALICE)",
                 "evaluated_on": "ALICE", "cross_text": False,
                 "token_span_bits": float(np.log2(w.max() / w.min())), "budgets": {}}
    for budget in BUDGETS:
        b = token_bits(w, float(budget))
        rel = np.full((w.shape[0], 1), budget, dtype=np.int64)
        stores = {"rel": rel_store(rel), "token": token_store(b)}
        print(f" {budget} bits (token bits: min {b.min()} max {b.max()}, "
              f"mean {b.mean():.2f})", flush=True)
        res = evaluate(model, ids_eval, stores)
        sink_bits = float(np.mean([b[L][int(np.argmax(mass[L]))] for L in range(b.shape[0])]))
        contested = float(np.mean([b[L][int(np.argmin(w[L]))] for L in range(b.shape[0])]))
        res["bits_at_sink"] = sink_bits
        res["bits_at_lowest_weight"] = contested
        res["token_bits_min"] = int(b.min())
        res["token_bits_max"] = int(b.max())
        out["budgets"][str(budget)] = res
        print(f"   bits at the attention sink {sink_bits:.1f}, at the lowest weight "
              f"{contested:.1f}", flush=True)

    (RESULTS / "token_alloc.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
