"""WP-4: why the allocator failed — one-sided gains, two-sided costs, and layers that amplify.

The allocator measured, for each of the 24 (layer, kind) groups, the KL gain of going from 6 to
7 bits, then gave +1 bit to the top half and -1 bit to the bottom half. It lost: allocated
4.416e-3 against uniform 3.225e-3.

Two candidate explanations, both measurable:

  (A) **asymmetry.** KL(bits) is convex, so the cost of -1 bit at 6 is larger than the gain of
      +1 bit at 6. A one-sided derivative cannot price a two-sided move.
  (B) **non-additivity.** the sum of per-group KLs is not the KL of all groups together, because
      a perturbation at layer l is amplified by the layers above it.

This script measures, for every group and b in {5, 6, 7}, the end-to-end KL when *only* that
group is quantised at b bits (everything else exact). From those 72 numbers it reports:

    cost_g   = KL_g(5) - KL_g(6)      the price of removing a bit
    gain_g   = KL_g(6) - KL_g(7)      what adding a bit buys
    ratio    = cost_g / gain_g        = 2^gamma if KL_g ~ c*2^(-gamma*b)
    additive = sum_g KL_g(6)          against the measured all-groups KL (uniform, 3.225e-3)
    predicted = sum_{bottom} cost_g - sum_{top} gain_g   against the measured +1.19e-3

If the predicted delta has the same sign and roughly the same size, (A) explains the failure and
the theorem is "KL is convex in bits, so the allocator priced one side". If the additive sum is
far from the all-groups KL, (B) is also at work and the theorem needs the amplification factor.
"""
from __future__ import annotations

import json
import pathlib
import time

import numpy as np

from bztqdi import flat
from experiments.ai_attention.model import GPT2, Tokenizer
from experiments.ai_attention.text import long_text
from experiments.kv_squeeze.alloc_e2e import group_bits, group_of
from experiments.kv_squeeze.run import kl_divergence

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
T = 512
BLOCK = 192
BITS = (5.0, 6.0, 7.0)


def tol_for_group(cap, layer: int, kind: str, budget: float) -> float:
    """Tolerance that makes this one group cost `budget` bits/value."""
    lo, hi = 1e-6, 1.0
    for _ in range(20):
        mid = np.sqrt(lo * hi)
        if group_bits(cap, layer, kind, mid) > budget:
            lo = mid
        else:
            hi = mid
    return float(np.sqrt(lo * hi))


def store_only(tol: float, only: str):
    def cb(k, v, layer):
        kh, vh = k.copy(), v.copy()
        for kind, tensor, out in (("k", k, kh), ("v", v, vh)):
            if group_of(layer, kind) != only:
                continue
            for h in range(tensor.shape[0]):
                out[h] = flat.decode_matrix(flat.encode_matrix(tensor[h], tol, block=BLOCK))
        return kh, vh

    return cb


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    out_path = RESULTS / "per_group.json"
    tok, model = Tokenizer(), GPT2()
    ids = tok.encode(long_text())[:T]
    base = model.forward(ids)
    cap = []
    model.forward(ids, capture_kv=cap)
    keys = [group_of(L, kind) for L in range(len(cap)) for kind in ("k", "v")]

    tols: dict[str, dict[float, float]] = {}
    for key in keys:
        layer, kind = int(key[:2]), key[2]
        tols[key] = {b: tol_for_group(cap, layer, kind, b) for b in BITS}
        print(f"  tol {key}: " + " ".join(f"{b:g}->{tols[key][b]:.2e}" for b in BITS), flush=True)

    state: dict = {"tokens": T, "block": BLOCK, "bits": list(BITS), "groups": {}}
    if out_path.exists():                      # resume: 72 forward passes are worth keeping
        state = json.loads(out_path.read_text(encoding="utf-8"))
        print(f"  resuming with {len(state['groups'])} of {len(keys)} groups", flush=True)
    for key in keys:
        if key in state["groups"]:
            continue
        row = {}
        for b in BITS:
            t0 = time.perf_counter()
            logits = model.forward(ids, kv_store=store_only(tols[key][b], key))
            row[f"kl_{b:g}"] = kl_divergence(base, logits)
            row[f"seconds_{b:g}"] = round(time.perf_counter() - t0, 1)
        row["cost_6_to_5"] = row["kl_5"] - row["kl_6"]
        row["gain_6_to_7"] = row["kl_6"] - row["kl_7"]
        row["ratio"] = (row["cost_6_to_5"] / row["gain_6_to_7"]) if row["gain_6_to_7"] > 0 else None
        state["groups"][key] = row
        ratio = row["ratio"]
        print(f"  {key}: KL5 {row['kl_5']:.2e} KL6 {row['kl_6']:.2e} KL7 {row['kl_7']:.2e} "
              f"cost {row['cost_6_to_5']:+.2e} gain {row['gain_6_to_7']:+.2e} "
              f"ratio {'n/a' if ratio is None else round(ratio, 2)}", flush=True)
        out_path.write_text(json.dumps(state, indent=2), encoding="utf-8")

    alloc_path = RESULTS.parents[1] / "kv_squeeze" / "results" / "alloc_e2e.json"
    alloc = json.loads(alloc_path.read_text(encoding="utf-8"))
    gains = alloc["gains"]
    order = sorted(keys, key=lambda key: gains[key], reverse=True)
    half = len(keys) // 2
    top, bottom = order[:half], order[half:]

    predicted = (sum(state["groups"][k]["cost_6_to_5"] for k in bottom)
                 - sum(state["groups"][k]["gain_6_to_7"] for k in top))
    additive_sum = sum(state["groups"][k]["kl_6"] for k in keys)
    measured_delta = alloc["allocated"]["kl"] - alloc["uniform"]["kl"]
    ratios = [r["ratio"] for r in state["groups"].values() if r["ratio"] is not None]

    state["theorem"] = {
        "top_half": top, "bottom_half": bottom,
        "predicted_delta_kl": predicted,
        "measured_delta_kl": measured_delta,
        "sign_agrees": bool(np.sign(predicted) == np.sign(measured_delta)),
        "additive_sum_of_group_kl_at_6": additive_sum,
        "all_groups_kl_at_6": alloc["uniform"]["kl"],
        "non_additivity_factor": additive_sum / alloc["uniform"]["kl"],
        "cost_over_gain_median": float(np.median(ratios)),
        "cost_over_gain_min": float(np.min(ratios)),
        "cost_over_gain_max": float(np.max(ratios)),
        "groups_where_cost_exceeds_gain": int(sum(r > 1 for r in ratios)),
        "groups": len(ratios),
    }
    out_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
    print(json.dumps(state["theorem"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
