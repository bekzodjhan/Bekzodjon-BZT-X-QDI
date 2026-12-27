"""The relative store with the exponent on the bill.

`store_relative_signed(x, b)` rebuilds every element as `(2^b + idx) / 2^b * 2^e` and never
counts `e`. WP-24 priced the store as sign + mantissa + one shared scale; the exponent of each
element is treated as free. A fixed-width format cannot do that — a posit pays for its regime and
exponent inside the word, and the concatenated-codec literature pays a gamma code — so the
"4 bit" store is really sign + mantissa + exponent.

This module writes the store to bytes and reads it back, so the table can quote a file instead of
an assumption.

    per 64-element vector: 8-bit base exponent  +  3-bit exponent width E
    per element:           1 sign  +  E exponent offset  +  (b + 1) mantissa

`idx == 2^b` is the rounding endpoint; keeping it in the mantissa costs one bit per element and
makes the reconstruction bit-identical to `store_relative_signed`, which is what keeps the
perplexity columns comparable. The exponent offset is taken against the vector's own base
exponent, so it is never clipped: E is chosen per vector from the data.
"""
from __future__ import annotations

import numpy as np

BLOCK = 64


def _split(x: np.ndarray, block: int):
    rows = np.asarray(x, dtype=np.float64).reshape(-1, block)
    mag = np.abs(rows)
    amax = mag.max(axis=-1, keepdims=True)
    base = np.where(amax > 0, np.ceil(np.log2(np.where(amax > 0, amax, 1.0))), 0.0)
    with np.errstate(divide="ignore"):
        e = np.where(mag > 0, np.floor(np.log2(np.where(mag > 0, mag, 1.0))), base)
    off = np.clip(base - e, 0, None).astype(np.int64)
    return rows, mag, base, off


def encode(x: np.ndarray, b: int, block: int = BLOCK) -> tuple[bytes, dict]:
    """Pack to bytes. `b` is the number of mantissa levels bits (2^b divisions per octave)."""
    rows, mag, base, off = _split(x, block)
    e_bits = int(np.ceil(np.log2(max(1.0, float(off.max()) + 1.0))))
    scale = 2.0 ** (base - off)
    levels = 2 ** b
    idx = np.round((np.where(mag > 0, mag / scale, 1.0) - 1.0) * levels).astype(np.int64)
    assert idx.min() >= 0 and idx.max() <= levels, "relative store left its octave"
    sign = (rows < 0).astype(np.uint8)
    width = 1 + e_bits + (b + 1)
    packed = np.zeros((rows.size, width), dtype=np.uint8)
    packed[:, 0] = sign.ravel()
    for i in range(e_bits):                       # MSB first, so the file is not bit-reversed
        packed[:, 1 + i] = (off.ravel() >> (e_bits - 1 - i)) & 1
    for i in range(b + 1):
        packed[:, 1 + e_bits + i] = (idx.ravel() >> (b - i)) & 1
    zeros = np.flatnonzero(rows.ravel() == 0).astype(">u4")
    header = (base.astype(np.int64) + 128).clip(0, 255).astype(np.uint8).tobytes()
    header += bytes([e_bits]) * rows.shape[0]
    header += np.array([zeros.size], ">u4").tobytes() + zeros.tobytes()
    return header + np.packbits(packed, axis=None).tobytes(), {
        "e_bits": e_bits, "zeros": int(zeros.size)}


def decode(buf: bytes, shape, b: int, e_bits: int, block: int = BLOCK) -> np.ndarray:
    n = int(np.prod(shape))
    rows = n // block
    base = np.frombuffer(buf[:rows], dtype=np.uint8).astype(np.float64) - 128.0
    assert buf[rows:2 * rows] == bytes([e_bits]) * rows, "exponent width header mismatch"
    at = 2 * rows
    (n_zero,) = np.frombuffer(buf[at:at + 4], dtype=">u4")
    z_idx = np.frombuffer(buf[at + 4:at + 4 + 4 * n_zero], dtype=">u4")
    at += 4 + 4 * n_zero
    width = 1 + e_bits + (b + 1)
    bits = np.unpackbits(np.frombuffer(buf[at:], dtype=np.uint8))[:n * width]
    bits = bits.reshape(n, width).astype(np.int64)
    sign = bits[:, 0]
    off = np.zeros(n, dtype=np.int64)
    for i in range(e_bits):
        off = (off << 1) | bits[:, 1 + i]
    idx = np.zeros(n, dtype=np.int64)
    for i in range(b + 1):
        idx = (idx << 1) | bits[:, 1 + e_bits + i]
    base_row = np.repeat(base, block)
    mag = (1.0 + idx / 2.0 ** b) * 2.0 ** (base_row - off)
    out = np.where(sign == 1, -mag, mag)
    out[z_idx] = 0.0
    return out.reshape(shape)
