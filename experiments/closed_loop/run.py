"""Closed loop: does the bound's currency survive the model, not just the row?

Everything before this measured the attention row. A KV cache is what actually gets stored, so the
question is whether a bit allocation derived from the Bekzodjon bound still wins after the model has
run on the quantised cache and produced logits.

Allocation over *channels* (the thing a cache stores), with the same water-filling form as WP-13:

    weight_j = sum_rows p_j (1 - p_j) q_j^2          (the Fisher weight of channel j)
    bits_j   = 1/2 log2(weight_j) + const,  mean(bits) = budget

Calibration is the first half of the token sequence; the measurement is the whole sequence, so the
allocation never sees the rows it is scored on.

Stores, all at the same average budget:

    int8          per-channel amax/254, the LLM.int8 baseline
    rel 8         every element to 8 bits of relative precision
    bound @ 8     channel bits by the Fisher weight, 8 bits average
    bound @ 12    the same, 12 bits average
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
CALIB = 256


def fisher_weights(attn, qs) -> np.ndarray:
    """weight_c = sum_rows q_{i,c}^2 * sum_j (p_ij(1-p_ij))^2 -- the diagonal Fisher guess.

    Kept for the record: it is the weight that the first closed-loop run used, and the measurement
    refused it. `variance_weights` is the derived one.
    """
    w = None
    for probs, q in zip(attn, qs):
        for h in range(probs.shape[0]):
            p = probs[h][:CALIB]                      # calibration rows, every key
            qh = q[h][:CALIB]                         # the queries of those rows
            per_row = ((p * (1.0 - p)) ** 2).sum(axis=1)          # (rows,)
            term = (qh ** 2).T @ per_row                          # (dim,)
            w = term if w is None else w + term
    return w


def variance_weights(attn, qs) -> np.ndarray:
    """The exact second-order channel sensitivity.

    A channel error `delta_j` shifts the scores by `q_j delta_j / sqrt(d)`, and the first-order
    change of p cancels because p is normalised. The KL is therefore second order:

        KL = 1/2 sum_rows sum_{i,i'} F_{i,i'} ds_i ds_{i'},   F = diag(p) - p p^T
           = (delta_j^2 / (2 d)) sum_rows Var_p(q_{.j})

    So the weight of channel j is the *variance of that channel's query coordinate under the
    attention distribution*, not `p(1-p) q^2`. That is what a derivation gives; the earlier weight
    was a guess, and the measurement refused it.
    """
    w = None
    for probs, q in zip(attn, qs):
        for h in range(probs.shape[0]):
            p = probs[h][:CALIB]                      # calibration rows
            qh = q[h]                                 # every key position
            var = (p @ (qh ** 2)) - (p @ qh) ** 2
            term = np.maximum(var, 0.0).sum(axis=0)
            w = term if w is None else w + term
    return w


def bits_from_weights(w: np.ndarray, budget: float, b_min: int = 4, b_max: int = 24) -> np.ndarray:
    w = np.where(w > 0, w, np.nanmin(np.where(w > 0, w, np.nan)))
    half = 0.5 * np.log2(w)
    bits = np.clip(np.round(half + (budget - half.mean())), b_min, b_max)
    flat = bits.ravel()
    target = int(round(budget * flat.size))
    for _ in range(256):
        diff = target - int(flat.sum())
        if diff == 0:
            break
        order = np.argsort(-w.ravel() * 2.0 ** (-2.0 * flat)) if diff > 0 else \
            np.argsort(w.ravel() * 2.0 ** (-2.0 * flat))
        step = 1 if diff > 0 else -1
        moved = 0
        for idx in order:
            if diff == 0:
                break
            new = flat[idx] + step
            if b_min <= new <= b_max:
                flat[idx] = new
                diff -= step
                moved += 1
        if moved == 0:
            break
    return flat.reshape(bits.shape).astype(np.int64)


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    tok, model = Tokenizer(), GPT2()
    ids = tok.encode(long_text())[:T]

    attn, qs = [], []
    logits0, _ = model.forward(ids, want_attention=True)
    attn = model.forward(ids, want_attention=True, capture_q=qs)[1]
    ids_arr = np.asarray(ids)
    def loss_of(logits):
        z = logits[:-1]
        z = z - z.max(-1, keepdims=True)
        logp = z - np.log(np.exp(z).sum(-1, keepdims=True))
        return float(-np.mean(logp[np.arange(len(ids_arr) - 1), ids_arr[1:]]))

    base_loss = loss_of(logits0)
    base_top = np.argmax(logits0, -1)
    print(f"baseline loss {base_loss:.4f}", flush=True)

    w = fisher_weights(attn, qs)
    wv = variance_weights(attn, qs)
    budget = 8.0
    out: dict = {"tokens": T, "calib": CALIB, "baseline_loss": base_loss, "stores": {}}

    def run(name: str, bits: np.ndarray | None, mode: str) -> None:
        def kv_store(k, v, L):
            if mode == "int8":
                amax = np.abs(k).max(axis=(0, 1), keepdims=True)
                scale = np.where(amax == 0, 1.0, amax / 254.0)
                k = np.round(k / scale).clip(-255, 255) * scale
            elif mode == "rel":
                k = A.store_relative_signed(k, bits)
            return k, v

        logits, maps = model.forward(ids, want_attention=True, kv_store=kv_store)
        p0 = np.concatenate([m.reshape(-1, m.shape[-1]) for m in attn])
        p1 = np.concatenate([m.reshape(-1, m.shape[-1]) for m in maps])
        kl = B.kl_categorical(p0, p1)
        top = np.argmax(logits, -1)
        e = {
            "mean_bits": float(np.mean(bits)) if bits is not None else 8.0,
            "loss": loss_of(logits),
            "loss_delta": loss_of(logits) - base_loss,
            "top1_agree": float(np.mean(top == base_top)),
            "row_kl_mean": float(np.nanmean(kl)),
            "row_kl_p99": float(np.nanpercentile(kl, 99)),
            "bits_at_max_weight": float(bits.max()) if bits is not None else 8.0,
            "bits_at_min_weight": float(bits.min()) if bits is not None else 8.0,
        }
        out["stores"][name] = e
        print(f"  {name:12s} bits {e['mean_bits']:.2f}  loss {e['loss']:.4f} "
              f"(+{e['loss_delta']:.4f})  top1 {e['top1_agree']:.4f}  "
              f"row-KL {e['row_kl_mean']:.3e}", flush=True)

    b8 = bits_from_weights(w, 8.0)
    b12 = bits_from_weights(w, 12.0)
    v8 = bits_from_weights(wv, 8.0)
    v12 = bits_from_weights(wv, 12.0)
    run("int8", None, "int8")
    run("rel 8", np.full(w.shape, 8, dtype=np.int64), "rel")
    run("fisher @ 8", b8, "rel")
    run("fisher @ 12", b12, "rel")
    run("var @ 8", v8, "rel")
    run("var @ 12", v12, "rel")

    order = sorted(out["stores"], key=lambda n: out["stores"][n]["loss"])
    out["order_by_loss"] = order
    (RESULTS / "closed_loop.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("order by loss:", order)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
