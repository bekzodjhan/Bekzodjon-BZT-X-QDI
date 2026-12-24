"""Strike 2: sell the bound, not the bits.

int8 is excellent on average and silent about its worst case. Flat mode takes a tolerance and
keeps it, so its worst case is a number you can write down before seeing the data. This script
measures, at a comparable bit count, what each store can *promise* and what it actually does:

    stated bound     int8: amax(channel)/254 (needs the data); flat: tol * span(block)
    worst value      max |x - x_hat| over every cached value
    worst score      max |q . (k_hat - k)| over every query, divided by sqrt(d)
    worst row drift  max L1 distance between the exact and the quantised attention row
    top-1 flips      rows where the winning key changes
    small-value loss fraction of values whose relative error exceeds 0.5

The point is not that flat wins on KL — it does not (see SIX_BIT_REPORT). The point is that a
guarantee is a different product, and it is measurable.
"""
from __future__ import annotations

import json
import pathlib

import numpy as np

from bztqdi import flat
from experiments.ai_attention.model import GPT2, Tokenizer
from experiments.ai_attention.text import long_text

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
T = 512
BLOCK = 192


def int8_roundtrip(x: np.ndarray) -> np.ndarray:
    amax = np.abs(x).max(axis=0)
    amax = np.where(amax == 0, 1.0, amax)
    scale = amax / 255.0
    return np.round(x / scale).clip(-255, 255) * scale


def int8_bound(x: np.ndarray) -> float:
    amax = np.abs(x).max(axis=0)
    return float(amax.max() / 510.0)      # half a step, worst channel


def flat_roundtrip(x: np.ndarray, tol: float) -> np.ndarray:
    return flat.decode_matrix(flat.encode_matrix(x, tol, block=BLOCK))


def flat_block_bounds(x: np.ndarray, tol: float) -> np.ndarray:
    """The bound flat can state for every value: tol * span(block), known from the header."""
    bounds = []
    for i in range(x.shape[1]):
        channel = x[:, i]
        for start in range(0, channel.size, BLOCK):
            block = channel[start:start + BLOCK]
            bounds.append(np.full(block.size, tol * float(np.ptp(block))))
    return np.concatenate(bounds)


def flat_bound(x: np.ndarray, tol: float) -> float:
    return float(flat_block_bounds(x, tol).max())


def calibrate_tol(tensors, target_bits: float) -> float:
    lo, hi = 1e-5, 1.0
    for _ in range(14):
        mid = np.sqrt(lo * hi)
        total = values = 0
        for t in tensors:
            for h in range(t.shape[0]):
                blob = flat.encode_matrix(t[h], mid, block=BLOCK)
                total += len(blob)
                values += t[h].size
        if 8 * total / values > target_bits:
            lo = mid
        else:
            hi = mid
    return float(np.sqrt(lo * hi))


def small_loss(x: np.ndarray, x_hat: np.ndarray) -> float:
    with np.errstate(divide="ignore", invalid="ignore"):
        rel = np.abs(x_hat - x) / np.abs(x)
    rel = rel[np.abs(x) > 0]
    return float(np.mean(rel > 0.5))


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    tok, model = Tokenizer(), GPT2()
    ids = tok.encode(long_text())[:T]

    cap = []
    model.forward(ids, capture_kv=cap, want_attention=False)
    all_k = [row[0] for row in cap]
    all_v = [row[1] for row in cap]

    tol8 = calibrate_tol(all_k + all_v, 8.0)
    tol7 = calibrate_tol(all_k + all_v, 7.0)
    print(f"flat tolerance at ~8 bits: {tol8:.3e}, at ~7 bits: {tol7:.3e}")

    state = {"tokens": T, "block": BLOCK, "tol_at_8_bits": tol8, "tol_at_7_bits": tol7,
             "stores": {}}

    def evaluate(name: str, quant, bound_of, bound_tol: float = 0.0) -> None:
        worst_value = worst_score = worst_row = 0.0
        flips = rows = 0
        bound = 0.0
        small = 0.0
        n = 0
        block_bounds: list[np.ndarray] = []

        def hook(L: int, q: np.ndarray, k: np.ndarray, v: np.ndarray, P: np.ndarray) -> None:
            nonlocal worst_value, worst_score, worst_row, flips, rows, bound, small, n
            for h in range(k.shape[0]):
                kh = quant(k[h])
                vh = quant(v[h]) if name != "flat-v-only" else v[h]
                delta_k = kh - k[h]
                worst_value = max(worst_value, float(np.abs(delta_k).max()),
                                  float(np.abs(vh - v[h]).max()))
                bound = max(bound, bound_of(k[h]), bound_of(v[h]))
                if name.startswith("flat"):
                    block_bounds.append(flat_block_bounds(k[h], bound_tol))
                    block_bounds.append(flat_block_bounds(v[h], bound_tol))
                small += small_loss(k[h], kh) * k[h].size
                n += k[h].size
                # the score error is measured on the raw product; the mask only matters for rows
                raw = q[h] @ k[h].T / np.sqrt(k.shape[2])
                raw_hat = q[h] @ kh.T / np.sqrt(k.shape[2])
                worst_score = max(worst_score, float(np.abs(raw_hat - raw).max()))
                mask = np.triu(np.full((k[h].shape[0],) * 2, -np.inf), k=1)
                scores = raw + mask
                s_hat = raw_hat + mask
                p = P[h]
                w = np.exp(s_hat - s_hat.max(-1, keepdims=True))
                p_hat = w / w.sum(-1, keepdims=True)
                worst_row = max(worst_row, float(np.abs(p_hat - p).sum(-1).max()))
                flips += int(np.sum(np.argmax(p_hat, -1) != np.argmax(p, -1)))
                rows += p.shape[0]

        model.forward(ids, want_attention=True, layer_hook=hook)
        entry = state["stores"][name] = {
            "stated_bound": bound,
            "worst_value_error": worst_value,
            "bound_holds": bool(worst_value <= bound * 1.05),
            "worst_score_error": worst_score,
            "worst_row_l1": worst_row,
            "top1_flips": flips, "rows": rows,
            "small_value_loss": small / n,
        }
        if block_bounds:
            all_bounds = np.concatenate(block_bounds)
            entry["per_value_bound_p50"] = float(np.percentile(all_bounds, 50))
            entry["per_value_bound_p95"] = float(np.percentile(all_bounds, 95))
            entry["per_value_bound_max"] = float(all_bounds.max())
            entry["covered_at_1e-2"] = float(np.mean(all_bounds <= 1e-2))
            entry["covered_at_5e-2"] = float(np.mean(all_bounds <= 5e-2))
        print(f"  {name:12s} bound {bound:.2e}  worst {worst_value:.2e}  "
              f"score {worst_score:.2e}  row {worst_row:.2e}  flips {flips}/{rows}  "
              f"small-loss {small / n:.4f}", flush=True)
        if block_bounds:
            b = state["stores"][name]
            print(f"               per-value bound p50 {b['per_value_bound_p50']:.1e} "
                  f"p95 {b['per_value_bound_p95']:.1e} max {b['per_value_bound_max']:.1e} "
                  f"covered@1e-2 {b['covered_at_1e-2']:.3f}", flush=True)

    evaluate("int8", int8_roundtrip, int8_bound)
    evaluate("flat 8 bits", lambda x: flat_roundtrip(x, tol8), lambda x: flat_bound(x, tol8), tol8)
    evaluate("flat 7 bits", lambda x: flat_roundtrip(x, tol7), lambda x: flat_bound(x, tol7), tol7)

    (RESULTS / "bound.json").write_text(json.dumps(state, indent=2), encoding="utf-8")
    print("->", RESULTS / "bound.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
