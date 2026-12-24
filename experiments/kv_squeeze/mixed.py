"""Strike 4: keys and values do not deserve the same number of bits.

The corrected harness says values matter about 3x more than keys at the margin (mean KL gain per
extra bit: 3.64e-4 for values, 1.20e-4 for keys). Layer-by-layer allocation failed because KL is
not additive across layers; this is a *single split* across one axis, which does not need
additivity — the cache spends 6 bits on average either way:

    k at 4 bits, v at 8 bits        k at 5, v at 7        k at 6, v at 6 (= int6)

Both stores here use per-channel symmetric integers (no per-block header), so the only difference
between the rows is the split. A flat-mode row is measured too, to separate "asymmetric precision"
from "our format".
"""
from __future__ import annotations

import json
import pathlib

import numpy as np

from bztqdi import flat
from experiments.ai_attention.model import GPT2, Tokenizer
from experiments.ai_attention.run import nll
from experiments.ai_attention.text import long_text
from experiments.kv_squeeze.run import kl_divergence

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"


def int_quant(x: np.ndarray, levels: int) -> np.ndarray:
    amax = np.abs(x).max(axis=0)
    amax = np.where(amax == 0, 1.0, amax)
    scale = amax / (levels - 1)
    return np.round(x / scale).clip(-(levels - 1), levels - 1) * scale


def int_store(k_bits: int, v_bits: int):
    stats = {"bytes": 0, "values": 0}

    def cb(k, v, layer):
        kh = np.empty_like(k)
        vh = np.empty_like(v)
        for tensor, out, bits in ((k, kh, k_bits), (v, vh, v_bits)):
            levels = 1 << bits
            for h in range(tensor.shape[0]):
                out[h] = int_quant(tensor[h], levels)
                stats["bytes"] += bits * tensor[h].size // 8 + 4 * tensor[h].shape[1]
                stats["values"] += tensor[h].size
        return kh, vh

    return cb, stats


def flat_kind_store(k_tol: float, v_tol: float, block: int = 128):
    stats = {"bytes": 0, "values": 0}

    def cb(k, v, layer):
        kh = np.empty_like(k)
        vh = np.empty_like(v)
        for tensor, out, tol in ((k, kh, k_tol), (v, vh, v_tol)):
            for h in range(tensor.shape[0]):
                blob = flat.encode_matrix(tensor[h], tol, block=block)
                out[h] = flat.decode_matrix(blob)
                stats["bytes"] += len(blob)
                stats["values"] += tensor[h].size
        return kh, vh

    return cb, stats


def measure(model, ids, base, store_factory, *args) -> dict:
    cb, st = store_factory(*args)
    logits = model.forward(ids, kv_store=cb)
    return {"bits": 8 * st["bytes"] / st["values"], "kl": kl_divergence(base, logits),
            "nll_delta": nll(logits, ids) - nll(base, ids),
            "top1_same": bool(int(np.argmax(logits[-1])) == int(np.argmax(base[-1])))}


def calibrate_flat_split(cap, k_target: float, v_target: float, block: int = 128) -> tuple[float, float]:
    def bits_of(kind: str, tol: float) -> float:
        total = values = 0
        for k, v in cap:
            tensor = k if kind == "k" else v
            for h in range(tensor.shape[0]):
                total += len(flat.encode_matrix(tensor[h], tol, block=block))
                values += tensor[h].size
        return 8 * total / values

    def bisect(kind: str, target: float) -> float:
        lo, hi = 1e-5, 1.0
        for _ in range(16):
            mid = np.sqrt(lo * hi)
            if bits_of(kind, mid) > target:
                lo = mid
            else:
                hi = mid
        return float(np.sqrt(lo * hi))

    return bisect("k", k_target), bisect("v", v_target)


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    tok, model = Tokenizer(), GPT2()
    state = {"tokens": {}, "rows": []}
    for tokens in (512, 1024):
        ids = tok.encode(long_text())[:tokens]
        base = model.forward(ids)
        cap = []
        model.forward(ids, capture_kv=cap)
        state["tokens"][str(tokens)] = {"nll_base": nll(base, ids)}
        for kb, vb in ((4, 8), (5, 7), (6, 6), (3, 9), (8, 4)):
            got = measure(model, ids, base, int_store, kb, vb)
            state["rows"].append({"tokens": tokens, "kind": "int", "k_bits": kb, "v_bits": vb, **got})
            print(f"  {tokens:4d} int k{kb}/v{vb}: {got['bits']:.2f} bit  KL {got['kl']:.2e}", flush=True)
        if tokens == 512:
            k_tol, v_tol = calibrate_flat_split(cap, 4.2, 7.8)
            got = measure(model, ids, base, flat_kind_store, k_tol, v_tol)
            state["rows"].append({"tokens": tokens, "kind": "flat", "k_bits": 4, "v_bits": 8,
                                  "k_tol": k_tol, "v_tol": v_tol, **got})
            print(f"  {tokens:4d} flat k~4/v~8: {got['bits']:.2f} bit  KL {got['kl']:.2e}", flush=True)

    best = min((r for r in state["rows"] if r["tokens"] == 512), key=lambda r: r["kl"])
    state["best_512"] = best
    (RESULTS / "mixed.json").write_text(json.dumps(state, indent=2), encoding="utf-8")
    print("best at 512:", best["kind"], f"k{best['k_bits']}/v{best['v_bits']}",
          f"{best['bits']:.2f} bit KL {best['kl']:.2e}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
