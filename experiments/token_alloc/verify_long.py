"""Second sequence for the per-token win: same probe-then-store protocol on ALICE_LONG."""
from __future__ import annotations

import json
import pathlib

import numpy as np

from experiments.ai_attention.model import GPT2, Tokenizer
from experiments.ai_attention.text import long_text
from experiments.closed_loop.run import T
from experiments.three_bits.run import rel_store
from experiments.token_alloc.run import evaluate, token_bits, token_store, token_weights

RESULTS = pathlib.Path(__file__).resolve().parent / "results"
BUDGET = 4


def main() -> int:
    tok, model = Tokenizer(), GPT2()
    ids = tok.encode(long_text())[:T]
    w, mass = token_weights(model, ids)
    b = token_bits(w, float(BUDGET))
    rel = np.full((w.shape[0], 1), BUDGET, dtype=np.int64)
    out = {"evaluated_on": "ALICE_LONG", "budget": BUDGET,
           "calibration": "probe pass on the same sequence",
           "token_bits_min": int(b.min()), "token_bits_max": int(b.max())}
    out.update(evaluate(model, ids, {"rel": rel_store(rel), "token": token_store(b)}))
    (RESULTS / "verify_long.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
