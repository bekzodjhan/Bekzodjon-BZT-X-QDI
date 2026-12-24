"""Squeeze the KV cache to six bits: block size, clipping, and per-tensor allocation.

    python3 -m experiments.kv_squeeze.sweep

The target is fixed in advance and set by the competition: **beat int6 (6.06 bits, per-token
KL 6.2e-4) at the same bit count**. Three levers are measured one at a time, then together:

    block   how many values share one min/max header (32/64/128/256)
    clip    use a central quantile range instead of min/max, so one outlier cannot widen
            every other value's quantiser; the reported cost is how many values lose the bound
    alloc   give each (layer, head, key/value) tensor its own tolerance, taken from the
            measured sensitivity of that tensor, at a fixed total budget
"""
from __future__ import annotations

import csv
import json
import pathlib
import sys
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
TARGET_BITS = 6.0
T = 512
BASE_TOL = 1e-2


# --------------------------------------------------------------- sensitivity

def measure_sensitivity(model: GPT2, ids: list[int], tol: float = BASE_TOL):
    """Per (layer, head, kind) sensitivity: how much the attention output moves, measured.

    For every tensor the real quantisation error at `tol` is applied, the layer's attention
    output recomputed from the captured q, k, v and probabilities, and the relative change
    recorded. It is a local measure: cross-layer propagation is not part of it, which is why
    the end-to-end KL is the number that decides.
    """
    sens: dict[tuple[int, int, str], float] = {}
    captured: list[tuple[np.ndarray, np.ndarray]] = []

    def hook(L: int, q: np.ndarray, k: np.ndarray, v: np.ndarray, P: np.ndarray) -> None:
        for h in range(k.shape[0]):
            ph = P[h]
            base = ph @ v[h]
            denom = float(np.linalg.norm(base)) or 1.0
            k_hat = flat.decode_matrix(flat.encode_matrix(k[h], tol))
            v_hat = flat.decode_matrix(flat.encode_matrix(v[h], tol))
            s_hat = q[h] @ k_hat.T / np.sqrt(k.shape[2])
            s = q[h] @ k[h].T / np.sqrt(k.shape[2])
            p_hat = np.exp(s_hat - s_hat.max(-1, keepdims=True))
            p_hat /= p_hat.sum(-1, keepdims=True)
            sens[(L, h, "k")] = float(np.linalg.norm(p_hat @ v[h] - base) / denom)
            sens[(L, h, "v")] = float(np.linalg.norm(ph @ v_hat - base) / denom)

    model.forward(ids, want_attention=True, capture_kv=captured, layer_hook=hook)
    return sens


def tolerance_map(sens: dict[tuple[int, int, str], float], scale: float) -> dict:
    """Tolerance per tensor: `scale` divided by the tensor's measured sensitivity."""
    ref = float(np.median(list(sens.values()))) or 1.0
    return {key: scale * ref / value for key, value in sens.items()}


def alloc_store(tols: dict) -> tuple:
    stats = {"bytes": 0, "values": 0}

    def store(k: np.ndarray, v: np.ndarray, layer: int):
        kh = np.empty_like(k)
        vh = np.empty_like(v)
        for h in range(k.shape[0]):
            for kind, matrix, out in (("k", k[h], kh), ("v", v[h], vh)):
                tol = tols[(layer, h, kind)]
                blob = flat.encode_matrix(matrix, tol)
                out[h] = flat.decode_matrix(blob)
                stats["bytes"] += len(blob)
                stats["values"] += matrix.size
        return kh, vh

    return store, stats


# --------------------------------------------------------------- measurement

def bits_of(cap: list, block: int, clip: float, tol: float) -> float:
    total = 0
    values = 0
    for k, v in cap:
        for matrix in (k, v):
            for h in range(matrix.shape[0]):
                head = matrix[h]
                for i in range(head.shape[1]):
                    blob = flat.encode_channel(np.ascontiguousarray(head[:, i]), tol,
                                               block=block, clip=clip)
                    total += len(blob)
                    values += head.shape[0]
    return 8 * total / values


def calibrate(cap: list, block: int, clip: float, target: float = TARGET_BITS) -> float:
    """Bisect the tolerance so the encoded cache costs `target` bits per value."""
    lo, hi = 1e-4, 1.0
    for _ in range(6):
        mid = np.sqrt(lo * hi)
        if bits_of(cap, block, clip, mid) > target:
            lo = mid
        else:
            hi = mid
    return float(np.sqrt(lo * hi))


def run_store(model: GPT2, ids: list[int], base: np.ndarray, store, stats) -> dict:
    t0 = time.perf_counter()
    logits = model.forward(ids, kv_store=store)
    return {"bits_per_value": 8 * stats["bytes"] / stats["values"],
            "kl_mean": kl_divergence(base, logits), "nll_delta": nll(logits, ids) - nll(base, ids),
            "top1_same": bool(int(np.argmax(logits[-1])) == int(np.argmax(base[-1]))),
            "seconds": time.perf_counter() - t0}


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    t_start = time.perf_counter()
    tok, model = Tokenizer(), GPT2()
    ids = tok.encode(long_text())[:T]
    base = model.forward(ids)
    nll_base = nll(base, ids)
    print(f"{T} tokens, base NLL {nll_base:.4f}")

    cap: list[tuple[np.ndarray, np.ndarray]] = []
    model.forward(ids, capture_kv=cap)

    rows = []
    for block in (64, 128, 192):
        for clip in (1.0, 0.995):
            tol = calibrate(cap, block, clip)
            def make(block=block, clip=clip, tol=tol):
                st = {"bytes": 0, "values": 0}

                def cb(k, v, layer):
                    kh, vh = np.empty_like(k), np.empty_like(v)
                    for h in range(k.shape[0]):
                        for matrix, out in ((k[h], kh), (v[h], vh)):
                            blob = flat.encode_matrix(matrix, tol, block=block, clip=clip)
                            out[h] = flat.decode_matrix(blob)
                            st["bytes"] += len(blob)
                            st["values"] += matrix.size
                    return kh, vh

                return cb, st
            cb, st = make()
            got = run_store(model, ids, base, cb, st)
            rows.append({"config": f"flat b{block} clip{clip:g}", "block": block, "clip": clip,
                         "tolerance": tol, "alloc": "uniform", **got})
            print(f"  {rows[-1]['config']:22s} {got['bits_per_value']:5.2f} bit  "
                  f"KL {got['kl_mean']:.2e}  {got['seconds']:.0f}s", flush=True)

    sens = measure_sensitivity(model, ids)
    print(f"sensitivity spread (max/median): {max(sens.values()) / np.median(list(sens.values())):.1f}x")
    lo, hi = 1e-4, 1.0
    for _ in range(7):
        mid = np.sqrt(lo * hi)
        tols = tolerance_map(sens, mid)
        store, stats = alloc_store(tols)
        model.forward(ids, kv_store=store)
        bits = 8 * stats["bytes"] / stats["values"]
        if bits > TARGET_BITS:
            lo = mid
        else:
            hi = mid
    tols = tolerance_map(sens, float(np.sqrt(lo * hi)))
    store, stats = alloc_store(tols)
    got = run_store(model, ids, base, store, stats)
    rows.append({"config": "flat alloc clip1", "block": 64, "clip": 1.0,
                 "tolerance": float(np.sqrt(lo * hi)), "alloc": "sensitivity", **got})
    print(f"  flat alloc              {got['bits_per_value']:5.2f} bit  KL {got['kl_mean']:.2e}")

    int6_store, int6_stats = store_for("int6")
    got = run_store(model, ids, base, int6_store, int6_stats)
    rows.append({"config": "int6 reference", "block": 0, "clip": 0.0, "tolerance": 0.0,
                 "alloc": "int", **got})
    print(f"  int6                    {got['bits_per_value']:5.2f} bit  KL {got['kl_mean']:.2e}")

    with (RESULTS / "sweep.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    (RESULTS / "sweep_meta.json").write_text(json.dumps(
        {"tokens": T, "nll_base": nll_base, "target_bits": TARGET_BITS,
         "sensitivity_median": float(np.median(list(sens.values()))),
         "sensitivity_max": float(max(sens.values())),
         "elapsed_s": round(time.perf_counter() - t_start, 1)}, indent=2), encoding="utf-8")
    print(f"-> {RESULTS / 'sweep.csv'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
