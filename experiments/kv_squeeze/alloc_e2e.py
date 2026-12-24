"""Strike 1: an allocator driven by end-to-end KL, not by a local derivative.

The six-bit report diagnosed why the first allocator failed: sensitivity was a derivative
measured at 1e-2 and extrapolated over a 4x tolerance range, where the softmax is no longer
linear. This script replaces the proxy with the quantity that actually matters: for each of the
24 (layer, key/value) groups, **give it one more bit and measure the real KL change** with a full
forward pass. The map is then built from those measurements under a fixed six-bit budget.

Cost: 1 baseline + 24 probes + 1 final = 26 full forward passes, plus encode-only calibration.
"""
from __future__ import annotations

import json
import pathlib
import time

import numpy as np

from bztqdi import flat
from experiments.ai_attention.model import GPT2, Tokenizer
from experiments.ai_attention.run import nll
from experiments.ai_attention.text import long_text
from experiments.kv_squeeze.run import kl_divergence
from experiments.kv_squeeze.stores import store_for

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
T = 512
BLOCK = 192
BASE_BITS = 6.0
PROBE_BITS = 7.0


def group_of(layer: int, kind: str) -> str:
    return f"{layer:02d}{kind}"


def group_bits(cap, layer: int, kind: str, tol: float) -> float:
    k, v = cap[layer]
    tensor = k if kind == "k" else v
    total = values = 0
    for h in range(tensor.shape[0]):
        head = tensor[h]
        for i in range(head.shape[1]):
            total += len(flat.encode_channel(np.ascontiguousarray(head[:, i]), tol, block=BLOCK))
            values += head.shape[0]
    return 8 * total / values


def calibrate(cap, budgets: dict[str, float]) -> dict[str, float]:
    """Tolerance per group so that the group's tensor costs its budget in bits/value."""
    tols = {}
    for key, budget in budgets.items():
        layer, kind = int(key[:2]), key[2]
        lo, hi = 1e-5, 1.0
        for _ in range(18):
            mid = np.sqrt(lo * hi)
            if group_bits(cap, layer, kind, mid) > budget:
                lo = mid
            else:
                hi = mid
        tols[key] = float(np.sqrt(lo * hi))
    return tols


def store_from(tols: dict[str, float]):
    stats = {"bytes": 0, "values": 0}

    def cb(k, v, layer):
        kh, vh = np.empty_like(k), np.empty_like(v)
        for kind, tensor, out in (("k", k, kh), ("v", v, vh)):
            tol = tols[group_of(layer, kind)]
            for h in range(tensor.shape[0]):
                blob = flat.encode_matrix(tensor[h], tol, block=BLOCK)
                out[h] = flat.decode_matrix(blob)
                stats["bytes"] += len(blob)
                stats["values"] += tensor[h].size
        return kh, vh

    return cb, stats


def measure(model, ids, base, tols) -> dict:
    cb, st = store_from(tols)
    t0 = time.perf_counter()
    logits = model.forward(ids, kv_store=cb)
    return {"bits": 8 * st["bytes"] / st["values"],
            "kl": kl_divergence(base, logits),
            "nll_delta": nll(logits, ids) - nll(base, ids),
            "top1_same": bool(int(np.argmax(logits[-1])) == int(np.argmax(base[-1]))),
            "seconds": round(time.perf_counter() - t0, 1)}


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    out_path = RESULTS / "alloc_e2e.json"
    tok, model = Tokenizer(), GPT2()
    ids = tok.encode(long_text())[:T]
    base = model.forward(ids)
    cap = []
    model.forward(ids, capture_kv=cap)
    keys = [group_of(L, kind) for L in range(len(cap)) for kind in ("k", "v")]

    budgets = {key: BASE_BITS for key in keys}
    uniform = measure(model, ids, base, calibrate(cap, budgets))
    print(f"uniform 6 bits:  {uniform['bits']:.2f} bit  KL {uniform['kl']:.2e}", flush=True)
    state = {"tokens": T, "block": BLOCK, "uniform": uniform, "probes": {}}

    for i, key in enumerate(keys):
        probe = dict(budgets)
        probe[key] = PROBE_BITS
        got = measure(model, ids, base, calibrate(cap, probe))
        state["probes"][key] = got
        print(f"  probe {key} at 7 bits: KL {got['kl']:.2e} "
              f"(gain {uniform['kl'] - got['kl']:+.2e})", flush=True)
        out_path.write_text(json.dumps(state, indent=2), encoding="utf-8")

    gains = {key: uniform["kl"] - row["kl"] for key, row in state["probes"].items()}
    order = sorted(keys, key=lambda key: gains[key], reverse=True)
    half = len(keys) // 2
    alloc = {key: (PROBE_BITS if key in order[:half] else BASE_BITS - 1.0) for key in keys}
    state["gains"] = gains
    state["alloc"] = alloc
    final = measure(model, ids, base, calibrate(cap, alloc))
    print(f"allocated (top half +1 bit): {final['bits']:.2f} bit  KL {final['kl']:.2e}", flush=True)
    state["allocated"] = final

    int6_store, int6_stats = store_for("int6")
    logits = model.forward(ids, kv_store=int6_store)
    state["int6"] = {"bits": 8 * int6_stats["bytes"] / int6_stats["values"],
                     "kl": kl_divergence(base, logits),
                     "nll_delta": nll(logits, ids) - nll(base, ids)}
    print(f"int6 reference:  {state['int6']['bits']:.2f} bit  KL {state['int6']['kl']:.2e}")
    out_path.write_text(json.dumps(state, indent=2), encoding="utf-8")
    print("->", out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
