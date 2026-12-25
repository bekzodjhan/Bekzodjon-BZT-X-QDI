"""WP-8: the two-sided allocator, measured end to end.

WP-4 showed the one-sided allocator lost. This run answers the next question: at the same bit
budget, how much does the *right* rule save? Three allocations are compared at 132 bits
(12 groups at 5 bits, 12 at 6, against uniform 6 = 144):

    dp         exact optimum on the measured per-group costs (convex, separable)
    waterfill  reduction only: lower the cheapest groups until the budget is met
    naive      keep the groups that matter most (largest KL at 6), cut the rest

Every allocation is *measured*, not just predicted: each group is quantised at its allocated
tolerance and one forward pass gives the end-to-end KL. The prediction is the sum of the
per-group measurements from WP-4, so the run also re-checks the first-order model (kappa).
"""
from __future__ import annotations

import json
import pathlib
import time

import numpy as np

from bztqdi import flat
from experiments.ai_attention.model import GPT2, Tokenizer
from experiments.ai_attention.text import long_text
from experiments.allocator import margins as m
from experiments.additivity.run import tol_for_group
from experiments.kv_squeeze.alloc_e2e import group_of
from experiments.kv_squeeze.run import kl_divergence

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
T = 512
BLOCK = 192
BITS = (5, 6, 7)
BUDGET = 132


def store_with(tols: dict[str, float]):
    def cb(k, v, layer):
        kh, vh = k.copy(), v.copy()
        for kind, tensor, out in (("k", k, kh), ("v", v, vh)):
            key = group_of(layer, kind)
            if key not in tols:
                continue
            tol = tols[key]
            for h in range(tensor.shape[0]):
                out[h] = flat.decode_matrix(flat.encode_matrix(tensor[h], tol, block=BLOCK))
        return kh, vh

    return cb


def tolerances(cap, keys: list[str], cache: pathlib.Path) -> dict[str, dict[int, float]]:
    """Bits budget -> tolerance per group, cached: the calibration is the slow part."""
    if cache.exists():
        return {key: {int(b): v for b, v in row.items()}
                for key, row in json.loads(cache.read_text(encoding="utf-8")).items()}
    out = {}
    for key in keys:
        layer, kind = int(key[:2]), key[2]
        out[key] = {b: tol_for_group(cap, layer, kind, float(b)) for b in BITS}
        print(f"  tol {key}: " + " ".join(f"{b}->{out[key][b]:.2e}" for b in BITS), flush=True)
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps({k: {str(b): v for b, v in row.items()} for k, row in out.items()},
                                indent=2), encoding="utf-8")
    return out


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    per_group = json.loads((HERE.parent / "additivity" / "results" / "per_group.json")
                           .read_text(encoding="utf-8"))["groups"]
    kl = {key: {int(float(k.split("_")[1])): v for k, v in row.items() if k.startswith("kl_")}
          for key, row in per_group.items()}
    keys = sorted(kl)

    cost = {key: kl[key][5] - kl[key][6] for key in keys}      # damage of one bit down
    gain = {key: kl[key][6] - kl[key][7] for key in keys}      # benefit of one bit up
    plans = {
        "dp": m.dp_allocate(kl, BUDGET),
        "waterfill": m.waterfill(cost, BUDGET),
        "naive": m.naive_by_importance(kl, BUDGET),
        "uniform6": {key: 6 for key in keys},
        "uniform5": {key: 5 for key in keys},
    }
    predicted = {name: m.predicted_kl(kl, plan) for name, plan in plans.items()}
    for name, plan in plans.items():
        print(f"  {name:<10} bits {sum(plan.values())}  predicted KL {predicted[name]:.4e}")

    tok, model = Tokenizer(), GPT2()
    ids = tok.encode(long_text())[:T]
    base = model.forward(ids)
    cap = []
    model.forward(ids, capture_kv=cap)
    tols = tolerances(cap, keys, RESULTS / "tolerances.json")

    measured = {}
    for name, plan in plans.items():
        t0 = time.perf_counter()
        chosen = {key: tols[key][level] for key, level in plan.items()}
        logits = model.forward(ids, kv_store=store_with(chosen))
        measured[name] = {"kl": kl_divergence(base, logits),
                          "seconds": round(time.perf_counter() - t0, 1)}
        print(f"  {name:<10} measured KL {measured[name]['kl']:.4e} "
              f"(predicted {predicted[name]:.4e})  {measured[name]['seconds']}s", flush=True)

    baseline = measured["uniform6"]["kl"]
    out_uniform5 = measured["uniform5"]["kl"]
    out = {"tokens": T, "block": BLOCK, "budget": BUDGET, "bits": list(BITS),
           "plans": {name: {key: int(level) for key, level in plan.items()}
                     for name, plan in plans.items()},
           "predicted": predicted,
           "measured": {name: row["kl"] for name, row in measured.items()},
           "seconds": {name: row["seconds"] for name, row in measured.items()}}
    for name in ("dp", "waterfill", "naive"):
        out[f"excess_{name}"] = measured[name]["kl"] - baseline
    out["uniform5_kl"] = out_uniform5
    out["uniform5_excess_over_uniform6"] = out_uniform5 - baseline
    out["selective_132_vs_uniform5_120"] = out_uniform5 / measured["dp"]["kl"]
    out["win_naive_over_dp"] = out["excess_naive"] / out["excess_dp"]
    out["win_naive_over_waterfill"] = out["excess_naive"] / out["excess_waterfill"]
    out["dp_equals_waterfill"] = plans["dp"] == plans["waterfill"]
    for name in ("dp", "waterfill", "naive", "uniform6", "uniform5"):
        out["prediction_error_" + name] = ((predicted[name] - measured[name]["kl"])
                                           / measured[name]["kl"])
    out["cheapest_group"] = min(cost, key=cost.get)
    out["dearest_group"] = max(cost, key=cost.get)
    positive = [v for v in cost.values() if v > 0]
    out["cost_median"] = float(np.median(list(cost.values())))
    out["cost_spread"] = max(positive) / min(positive) if positive else None
    out["groups_with_free_lowering"] = int(sum(1 for v in cost.values() if v <= 0))
    out["lowered_by_dp"] = sorted(k for k, b in plans["dp"].items() if b == 5)
    out["lowered_by_naive"] = sorted(k for k, b in plans["naive"].items() if b == 5)
    (RESULTS / "allocator.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if not isinstance(v, dict)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
