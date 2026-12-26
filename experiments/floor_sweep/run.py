"""Where the token allocation starts and stops working: the floor has to be below the budget.

At 2 bits the per-token allocation lost (WP-20). The reason is arithmetic, not physics: a token
cannot be given less than one bit, so at a 2-bit budget the spread is `{1, 2}` and the only way to
move is to starve some tokens -- which is exactly what lost. A spread needs `b_min < budget`.

This maps the working range with `b_min = 2`, at 6, 4 and 3 bits, against uniform relative storage
at the same budget, using the probe-then-store protocol of WP-20.
"""
from __future__ import annotations

import json
import pathlib

import numpy as np

from experiments.ai_attention.model import GPT2, Tokenizer
from experiments.ai_attention.text import ALICE
from experiments.three_bits.run import rel_store
from experiments.token_alloc.run import evaluate, token_store, token_weights

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
BUDGETS = (6, 4, 3)
B_MIN = 2


def bits_at(w: np.ndarray, budget: float, b_min: int) -> np.ndarray:
    """Water filling per layer with a floor: no token gets fewer than `b_min` bits."""
    from experiments.closed_loop.run import bits_from_weights
    out = np.zeros_like(w, dtype=np.int64)
    for L in range(w.shape[0]):
        out[L] = bits_from_weights(w[L][None, :], budget, b_min, 12)[0]
    return out


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    tok, model = Tokenizer(), GPT2()
    ids = tok.encode(ALICE)
    w, mass = token_weights(model, ids)

    out: dict = {"evaluated_on": "ALICE", "b_min": B_MIN,
                 "calibration": "probe pass on the same sequence", "budgets": {}}
    for budget in BUDGETS:
        b = bits_at(w, float(budget), B_MIN)
        rel = np.full((w.shape[0], 1), budget, dtype=np.int64)
        print(f" {budget} bits, floor {B_MIN}: token bits {b.min()}..{b.max()} "
              f"mean {b.mean():.2f} ({np.unique(b).size} levels)", flush=True)
        res = evaluate(model, ids, {"rel": rel_store(rel), "token": token_store(b)})
        res["token_bits_min"] = int(b.min())
        res["token_bits_max"] = int(b.max())
        res["levels"] = int(np.unique(b).size)
        out["budgets"][str(budget)] = res

    (RESULTS / "floor_sweep.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
