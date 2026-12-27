"""The 5-total-bit row, so the table has the point where the token allocation actually wins."""
from __future__ import annotations

import json
import pathlib

import numpy as np

from experiments.ai_attention.model import GPT2, Tokenizer
from experiments.ai_attention.text import ALICE
from experiments.closed_loop.run import bits_from_weights
from experiments.three_bits.run import rel_store
from experiments.token_alloc.run import evaluate, token_store, token_weights

RESULTS = pathlib.Path(__file__).resolve().parent / "results"
SIGN, SCALE_AMORT = 1, 16.0 / 64.0


def main() -> int:
    tok, model = Tokenizer(), GPT2()
    ids = tok.encode(ALICE)
    w, _ = token_weights(model, ids)
    n = model.n_layer

    def ragged(budget: float) -> np.ndarray:
        out = np.zeros_like(w, dtype=np.int64)
        for L in range(n):
            out[L] = bits_from_weights(w[L][None, :], budget, 2, 12)[0]
        return out

    b4 = ragged(4.0)
    stores = {"rel 5 total": rel_store(np.full((n, 1), 4, dtype=np.int64)),
              "token 5 total": token_store(b4)}
    res = evaluate(model, ids, stores)
    out = json.loads((RESULTS / "byte_table.json").read_text())
    bits = {"rel 5 total": SIGN + 4 + SCALE_AMORT,
            "token 5 total": SIGN + float(b4.mean()) + SCALE_AMORT}
    for name, e in res["stores"].items():
        b = bits[name]
        out["stores"][name] = {**e, "bits_per_element": b, "bytes_per_element": b / 8.0,
                               "memory_vs_fp16": b / 16.0}
        print(f"  {name:14s} {b:5.2f} bits ({100*b/16:4.1f} % of fp16)  "
              f"ppl {e['perplexity']:.3f}  top1 {e['top1_agree']:.4f}", flush=True)
    (RESULTS / "byte_table.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
