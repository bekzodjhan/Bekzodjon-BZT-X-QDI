"""A bounded allocation: cap the spread so a generous budget cannot be hurt.

WP-21: the unbounded token allocation wins at 4 bits and *loses* at 6, because water filling hands
some tokens 11 bits and others 4, and losing 2 bits on a starved token costs more than gaining 5 on
a rich one. The fix is to cap the spread: `b_t = clip(budget + delta_t, budget - cap, budget + cap)`.

If that keeps the 4-bit win and removes the 6-bit loss, the algorithm becomes safe at any budget,
which is what a library needs.
"""
from __future__ import annotations

import json
import pathlib

import numpy as np

from experiments.ai_attention.model import GPT2, Tokenizer
from experiments.ai_attention.text import ALICE
from experiments.closed_loop.run import bits_from_weights
from experiments.three_bits.run import rel_store
from experiments.token_alloc.run import evaluate, token_store, token_weights

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
BUDGETS = (6, 4)
CAPS = (1, 2)


def capped_bits(w: np.ndarray, budget: float, cap: int) -> np.ndarray:
    out = np.zeros_like(w, dtype=np.int64)
    for L in range(w.shape[0]):
        lo, hi = max(1, int(round(budget)) - cap), int(round(budget)) + cap
        out[L] = bits_from_weights(w[L][None, :], budget, lo, hi)[0]
    return out


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    tok, model = Tokenizer(), GPT2()
    ids = tok.encode(ALICE)
    w, mass = token_weights(model, ids)

    out: dict = {"evaluated_on": "ALICE", "calibration": "probe pass on the same sequence",
                 "budgets": {}}
    for budget in BUDGETS:
        entry = out["budgets"][str(budget)] = {}
        stores = {}
        for cap in CAPS:
            b = capped_bits(w, float(budget), cap)
            stores[f"cap {cap}"] = token_store(b)
            entry[f"cap {cap}"] = {"bits_min": int(b.min()), "bits_max": int(b.max()),
                                   "levels": int(np.unique(b).size)}
            print(f" {budget} bits cap {cap}: bits {b.min()}..{b.max()} "
                  f"({np.unique(b).size} levels)", flush=True)
        res = evaluate(model, ids, stores)
        for name, e in res["stores"].items():
            entry[name].update(e)

    (RESULTS / "spread_cap.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
