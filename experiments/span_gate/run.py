"""The span gate: allocate in a layer only if that layer's weights span more than 1 bit.

WP-21 showed the token allocation hurts at 6 bits. The span rule (WP-14b) says why: an integer-bit
allocation can only move where `log2(span)` exceeds one bit. So gate it per layer:

    span_L = log2(max(w_L) / min(w_L))
    if span_L >= gate: allocate inside the layer (water filling, floor 2)
    else:              leave the layer uniform at the budget

If the gate is right, 6 bits should fall back to uniform (no loss) and 4 bits should keep the win.
This is the span rule doing useful work instead of explaining a failure after the fact.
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
GATES = (1.0, 2.0)


def gated_bits(w: np.ndarray, budget: float, gate: float) -> tuple[np.ndarray, int]:
    out = np.zeros_like(w, dtype=np.int64)
    allocated = 0
    for L in range(w.shape[0]):
        span = float(np.log2(w[L].max() / w[L].min()))
        if span >= gate:
            out[L] = bits_from_weights(w[L][None, :], budget, 2, 12)[0]
            allocated += 1
        else:
            out[L] = int(round(budget))
    return out, allocated


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    tok, model = Tokenizer(), GPT2()
    ids = tok.encode(ALICE)
    w, mass = token_weights(model, ids)
    spans = [float(np.log2(w[L].max() / w[L].min())) for L in range(w.shape[0])]
    print("layer spans: " + " ".join(f"{s:.1f}" for s in spans), flush=True)

    out: dict = {"evaluated_on": "ALICE", "calibration": "probe pass on the same sequence",
                 "layer_spans": spans, "budgets": {}}
    for budget in BUDGETS:
        entry = out["budgets"][str(budget)] = {}
        stores = {}
        for gate in GATES:
            b, allocated = gated_bits(w, float(budget), gate)
            key = f"gate {gate:g}"
            stores[key] = token_store(b)
            entry[key] = {"layers_allocated": allocated, "bits_min": int(b.min()),
                          "bits_max": int(b.max())}
            print(f" {budget} bits {key}: {allocated}/{len(spans)} layers allocated, "
                  f"bits {b.min()}..{b.max()}", flush=True)
        un = np.zeros_like(w, dtype=np.int64)
        for L in range(w.shape[0]):
            un[L] = bits_from_weights(w[L][None, :], float(budget), 2, 12)[0]
        stores["ungated"] = token_store(un)
        res = evaluate(model, ids, stores)
        for name, e in res["stores"].items():
            entry.setdefault(name, {}).update(e)

    (RESULTS / "span_gate.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
