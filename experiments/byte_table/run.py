"""The byte table, with the bit accounting done properly.

Every earlier store was described by its *mantissa* budget: `store_relative_signed(x, b)` gives
`2^b` levels per octave plus a sign, so it costs `b + 1` bits per element, not `b`. That makes the
earlier "4 bits" a 5-bit store. This script redoes the comparison at true total widths and adds the
amortised scale:

    float16      1 sign + 10 mantissa + 5 exponent                       = 16 bits
    amax int8    1 sign + 7 levels, one float16 scale per channel        = 8.02 bits
    rel B        (1 + b) bits + one float16 scale per 64-element vector  = b + 1 + 0.25
    token B      same, b_t from the probe weight, floor 2                = mean(b_t) + 1.25

Measured on ALICE with the probe-then-store protocol, so every row is directly comparable.
"""
from __future__ import annotations

import json
import pathlib

import numpy as np

from experiments.ai_attention.model import GPT2, Tokenizer
from experiments.ai_attention.text import ALICE
from experiments.closed_loop.run import bits_from_weights
from experiments.three_bits.run import amax_store, nll, rel_store
from experiments.token_alloc.run import evaluate, token_store, token_weights

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
SIGN = 1
SCALE_AMORT = 16.0 / 64.0          # one float16 scale per 64-element key vector
SCALE_AMAX = 16.0 / 663.0          # one float16 scale per channel over the sequence


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    tok, model = Tokenizer(), GPT2()
    ids = tok.encode(ALICE)
    n_layer = model.n_layer
    w, mass = token_weights(model, ids)

    rows: dict = {}

    def ragged(budget_mant: float) -> np.ndarray:
        out = np.zeros_like(w, dtype=np.int64)
        for L in range(n_layer):
            out[L] = bits_from_weights(w[L][None, :], budget_mant, 2, 12)[0]
        return out

    stores = {
        "rel 4 total": (rel_store(np.full((n_layer, 1), 3, dtype=np.int64)),
                        SIGN + 3 + SCALE_AMORT),
        "rel 8 total": (rel_store(np.full((n_layer, 1), 7, dtype=np.int64)),
                        SIGN + 7 + SCALE_AMORT),
        "amax 8 total": (amax_store(8), SIGN + 7 + SCALE_AMAX),
        "token 4 total": (token_store(ragged(3.0)), None),
    }
    b_tok = ragged(3.0)
    stores_bits = {
        "rel 4 total": SIGN + 3 + SCALE_AMORT,
        "rel 8 total": SIGN + 7 + SCALE_AMORT,
        "amax 8 total": SIGN + 7 + SCALE_AMAX,
        "token 4 total": SIGN + float(b_tok.mean()) + SCALE_AMORT,
    }

    res = evaluate(model, ids, {k: v[0] for k, v in stores.items()})
    for name, e in res["stores"].items():
        bits = stores_bits[name]
        rows[name] = {**e, "bits_per_element": bits, "bytes_per_element": bits / 8.0,
                      "memory_vs_fp16": bits / 16.0}
        print(f"  {name:14s} {bits:5.2f} bits ({bits/8:.3f} B, {100*bits/16:4.1f} % of fp16)  "
              f"ppl {e['perplexity']:.3f} (x{e['perplexity_ratio']:.3f})  top1 {e['top1_agree']:.4f}",
              flush=True)

    out = {"evaluated_on": "ALICE", "tokens": len(ids),
           "baseline_perplexity": res["baseline_perplexity"],
           "fp16_bits": 16, "stores": rows}
    (RESULTS / "byte_table.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
