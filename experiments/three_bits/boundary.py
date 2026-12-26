"""Where does the allocation's edge die? 2 bits refuses it, 4 bits transfers it. This is 3."""
from __future__ import annotations

import json
import pathlib

import numpy as np

from experiments.ai_attention.model import GPT2, Tokenizer
from experiments.ai_attention.text import ALICE, long_text
from experiments.closed_loop.run import T, bits_from_weights
from experiments.three_bits.run import amax_store, nll, rel_store
from experiments.three_bits.verify_alice import channel_weights

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
BUDGET = 3


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    tok, model = Tokenizer(), GPT2()
    ids = tok.encode(ALICE)
    w = channel_weights(model, tok.encode(long_text())[:T])    # transfer, as in WP-18b

    base = model.forward(ids)
    base_nll = nll(base, ids)
    base_top = np.argmax(base, -1)

    alloc = bits_from_weights(w, float(BUDGET), b_min=1, b_max=12)
    rel = np.full(w.shape, BUDGET, dtype=np.int64)
    out: dict = {"tokens": len(ids), "budget": BUDGET, "calibrated_on": "ALICE_LONG",
                 "baseline_perplexity": float(np.exp(base_nll)), "stores": {}}
    print(f"ALICE baseline ppl {np.exp(base_nll):.3f}", flush=True)
    for name, store in (("amax", amax_store(BUDGET)), ("rel", rel_store(rel)),
                        ("alloc", rel_store(alloc))):
        logits = model.forward(ids, kv_store=store)
        n = nll(logits, ids)
        e = {"perplexity": float(np.exp(n)), "perplexity_ratio": float(np.exp(n - base_nll)),
             "top1_agree": float(np.mean(np.argmax(logits, -1) == base_top))}
        out["stores"][name] = e
        print(f"  {name:6s} ppl {e['perplexity']:.3f} (x{e['perplexity_ratio']:.3f})  "
              f"top1 {e['top1_agree']:.4f}", flush=True)

    (RESULTS / "boundary.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
