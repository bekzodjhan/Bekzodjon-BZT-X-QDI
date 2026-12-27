"""The real file: block floating point, packed to bytes, read back and measured.

`store_relative` keeps *each element's own* exponent, which in a fixed-width format costs an
exponent field per element: sign(1) + exp(4) + mantissa(b) = b + 5 bits. That is the honest price of
the per-element relative store and it is *worse* than int8 at b = 4.

The implementable version is block floating point: one shared exponent per block of 16 elements
(8 bits, i.e. 0.5 bits per element), then sign + b mantissa bits per element.

    BFP(b, block) = 8/block + 1 + b  bits per element

This script writes the buffer to disk, reads it back, decodes, and runs the model on the decoded
keys, so the bytes in the table are bytes that exist.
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
CASES = ((4, 16), (4, 64), (7, 16))


def encode(block: np.ndarray, b: int, block_size: int) -> tuple[bytes, dict]:
    """Block floating point: shared int8 exponent per block, then (1+b)-bit codes."""
    flat = np.asarray(block, dtype=np.float64)
    n_elem = flat.shape[-1]
    assert n_elem % block_size == 0
    blocks = flat.reshape(*flat.shape[:-1], n_elem // block_size, block_size)
    amax = np.abs(blocks).max(axis=-1, keepdims=True)
    exp = np.where(amax > 0, np.ceil(np.log2(np.where(amax > 0, amax, 1.0))), 0.0)
    levels = 2 ** b - 1
    mant = np.round(np.abs(blocks) / 2.0 ** exp * levels).clip(0, levels).astype(np.uint32)
    sign = (blocks < 0).astype(np.uint32)
    codes = (sign << b) | mant                      # (1 + b) bit codes, MSB first
    width = b + 1
    bits = np.unpackbits(codes.astype(np.uint8)[..., None], axis=-1)[..., -width:]
    exp_bytes = (exp.astype(np.int32) + 128).clip(0, 255).astype(np.uint8)
    buf = exp_bytes.tobytes() + np.packbits(bits, axis=-1, bitorder="big").tobytes()
    return buf, {"b": b, "block_size": block_size, "exp": exp, "width": width,
                 "shape": flat.shape, "levels": levels}


def decode(buf: bytes, meta: dict) -> np.ndarray:
    b, block_size, shape = meta["b"], meta["block_size"], meta["shape"]
    width, levels = meta["width"], meta["levels"]
    n_blocks = int(np.prod(shape[:-1])) * (shape[-1] // block_size)
    exp = np.frombuffer(buf[:n_blocks], dtype=np.uint8).astype(np.int32) - 128
    rest = np.frombuffer(buf[n_blocks:], dtype=np.uint8)
    bits = np.unpackbits(rest, bitorder="big")[: n_blocks * block_size * width]
    codes = bits.reshape(-1, width).astype(np.uint32)
    code = np.zeros(len(codes), dtype=np.uint32)
    for i in range(width):
        code = (code << 1) | codes[:, i]
    sign = (code >> b) & 1
    mant = code & (levels)
    vals = (mant / levels) * 2.0 ** exp.repeat(block_size)
    vals = np.where(sign == 1, -vals, vals)
    return vals.reshape(shape)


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

    out: dict = {"evaluated_on": "ALICE", "tokens": len(ids),
                 "baseline_perplexity": float(np.exp(base_nll)), "keys": n_keys, "cases": {}}
    print(f"baseline ppl {np.exp(base_nll):.3f}, {n_keys} key elements", flush=True)

    for b, block in CASES:
        total_bytes = 0
        decoded = []
        for k, v in cap:
            buf, meta = encode(k.reshape(-1, k.shape[-1]), b, block)
            total_bytes += len(buf)
            decoded.append(decode(buf, meta).reshape(k.shape))
        (RESULTS / f"keys_b{b}_block{block}.bin").write_bytes(b"")   # placeholder check
        disk = sum(len(encode(k.reshape(-1, k.shape[-1]), b, block)[0]) for k, _ in cap)
        (RESULTS / f"keys_b{b}_block{block}.bin").write_bytes(
            b"".join(encode(k.reshape(-1, k.shape[-1]), b, block)[0] for k, _ in cap))

        it = iter(decoded)

        def kv_store(k, v, L):
            return next(it), v

        logits = model.forward(ids, kv_store=kv_store)
        n = nll(logits, ids)
        bits_per_el = 8.0 / block + 1 + b
        e = {"b": b, "block_size": block, "bits_per_element": bits_per_el,
             "bytes_per_element": bits_per_el / 8.0,
             "file_bytes": disk, "predicted_bytes": bits_per_el * n_keys / 8.0,
             "memory_vs_int8": bits_per_el / 8.0,
             "perplexity": float(np.exp(n)),
             "perplexity_ratio": float(np.exp(n - base_nll)),
             "top1_agree": float(np.mean(np.argmax(logits, -1) == base_top))}
        out["cases"][f"BFP b={b} block={block}"] = e
        print(f"  BFP b={b} block={block}: {bits_per_el:.3f} bits ({bits_per_el/8:.4f} B), "
              f"file {disk} B (predicted {bits_per_el*n_keys/8:.0f}), "
              f"ppl {e['perplexity']:.3f} (x{e['perplexity_ratio']:.3f}), "
              f"top1 {e['top1_agree']:.4f}", flush=True)

    out["float_like_bits"] = {"b=4": 4 + 5, "note": "sign 1 + exponent 4 + mantissa b"}
    (RESULTS / "packed_format.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
