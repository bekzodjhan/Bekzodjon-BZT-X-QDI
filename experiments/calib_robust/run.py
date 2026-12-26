"""Does the allocation transfer? Calibrate on one text, measure on another.

WP-16 showed the channel allocation halves the top-1 flips at 4 bits -- on the rows it was
calibrated on. A 1.8x that only exists on its own data is not a result, it is a fit. This is the
test that decides it:

    self    calibrate on the first half of ALICE_LONG, measure on the second half
    cross   calibrate on ALICE_LONG, measure on ALICE   (and the reverse)
    floor   uniform relative storage at the same budget, the thing to beat

Everything at 4 bits per key element, three stores per evaluation text:
    rel    every element to 4 bits of relative precision
    alloc  per-channel bits from the weights of the *calibration* text
"""
from __future__ import annotations

import json
import pathlib

import numpy as np

from bztqdi import bound_alloc as A
from experiments.ai_attention.model import GPT2, Tokenizer
from experiments.ai_attention.text import ALICE, long_text
from experiments.closed_loop.run import bits_from_weights

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
BUDGET = 4
T = 512


def loss_of(logits, ids) -> float:
    z = logits[:-1]
    z = z - z.max(-1, keepdims=True)
    logp = z - np.log(np.exp(z).sum(-1, keepdims=True))
    return float(-np.mean(logp[np.arange(len(ids) - 1), np.asarray(ids)[1:]]))


def channel_weights(model, ids, rows: slice) -> np.ndarray:
    qs: list = []
    attn = model.forward(ids, want_attention=True, capture_q=qs)[1]
    w = np.zeros((len(attn), qs[0].shape[-1]))
    for L in range(len(attn)):
        for h in range(attn[L].shape[0]):
            p = attn[L][h][rows]
            qh = qs[L][h]
            w[L] += np.maximum((p @ (qh ** 2)) - (p @ qh) ** 2, 0.0).sum(axis=0)
    return w


def evaluate(model, ids, bits) -> dict:
    base = model.forward(ids)
    base_loss, base_top = loss_of(base, ids), np.argmax(base, -1)
    rel = np.full(bits.shape, BUDGET, dtype=np.int64)

    def run(b):
        def kv_store(k, v, L):
            return A.store_relative_signed(k, b[L]), v
        logits = model.forward(ids, kv_store=kv_store)
        n = len(ids)
        return {
            "loss": loss_of(logits, ids),
            "loss_delta": loss_of(logits, ids) - base_loss,
            "top1_agree": float(np.mean(np.argmax(logits, -1) == base_top)),
            "top1_agree_second_half": float(np.mean(
                np.argmax(logits[n // 2:], -1) == base_top[n // 2:])),
        }

    return {"tokens": len(ids), "baseline_loss": base_loss,
            "rel": run(rel), "alloc": run(bits)}


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    tok, model = Tokenizer(), GPT2()
    ids_long = tok.encode(long_text())[:T]
    ids_alice = tok.encode(ALICE)
    print(f"ALICE_LONG {len(ids_long)} tokens, ALICE {len(ids_alice)} tokens", flush=True)

    out: dict = {"budget": BUDGET, "texts": {"long": len(ids_long), "alice": len(ids_alice)},
                 "tests": {}}

    w_self = channel_weights(model, ids_long, slice(0, len(ids_long) // 2))
    w_long = channel_weights(model, ids_long, slice(None))
    w_alice = channel_weights(model, ids_alice, slice(None))

    cases = {
        "self (half 1 -> half 2)": (ids_long, bits_from_weights(w_self, BUDGET, 2, 12)),
        "cross (long -> alice)": (ids_alice, bits_from_weights(w_long, BUDGET, 2, 12)),
        "cross (alice -> long)": (ids_long, bits_from_weights(w_alice, BUDGET, 2, 12)),
    }
    for name, (ids, bits) in cases.items():
        e = evaluate(model, ids, bits)
        out["tests"][name] = e
        r, a = e["rel"], e["alloc"]
        print(f"  {name:26s} rel: loss {r['loss']:.4f} top1 {r['top1_agree']:.4f} "
              f"(2nd half {r['top1_agree_second_half']:.4f}) | "
              f"alloc: loss {a['loss']:.4f} top1 {a['top1_agree']:.4f} "
              f"(2nd half {a['top1_agree_second_half']:.4f})", flush=True)

    (RESULTS / "calib_robust.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
