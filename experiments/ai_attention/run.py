"""What attention and the KV cache cost when they are stored, measured inside GPT-2 124M.

    python3 -m experiments.ai_attention.run

Three measurements, no simulations:

    kernel    BZT-R32 encode/decode on 10 M values (bit-identical to the reference)
    kv        keys and values quantised layer by layer, then the model run again: bits per
              value, NLL change, logit drift, top-1 agreement
    maps      attention probabilities stored in four 4-byte formats: output error, and how
              many bits of the dominant weight survive
"""
from __future__ import annotations

import csv
import hashlib
import json
import pathlib
import platform
import sys
import time

import numpy as np

from bztqdi import fast32, formats
from experiments.ai_attention import kv
from experiments.ai_attention.model import GPT2, Tokenizer
from experiments.ai_attention.text import ALICE

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
ROOT = HERE.parents[1]
T_LONG = 256
T_SHORT = 64
TOLERANCES = (1e-2, 1e-3)
MAP_LAYERS = (0, 5, 11)
ROW_STRIDE = 16                    # attention rows sampled for the storage comparison


def nll(logits: np.ndarray, ids: list[int]) -> float:
    """Mean negative log-likelihood of the tokens that follow the first one (nats)."""
    z = logits[:-1]
    z = z - z.max(-1, keepdims=True)
    logp = z - np.log(np.exp(z).sum(-1, keepdims=True))
    return float(-logp[np.arange(len(ids) - 1), np.array(ids[1:])].mean())


def van_der_corput(n: int) -> np.ndarray:
    """Bit-reversal sequence in [0, 1): deterministic, no RNG, evenly covering the domain."""
    idx = np.arange(1, n + 1, dtype=np.uint64)
    out = np.zeros(n, dtype=np.float64)
    for b in range(32):
        out += ((idx >> np.uint64(b)) & np.uint64(1)).astype(np.float64) * 2.0 ** -(b + 1)
    return out


def kernel_input(n: int = 10_000_000) -> np.ndarray:
    """Half the values near one edge, half in the middle: the regime the format is for."""
    v = van_der_corput(n)
    u = 10.0 ** (-8.0 + 8.0 * v)
    return np.where(v < 0.5, u, 1.0 - u)


def kernel_block() -> dict:
    x = kernel_input()
    ref = formats.bzt32_encode(x)
    t0 = time.perf_counter(); codes = fast32.encode(x); enc = time.perf_counter() - t0
    t0 = time.perf_counter(); back = fast32.decode(codes); dec = time.perf_counter() - t0
    mb = x.nbytes / 1e6
    return {"values": int(x.size), "identical_to_reference": bool(np.array_equal(codes, ref)),
            "decode_max_abs_gap": float(np.max(np.abs(back - formats.bzt32_decode(ref)))),
            "encode_ms": 1000 * enc, "decode_ms": 1000 * dec,
            "encode_mb_s": mb / enc, "decode_mb_s": mb / dec}


def kv_block(model: GPT2, tok: Tokenizer, ids: list[int]) -> tuple[list[dict], dict]:
    base = model.forward(ids)
    base_nll = nll(base, ids)
    base_top = int(np.argmax(base[-1]))
    rows, values = [], None
    for tol in TOLERANCES:
        store, stats = kv.make_store(tol)
        t0 = time.perf_counter()
        logits = model.forward(ids, kv_store=store)
        elapsed = time.perf_counter() - t0
        values = stats["values"]
        rows.append({
            "tolerance": tol,
            "bits_per_value": 8 * stats["bytes"] / stats["values"],
            "bytes": stats["bytes"], "float32_bytes": 4 * stats["values"],
            "compression_vs_float32": (4 * stats["values"]) / stats["bytes"],
            "nll": nll(logits, ids), "nll_base": base_nll,
            "nll_delta": nll(logits, ids) - base_nll,
            "logit_rel_l2": float(np.linalg.norm(logits - base) / np.linalg.norm(base)),
            "logit_max_abs_delta": float(np.max(np.abs(logits - base))),
            "top1_same": bool(int(np.argmax(logits[-1])) == base_top),
            "encode_s": elapsed,
        })
    return rows, {"values": values, "nll_base": base_nll, "top1_base": base_top,
                  "tokens": len(ids)}


def maps_block(model: GPT2, ids: list[int]) -> tuple[list[dict], dict]:
    captured: list = []
    logits, maps = model.forward(ids, want_attention=True, capture_kv=captured)
    fmt_fns = {"bf16": formats.bf16_roundtrip, "f32": formats.f32_roundtrip,
               "posit32": formats.posit32_roundtrip, "bztr32": fast32.roundtrip,
               "f64": formats.f64_roundtrip}
    caps = {"bf16": 8.0, "f32": 24.0, "posit32": 30.0, "bztr32": 24.0, "f64": 53.0}
    rows = []
    for layer in MAP_LAYERS:
        P = maps[layer]
        _, v = captured[layer]
        for h in range(P.shape[0]):
            rows_idx = np.arange(0, P.shape[1], ROW_STRIDE)
            p = P[h][rows_idx]
            o = p @ v[h]
            pmax = p.max(-1)
            top = p[np.arange(p.shape[0]), p.argmax(-1)]
            for name, fn in fmt_fns.items():
                flat = np.asarray(fn(p.ravel()), dtype=np.float64).reshape(p.shape)
                p_hat = np.clip(flat, 0.0, None)
                s = p_hat.sum(-1, keepdims=True)
                p_hat = np.where(s > 0, p_hat / s, p_hat)
                o_hat = p_hat @ v[h]
                rows.append({
                    "layer": layer, "head": h, "format": name,
                    "rows": int(p.shape[0]), "keys": int(p.shape[1]),
                    "rel_out_err": float(np.linalg.norm(o - o_hat) / np.linalg.norm(o)),
                    "pmax_median": float(np.median(pmax)),
                    "frac_rows_pmax_above_half": float(np.mean(pmax > 0.5)),
                    "bits_on_top_u": float(np.median(fast32.bits_on_u(top, np.array(fn(top)),
                                                                      cap=caps[name]))),
                })
    return rows, {"nll_base": nll(logits, ids), "tokens": len(ids), "layers": list(MAP_LAYERS)}


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    tok = Tokenizer()
    model = GPT2()
    ids_long = tok.encode(ALICE)[:T_LONG]

    kern = kernel_block()
    kv_rows, kv_meta = kv_block(model, tok, ids_long)
    map_rows, map_meta = maps_block(model, ids_long)

    with (RESULTS / "kv.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(kv_rows[0]))
        w.writeheader(); w.writerows(kv_rows)
    with (RESULTS / "maps.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(map_rows[0]))
        w.writeheader(); w.writerows(map_rows)
    meta = {
        "python": sys.version.split()[0], "numpy": np.__version__,
        "platform": platform.platform(),
        "model": "gpt2 (124M), safetensors, float64 forward",
        "text_sha256": hashlib.sha256(ALICE.encode()).hexdigest(),
        "tokens_long": T_LONG, "tokens_short": T_SHORT,
        "tolerance": TOLERANCES, "row_stride": ROW_STRIDE,
        "kernel": kern, "kv_meta": kv_meta, "map_meta": map_meta,
        "elapsed_s": round(time.perf_counter() - t0, 1),
        "source_sha256": {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
                          for p in ("bztqdi/fast32.py", "bztqdi/fast2l.py",
                                    "experiments/ai_attention/model.py")},
    }
    (RESULTS / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    print(f"kernel: 10M values encode {kern['encode_ms']:.1f} ms "
          f"({kern['encode_mb_s']:.0f} MB/s), decode {kern['decode_ms']:.1f} ms, "
          f"identical={kern['identical_to_reference']}")
    print(f"kv cache, {kv_meta['tokens']} tokens, {kv_meta['values']} values, "
          f"base NLL {kv_meta['nll_base']:.4f} nats:")
    for r in kv_rows:
        print(f"  tol {r['tolerance']:.0e}: {r['bits_per_value']:5.2f} bits/value "
              f"({r['compression_vs_float32']:.2f}x vs f32)  NLL {r['nll']:.4f} "
              f"(d {r['nll_delta']:+.5f})  logit rel L2 {r['logit_rel_l2']:.2e}  "
              f"top1 same: {r['top1_same']}")
    print("attention maps:")
    for name in ("bf16", "f32", "posit32", "bztr32", "f64"):
        sel = [r for r in map_rows if r["format"] == name]
        print(f"  {name:8s} out err {np.median([r['rel_out_err'] for r in sel]):.2e}   "
              f"bits on top u {np.median([r['bits_on_top_u'] for r in sel]):5.1f}   "
              f"rows with pmax>0.5: {np.mean([r['frac_rows_pmax_above_half'] for r in sel]):.3f}")
    print(f"{meta['elapsed_s']}s -> {RESULTS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
