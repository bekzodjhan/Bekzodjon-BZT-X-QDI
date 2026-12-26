"""The 2-bit perplexity surprise, checked on the other text.

WP-18 found `rel` at 2 bits holding perplexity at x1.00 on ALICE_LONG. A single-text claim that
surprising needs a second text. This runs the same 2-bit sweep on ALICE, with the allocation
calibrated on ALICE_LONG (transfer, not self), and reports the same three numbers.
"""
from __future__ import annotations

import json
import pathlib

import numpy as np

from experiments.ai_attention.model import GPT2, Tokenizer
from experiments.ai_attention.text import ALICE, long_text
from experiments.closed_loop.run import T, bits_from_weights
from experiments.three_bits.run import amax_store, nll, rel_store

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
BUDGET = 2


def channel_weights(model, ids) -> np.ndarray:
    qs: list = []
    attn = model.forward(ids, want_attention=True, capture_q=qs)[1]
    w = np.zeros((len(attn), qs[0].shape[-1]))
    for L in range(len(attn)):
        for h in range(attn[L].shape[0]):
            p = attn[L][h]
            qh = qs[L][h]
            w[L] += np.maximum((p @ (qh ** 2)) - (p @ qh) ** 2, 0.0).sum(axis=0)
    return w


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    tok, model = Tokenizer(), GPT2()
    ids_calib = tok.encode(long_text())[:T]
    ids = tok.encode(ALICE)

    w = channel_weights(model, ids_calib)          # calibrated on the *other* text
    base = model.forward(ids)
    base_nll = nll(base, ids)
    base_top = np.argmax(base, -1)

    alloc = bits_from_weights(w, float(BUDGET), b_min=1, b_max=12)
    rel = np.full(w.shape, BUDGET, dtype=np.int64)
    out: dict = {"tokens": len(ids), "budget": BUDGET, "calibrated_on": "ALICE_LONG",
                 "baseline_nll": base_nll, "baseline_perplexity": float(np.exp(base_nll)),
                 "stores": {}}
    print(f"ALICE {len(ids)} tokens, baseline ppl {np.exp(base_nll):.3f}", flush=True)

    for name, store in (("amax", amax_store(BUDGET)), ("rel", rel_store(rel)),
                        ("alloc", rel_store(alloc))):
        logits = model.forward(ids, kv_store=store)
        n = nll(logits, ids)
        e = {"nll": n, "perplexity": float(np.exp(n)),
             "perplexity_ratio": float(np.exp(n - base_nll)),
             "top1_agree": float(np.mean(np.argmax(logits, -1) == base_top))}
        out["stores"][name] = e
        print(f"  {name:6s} ppl {e['perplexity']:.3f} (x{e['perplexity_ratio']:.3f})  "
              f"top1 {e['top1_agree']:.4f}", flush=True)

    (RESULTS / "verify_alice.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
