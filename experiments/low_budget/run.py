"""Where the budget starts to hurt: 8, 6 and 4 bits per key element.

At 8-bit relative storage the model is lossless to five digits (WP-14b), so no allocation has room
to show anything. This sweeps the budget down until the stores actually break, and compares three
of them at every step:

    amax      per-channel amax/(2^(b-1)-1), the int8 family
    rel       every element to b bits of relative precision
    alloc     per-channel bits from the derived weight Var_p(q_.c), same average as rel

`alloc` has 3.96 bits of weight span (WP-15), so at b = 4 it finally has somewhere to go.
"""
from __future__ import annotations

import json
import pathlib

import numpy as np

from bztqdi import bound_alloc as A
from bztqdi import distance_bound as B
from experiments.ai_attention.model import GPT2, Tokenizer
from experiments.ai_attention.text import long_text
from experiments.closed_loop.run import CALIB, T, bits_from_weights

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
BUDGETS = (8, 6, 4)


def loss_of(logits, ids) -> float:
    z = logits[:-1]
    z = z - z.max(-1, keepdims=True)
    logp = z - np.log(np.exp(z).sum(-1, keepdims=True))
    return float(-np.mean(logp[np.arange(len(ids) - 1), np.asarray(ids)[1:]]))


def amax_store(bits: int):
    levels = float(2 ** (bits - 1) - 1)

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
    base_loss = loss_of(base, ids)
    base_top = np.argmax(base, -1)

    w = np.zeros((len(attn), qs[0].shape[-1]))
    for L in range(len(attn)):
        for h in range(attn[L].shape[0]):
            p = attn[L][h][:CALIB]
            qh = qs[L][h]
            w[L] += np.maximum((p @ (qh ** 2)) - (p @ qh) ** 2, 0.0).sum(axis=0)

    p0 = np.concatenate([m.reshape(-1, m.shape[-1]) for m in attn])
    out: dict = {"tokens": T, "calib": CALIB, "baseline_loss": base_loss, "budgets": {}}
    print(f"baseline loss {base_loss:.4f}", flush=True)

    for budget in BUDGETS:
        entry = out["budgets"][str(budget)] = {}
        alloc = bits_from_weights(w, float(budget), b_min=2, b_max=12)
        rel = np.full(w.shape, budget, dtype=np.int64)
        variants = {
            "amax": amax_store(budget),
            "rel": rel_store(rel),
            "alloc": rel_store(alloc),
        }
        for name, store in variants.items():
            logits, maps = model.forward(ids, want_attention=True, kv_store=store)
            p1 = np.concatenate([m.reshape(-1, m.shape[-1]) for m in maps])
            kl = B.kl_categorical(p0, p1)
            e = {
                "loss": loss_of(logits, ids),
                "loss_delta": loss_of(logits, ids) - base_loss,
                "top1_agree": float(np.mean(np.argmax(logits, -1) == base_top)),
                "row_kl_mean": float(np.nanmean(kl)),
                "row_kl_p99": float(np.nanpercentile(kl, 99)),
                "unique_bit_counts": int(np.unique(alloc).size) if name == "alloc" else 1,
            }
            entry[name] = e
            print(f"  {budget} bit {name:6s} loss {e['loss']:.4f} ({e['loss_delta']:+.4f})  "
                  f"top1 {e['top1_agree']:.4f}  row-KL {e['row_kl_mean']:.3e}  "
                  f"bit-counts {e['unique_bit_counts']}", flush=True)

    (RESULTS / "low_budget.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
