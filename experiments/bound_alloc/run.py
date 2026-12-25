"""Bits by the bound, at equal budget: the tail earns the bits, the head does not.

Reuses the GPT-2 attention rows from `experiments/ai_attention` and compares five allocations of
the *same* row:

    uniform 8        the int8-like baseline
    uniform 16       twice the budget
    head protect     top 1 % at 16 bits, the rest at 8 (the amax heuristic)
    bound @ 8        water filling on c_i = d_i^2/(2 p_i), same average as uniform 8
    bound @ 12       same rule, more budget

Every allocation stores the row's distances at its own per-element width
(`bztqdi/bound_alloc.store_relative`), rebuilds the row and measures the KL. Deterministic: the
model, the text and the subsample stride are fixed.
"""
from __future__ import annotations

import json
import pathlib

import numpy as np

from bztqdi import bound_alloc as A
from bztqdi import distance_bound as B
from experiments.ai_attention.model import GPT2, Tokenizer
from experiments.ai_attention.text import long_text

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
T = 512
STRIDE = 8


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    tok, model = Tokenizer(), GPT2()
    ids = tok.encode(long_text())[:T]
    rows: list[np.ndarray] = []

    def hook(L, q, k, v, P):
        for h in range(k.shape[0]):
            rows.append(np.asarray(P[h], dtype=np.float64)[::STRIDE])

    model.forward(ids, want_attention=True, layer_hook=hook)
    p = np.concatenate(rows)
    print(f"rows {p.shape[0]} x {p.shape[1]}", flush=True)

    allocs = {
        "uniform 8": A.uniform_bits(p, 8),
        "uniform 16": A.uniform_bits(p, 16),
        "head protect": A.head_protect_bits(p, 8.08, head=16, share=0.01),
        "bound @ 8": A.optimal_bits(p, 8.0),
        "bound @ 12": A.optimal_bits(p, 12.0),
    }
    out: dict = {"tokens": T, "stride": STRIDE, "rows": int(p.shape[0]),
                 "cols": int(p.shape[1]), "allocations": {}}
    for name, bits in allocs.items():
        q = A.round_trip_row(p, bits)
        kl = B.kl_categorical(p, q)
        pred = A.predicted_cost(p, bits)
        p_safe = np.where(p > 0, p, np.inf)
        tail_idx = np.argmin(p_safe, axis=-1)
        out["allocations"][name] = {
            "mean_bits": float(bits.mean()),
            "kl_mean": float(np.mean(kl[np.isfinite(kl)])),
            "kl_p99": float(np.percentile(kl[np.isfinite(kl)], 99)),
            "frac_inf": float(np.mean(~np.isfinite(kl))),
            "pred_mean": float(pred.mean()),
            "bits_at_max_p": float(np.mean(np.take_along_axis(
                bits, np.argmax(p, axis=-1)[:, None], axis=-1))),
            "bits_at_tail": float(np.mean(np.take_along_axis(bits, tail_idx[:, None], axis=-1))),
        }
        e = out["allocations"][name]
        print(f"  {name:13s} bits {e['mean_bits']:.2f}  kl {e['kl_mean']:.3e}  "
              f"p99 {e['kl_p99']:.3e}  inf {e['frac_inf']:.0%}  pred {e['pred_mean']:.2e}  "
              f"bits@head {e['bits_at_max_p']:.1f}  bits@tail {e['bits_at_tail']:.1f}", flush=True)

    order_kl = sorted(out["allocations"], key=lambda n: out["allocations"][n]["kl_mean"])
    order_pred = sorted(out["allocations"], key=lambda n: out["allocations"][n]["pred_mean"])
    out["order_by_kl"] = order_kl
    out["order_by_pred"] = order_pred
    out["order_agrees"] = order_kl == order_pred
    (RESULTS / "bound_alloc.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("->", RESULTS / "bound_alloc.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
