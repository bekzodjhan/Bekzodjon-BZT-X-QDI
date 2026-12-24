"""Flat mode: block-wise uniform coding with a chosen absolute bound and a real bitstream.

`bztqdi.twolayer` (the hull code) is built to keep the *residual the quantity*: one side bit,
five exponent bits, and at least three mantissa bits per value. That structure has a floor of
about nine bits per value however coarse the tolerance becomes, which makes it the wrong tool
for a KV cache, where the question is "how few bits can carry this".

This module is the complementary configuration, and nothing more: a channel is cut into blocks
of `BLOCK` values, each block stores its own min and max and quantises uniformly between them
at `bits = ceil(log2(span / tolerance))`, packed into a byte stream. The bound is per block and
therefore per value: |x - x_hat| <= tolerance wherever the block is not constant.

    blob = encode_channel(x, 1e-2)      # bytes
    x_hat = decode_channel(blob)        # float64

Cost: 10 header bytes per block plus `bits` per value.

The bound is `tol * span + header_slack(lo, hi)`, not `tol * span`. The header stores `lo` and
`hi` as float32, so a block with a large offset and a small span (Voyager-1 telemetry at 1e-4,
say) cannot honour `tol * span` at any bit width: the float32 spacing at `lo` is already wider
than the budget. `stated_bound()` returns the number that actually holds; `bound_reachable()`
answers whether the requested tolerance is achievable for a block. Z3 checks the real-arithmetic
half in `proofs/round_bound.py`; the float32 term is the standard relative bound, hand-analysed
in `docs/FORMAL_BOUND.md`.
"""
from __future__ import annotations

import struct
import zlib

import numpy as np

BLOCK = 64
MAX_BITS = 16
HEADER = np.dtype([("lo", "<f4"), ("hi", "<f4"), ("bits", "u1"), ("count", "u1")])


def header_slack(lo: float, hi: float) -> float:
    """Worst error the float32 header itself injects into the decoded block."""
    return max(abs(float(np.float32(lo)) - lo), abs(float(np.float32(hi)) - hi))


def stated_bound(lo: float, hi: float, tol: float) -> float:
    """The bound a stream can actually promise for a block: half a step plus the header term."""
    span = float(hi) - float(lo)
    if span <= 0:
        return header_slack(lo, hi)
    bits = int(min(MAX_BITS, max(1, np.ceil(np.log2(span / tol)))))
    return 0.5 * span / (2 ** bits - 1) + header_slack(lo, hi)


def bound_reachable(lo: float, hi: float, tol: float) -> bool:
    """True when the float32 header still leaves room for the requested tolerance."""
    span = float(hi) - float(lo)
    return span <= 0 or 2.0 * header_slack(lo, hi) <= tol * span


def _bit_matrix(codes: np.ndarray, bits: int) -> np.ndarray:
    shifts = np.arange(bits - 1, -1, -1, dtype=np.uint32)
    return ((codes[:, None] >> shifts) & np.uint32(1)).astype(np.uint8)


def _seal(blob: bytes) -> bytes:
    return blob + struct.pack("<I", zlib.crc32(blob) & 0xFFFFFFFF)


def _unseal(blob: bytes) -> bytes:
    if len(blob) < 4:
        raise ValueError("flat stream is too short to carry a checksum")
    body, (crc,) = blob[:-4], struct.unpack("<I", blob[-4:])
    if zlib.crc32(body) & 0xFFFFFFFF != crc:
        raise ValueError("flat stream failed its checksum")
    return body


def encode_channel(x, tol: float, block: int = BLOCK, clip: float = 1.0,
                   checksum: bool = False) -> bytes:
    """One channel (any 1-D array) -> bytes. Error bound: `tol`, absolute, per block span.

    `clip < 1` replaces the block's min/max with that central quantile range, so a handful of
    outliers no longer widen every other value's quantiser. The bound then holds for the
    `clip` fraction of values that fall inside the range; the rest are clamped, and the caller
    is expected to report how many (see `outlier_fraction`).

    `checksum=True` appends a CRC32, which costs 4 bytes per channel (0.06 bit/value at 512
    values). Without it a corrupted stream decodes silently — that is what the fuzz run found,
    so it is opt-in rather than forced: the measurements in `docs/` were taken without it.
    """
    a = np.ascontiguousarray(np.asarray(x, dtype=np.float64))
    if a.ndim != 1:
        raise ValueError("one channel at a time")
    if not 1 <= block <= 255:
        raise ValueError("block must fit the uint8 block count (1..255)")
    if not np.all(np.isfinite(a)):
        raise ValueError("flat needs finite values: NaN or inf would encode as garbage")
    parts = []
    for start in range(0, a.size, block):
        blk = a[start:start + block]
        if clip < 1.0:
            lo_q, hi_q = np.quantile(blk, [(1.0 - clip) / 2.0, 1.0 - (1.0 - clip) / 2.0])
            lo = float(lo_q)
            span = float(hi_q) - lo
        else:
            lo = float(blk.min())
            span = float(blk.max()) - lo
        bits = 0 if span <= 0.0 else int(min(MAX_BITS, max(1, np.ceil(np.log2(span / tol)))))
        parts.append(np.array([(lo, lo + span, bits, blk.size)], dtype=HEADER).tobytes())
        if bits:
            levels = float(2 ** bits - 1)
            codes = np.rint((blk - lo) / span * levels).astype(np.int64).clip(0, int(levels))
            parts.append(np.packbits(_bit_matrix(codes.astype(np.uint32), bits)).tobytes())
    blob = b"".join(parts)
    return _seal(blob) if checksum else blob


def decode_channel(blob: bytes, checksum: bool = False) -> np.ndarray:
    if checksum:
        blob = _unseal(blob)
    out, off = [], 0
    while off < len(blob):
        lo, hi, bits, count = np.frombuffer(blob[off:off + HEADER.itemsize], dtype=HEADER)[0]
        off += HEADER.itemsize
        count = int(count)
        if bits == 0:
            out.append(np.full(count, lo, dtype=np.float64))
            continue
        nbytes = (count * int(bits) + 7) // 8
        flat_bits = np.unpackbits(np.frombuffer(blob[off:off + nbytes], dtype=np.uint8))
        off += nbytes
        matrix = flat_bits[:count * int(bits)].reshape(count, int(bits)).astype(np.int64)
        weights = 1 << np.arange(int(bits) - 1, -1, -1, dtype=np.int64)
        codes = matrix @ weights
        span = float(hi) - float(lo)
        levels = float(2 ** int(bits) - 1)
        out.append(lo + codes / levels * span)
    return np.concatenate(out) if out else np.zeros(0)


def outlier_fraction(x, decoded, tol: float, block: int = BLOCK, clip: float = 1.0) -> float:
    """Fraction of values whose error exceeds `tol * block_span` — zero when clip == 1."""
    out = 0
    total = 0
    for start in range(0, x.size, block):
        blk, rec = x[start:start + block], decoded[start:start + block]
        span = float(np.ptp(blk)) or 1.0
        out += int(np.sum(np.abs(rec - blk) > tol * span))
        total += blk.size
    return out / total if total else 0.0


def encode_matrix(x: np.ndarray, tol: float, block: int = BLOCK, clip: float = 1.0,
                  checksum: bool = False) -> bytes:
    """x: (T, C) -> one blob: block count, channel count, then each channel's bytes."""
    a = np.asarray(x, dtype=np.float64)
    parts = [np.array([a.shape[0], a.shape[1]], dtype="<u4").tobytes()]
    payloads = [encode_channel(np.ascontiguousarray(a[:, i]), tol, block, clip)
                for i in range(a.shape[1])]
    sizes = np.array([len(p) for p in payloads], dtype="<u4").tobytes()
    blob = b"".join(parts) + sizes + b"".join(payloads)
    return _seal(blob) if checksum else blob


def decode_matrix(blob: bytes, checksum: bool = False) -> np.ndarray:
    if checksum:
        blob = _unseal(blob)
    rows, cols = np.frombuffer(blob[:8], dtype="<u4")
    sizes = np.frombuffer(blob[8:8 + 4 * int(cols)], dtype="<u4")
    off = 8 + 4 * int(cols)
    cols_out = []
    for size in sizes:
        cols_out.append(decode_channel(blob[off:off + int(size)])[:int(rows)])
        off += int(size)
    return np.stack(cols_out, axis=1)
