"""A format that fits the data: micro-float, a few exponent bits per element.

Block floating point failed at 5.5 bits (WP-25: perplexity x313) because one shared exponent per 16
elements cannot cover the dynamic range inside a key vector. The per-element relative store of
WP-24 needs a full exponent per element (b + 5 bits). The middle ground:

    per 64-element vector: base exponent (8 bits, 0.125 per element)
    per element:           sign(1) + exponent offset (e bits) + mantissa (m bits)

    total = 1 + e + m + 0.125 bits per element

With e = 2 the exponent covers 4 octaves below the vector max, which is what a real 4-bit float
gives up. Measured, packed, written to disk, read back, decoded.
"""
from __future__ import annotations

import json
import pathlib

import numpy as np

from experiments.ai_attention.model import GPT2, Tokenizer
from experiments.ai_attention.text import ALICE
from experiments.three_bits.run import nll

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
CASES = ((2, 3), (3, 4), (4, 5))


def encode(x: np.ndarray, e_bits: int, m_bits: int) -> tuple[bytes, dict]:
    x = np.asarray(x, dtype=np.float64)
    rows = x.reshape(-1, x.shape[-1])
    amax = np.abs(rows).max(axis=-1, keepdims=True)
    base = np.where(amax > 0, np.ceil(np.log2(np.where(amax > 0, amax, 1.0))), 0.0)
    mag = np.abs(rows)
    with np.errstate(divide="ignore"):
        e = np.where(mag > 0, np.floor(np.log2(np.where(mag > 0, mag, 1.0))), base)
    off = np.clip(base - e, 0, 2 ** e_bits - 1).astype(np.uint32)     # 0 = at the max
    level_scale = 2.0 ** (base - off)                                  # per-element exponent
    levels = 2 ** m_bits
    frac = np.where(mag > 0, mag / level_scale, 0.0)                    # in [1, 2) for live values
    mant = np.round((frac - 1.0) * levels).clip(0, levels - 1).astype(np.uint32)
    sign = (rows < 0).astype(np.uint32)
    code = (sign << (e_bits + m_bits)) | (off << m_bits) | mant
    width = 1 + e_bits + m_bits
    words = code.astype(">u2").view(np.uint8).reshape(-1, 2)      # codes can exceed 8 bits
    bits = np.unpackbits(words, axis=-1).reshape(-1, 16)[:, -width:].reshape(-1)
    base_bytes = (base.astype(np.int32) + 128).clip(0, 255).astype(np.uint8)
    buf = base_bytes.tobytes() + np.packbits(bits).tobytes()
    return buf, {"e_bits": e_bits, "m_bits": m_bits, "width": width, "levels": levels,
                 "shape": x.shape, "rows": rows.shape[0], "dim": rows.shape[1]}


def decode(buf: bytes, meta: dict) -> np.ndarray:
    n_rows, dim = meta["rows"], meta["dim"]
    e_bits, m_bits, width = meta["e_bits"], meta["m_bits"], meta["width"]
    levels = meta["levels"]
    base = np.frombuffer(buf[:n_rows], dtype=np.uint8).astype(np.int32) - 128
    bits = np.unpackbits(np.frombuffer(buf[n_rows:], dtype=np.uint8))
    codes = bits[: n_rows * dim * width].reshape(-1, width).astype(np.uint32)
    code = np.zeros(len(codes), dtype=np.uint32)
    for i in range(width):
        code = (code << 1) | codes[:, i]
    sign = (code >> (e_bits + m_bits)) & 1
    off = (code >> m_bits) & (2 ** e_bits - 1)
    mant = code & (levels - 1)
    scale = 2.0 ** (base.repeat(dim) - off)
    vals = (1.0 + mant / levels) * scale
    vals = np.where(sign == 1, -vals, vals)
    return vals.reshape(meta["shape"])


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    tok, model = Tokenizer(), GPT2()
    ids = tok.encode(ALICE)
    cap: list = []
    model.forward(ids, capture_kv=cap, want_attention=False)
    base = model.forward(ids)
    base_nll = nll(base, ids)
    base_top = np.argmax(base, -1)
    n_keys = sum(k.size for k, _ in cap)

    out: dict = {"evaluated_on": "ALICE", "tokens": len(ids), "keys": n_keys,
                 "baseline_perplexity": float(np.exp(base_nll)), "cases": {}}
    print(f"baseline ppl {np.exp(base_nll):.3f}", flush=True)

    for e_bits, m_bits in CASES:
        bufs, decoded = [], []
        for k, _ in cap:
            buf, meta = encode(k, e_bits, m_bits)
            bufs.append(buf)
            decoded.append(decode(buf, meta))
        disk = sum(len(b) for b in bufs)
        (RESULTS / f"micro_e{e_bits}_m{m_bits}.bin").write_bytes(b"".join(bufs))

        it = iter(decoded)

        def kv_store(k, v, L):
            return next(it), v

        logits = model.forward(ids, kv_store=kv_store)
        n = nll(logits, ids)
        total_bits = 1 + e_bits + m_bits + 8.0 / 64
        e = {"e_bits": e_bits, "m_bits": m_bits, "bits_per_element": total_bits,
             "bytes_per_element": total_bits / 8.0, "file_bytes": disk,
             "measured_bits_per_element": 8.0 * disk / n_keys,
             "perplexity": float(np.exp(n)), "perplexity_ratio": float(np.exp(n - base_nll)),
             "top1_agree": float(np.mean(np.argmax(logits, -1) == base_top))}
        out["cases"][f"micro e={e_bits} m={m_bits}"] = e
        print(f"  micro e={e_bits} m={m_bits}: {total_bits:.3f} bits "
              f"(measured {e['measured_bits_per_element']:.3f}), file {disk} B, "
              f"ppl {e['perplexity']:.3f} (x{e['perplexity_ratio']:.3f}), "
              f"top1 {e['top1_agree']:.4f}", flush=True)

    (RESULTS / "microfloat.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
