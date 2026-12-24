"""Quality per bit for the KV cache: the codec against integer packing and bfloat16.

    python3 -m experiments.kv_squeeze.run

Every row is one full forward pass of GPT-2 124M with the cache replaced by a store that
decodes exactly what it encoded. Quality is reported as the change in mean NLL, the mean
per-token KL to the exact model, and whether the top-1 token survives.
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

from experiments.ai_attention.model import GPT2, Tokenizer
from experiments.ai_attention.run import nll
from experiments.ai_attention.text import long_text
from experiments.kv_squeeze import stores, variants as V

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
ROOT = HERE.parents[1]

CANDIDATES = [                      # (store, tolerance, label)
    ("bf16", 0.0, "bf16"),
    ("int8", 0.0, "int8"),
    ("int6", 0.0, "int6"),
    ("int4", 0.0, "int4"),
    ("bzt", 1e-2, "bzt 1e-2"),
    ("flat", 1e-1, "flat 1e-1"),
    ("flat", 3e-2, "flat 3e-2"),
    ("flat", 1e-2, "flat 1e-2"),
    ("flat+qalloc", 3e-2, "flat 3e-2 + qalloc"),
]
LONG_CONTEXT_CANDIDATES = ["bf16", "int8", "int4", "flat 1e-1", "flat 3e-2"]


def kl_divergence(base: np.ndarray, other: np.ndarray) -> float:
    z = base - base.max(-1, keepdims=True)
    logp = z - np.log(np.exp(z).sum(-1, keepdims=True))
    w = other - other.max(-1, keepdims=True)
    logq = w - np.log(np.exp(w).sum(-1, keepdims=True))
    return float((np.exp(logp) * (logp - logq)).sum(-1).mean())


def run_context(model: GPT2, ids: list[int], wanted: list[str]) -> tuple[list[dict], dict]:
    base = model.forward(ids)
    b_nll, b_top = nll(base, ids), int(np.argmax(base[-1]))
    rows = []
    for name, tol, label in CANDIDATES:
        if label not in wanted:
            continue
        qweights = None
        if name == "flat+qalloc":
            cap, qs = [], []
            model.forward(ids, capture_kv=cap, capture_q=qs)
            qweights = {h: V.sensitivity_weights(qs[0][h]) for h in range(cap[0][0].shape[0])}
        store, stats = stores.store_for(name, tol or 1e-2, qweights)
        t0 = time.perf_counter()
        logits = model.forward(ids, kv_store=store)
        elapsed = time.perf_counter() - t0
        rows.append({
            "tokens": len(ids), "store": name, "label": label, "tolerance": tol,
            "bits_per_value": 8 * stats["bytes"] / stats["values"],
            "compression_vs_float32": 32 / (8 * stats["bytes"] / stats["values"]),
            "nll": nll(logits, ids), "nll_base": b_nll, "nll_delta": nll(logits, ids) - b_nll,
            "kl_mean": kl_divergence(base, logits),
            "logit_rel_l2": float(np.linalg.norm(logits - base) / np.linalg.norm(base)),
            "top1_same": bool(int(np.argmax(logits[-1])) == b_top),
            "seconds": elapsed,
        })
        print(f"  {label:20s} {rows[-1]['bits_per_value']:5.2f} bit  "
              f"dNLL {rows[-1]['nll_delta']:+.5f}  KL {rows[-1]['kl_mean']:.2e}  "
              f"top1 {rows[-1]['top1_same']}", flush=True)
    return rows, {"tokens": len(ids), "nll_base": b_nll, "top1_base": b_top}


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    tok, model = Tokenizer(), GPT2()
    all_ids = tok.encode(long_text())

    rows = []
    meta = {"python": sys.version.split()[0], "numpy": np.__version__,
            "platform": platform.platform(), "contexts": {},
            "text_sha256": hashlib.sha256(" ".join(map(str, all_ids)).encode()).hexdigest()}

    print("512 tokens:")
    r512, m512 = run_context(model, all_ids[:512], [c[2] for c in CANDIDATES])
    rows += r512
    meta["contexts"]["512"] = m512

    print("1024 tokens:")
    r1024, m1024 = run_context(model, all_ids[:1024], LONG_CONTEXT_CANDIDATES)
    rows += r1024
    meta["contexts"]["1024"] = m1024

    with (RESULTS / "quality.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    meta["elapsed_s"] = round(time.perf_counter() - t0, 1)
    meta["source_sha256"] = {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
                             for p in ("bztqdi/flat.py", "bztqdi/fast2l.py",
                                       "experiments/kv_squeeze/stores.py")}
    (RESULTS / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"{meta['elapsed_s']}s -> {RESULTS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
