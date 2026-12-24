"""A vectorised BZT-2L path: same bytes, no Python loop over values.

The reference encoder (`bztqdi.twolayer`) is written for clarity: every candidate
configuration is packed, checksummed and then decoded again to verify itself, and the
residual index list is written one varint per Python iteration. That is why the ledger
measured 0.23 MB/s while its own break-even is 0.257 MB/s.

This module keeps the *decisions* of `twolayer.encode_best` identical and removes the
work that does not change them:

    * candidate scoring computes the exact stream size and the exact worst-case error
      analytically (no bit packing, no CRC, no bytes built),
    * a candidate whose base layer alone is already larger than the best stream found so
      far is skipped, because the residual layer can only add bytes -- a sound prune,
      not a heuristic,
    * residual varints are written and read with numpy (`np.add.reduceat`), not a loop,
    * only the winning configuration is packed, exactly as the reference packs it.

`encode_best` here returns byte-identical streams to `twolayer.encode_best`; a test and a
CI step enforce that on all six objects at three tolerances.
"""
from __future__ import annotations

import struct
import zlib

import numpy as np

from bztqdi import twolayer as ref
from bztqdi.formats import bzt32_decode, bzt32_encode
from bztqdi.twolayer import EBITS, MAGIC, VERSION, dec_d, enc_d

MAX_K = ref.MAX_K
VARINT_LIMITS = np.array([1 << (7 * i) for i in range(1, 9)], dtype=np.uint64)


# ------------------------------------------------------------------ varints

def varint_lengths(idx: np.ndarray) -> np.ndarray:
    """Bytes each non-negative int64 index needs as an unsigned LEB128 varint."""
    a = np.asarray(idx, dtype=np.uint64)
    return 1 + (a >= VARINT_LIMITS[0]).astype(np.int64) + (a >= VARINT_LIMITS[1]) \
        + (a >= VARINT_LIMITS[2]) + (a >= VARINT_LIMITS[3])


def pack_varints(idx: np.ndarray) -> bytes:
    a = np.asarray(idx, dtype=np.uint64)
    if a.size == 0:
        return b""
    lens = varint_lengths(a)
    out = np.empty(int(lens.sum()), dtype=np.uint8)
    offsets = np.concatenate([[0], np.cumsum(lens)[:-1]])
    remaining = a.copy()
    for shift in range(0, 28, 7):
        active = lens > shift // 7
        if not active.any():
            break
        byte = (remaining[active] & np.uint64(0x7F)).astype(np.uint8)
        more = lens[active] > shift // 7 + 1
        byte = byte | np.where(more, np.uint8(0x80), np.uint8(0))
        out[offsets[active] + shift // 7] = byte
        remaining[active] >>= np.uint64(7)
    return out.tobytes()


def unpack_varints(region: bytes, count: int) -> np.ndarray:
    """Parse exactly `count` unsigned LEB128 varints from `region` (their exact bytes)."""
    if count == 0:
        return np.zeros(0, dtype=np.int64)
    b = np.frombuffer(region, dtype=np.uint8)
    cont = (b & 0x80) != 0
    starts = np.flatnonzero(np.concatenate(([True], ~cont[:-1])))
    pos = np.arange(b.size) - np.repeat(starts, np.diff(np.append(starts, b.size)))
    vals = (b & 0x7F).astype(np.uint64) << (7 * pos).astype(np.uint64)
    out = np.add.reduceat(vals, starts)
    if out.size != count:
        raise ValueError(f"expected {count} varints, found {out.size}")
    return out.astype(np.int64)


# ------------------------------------------------------------------ scoring

def _block_state(x: np.ndarray, block: int) -> dict:
    n = x.size
    pad = (-n) % block
    xx = np.concatenate([x, np.repeat(x[-1:], pad)]) if pad else x
    b = xx.reshape(-1, block)
    lo = b.min(axis=1)
    hi = b.max(axis=1)
    rng = np.where(hi > lo, hi - lo, 1.0)
    u = ((b - lo[:, None]) / rng[:, None]).ravel()[:n]
    idx_blk = np.minimum(np.arange(n) // block, lo.size - 1)
    side = u > 0.5
    d = np.where(side, 1.0 - u, u)
    return {"lo": lo, "hi": hi, "rng": rng, "u": u, "idx_blk": idx_blk,
            "side": side, "d": d, "nblocks": lo.size}


def _score(state: dict, bits: int, rel_tol: float, residual: bool) -> tuple[int, float]:
    """Exact stream size (bytes) and exact worst-case error (in x units)."""
    mbits = bits - 1 - EBITS
    width = 1 + EBITS + mbits
    n = state["u"].size
    code = (enc_d(state["d"], mbits).astype(np.int64) << np.int64(1)) | state["side"].astype(np.int64)
    rec = dec_d(code >> 1, mbits)
    u_hat = np.where(state["side"], 1.0 - rec, rec)
    rng_blk = state["rng"][state["idx_blk"]]
    err = np.abs(u_hat - state["u"])
    nbase = (n * width + 7) // 8
    size = 42 + 16 * state["nblocks"] + 4 + nbase
    if residual:
        idx = np.flatnonzero(err * rng_blk > rel_tol * rng_blk)
        if idx.size:
            size += 4 + int(varint_lengths(idx).sum()) + 4 * idx.size
            # residualised values are replaced by a bzt32 code of u, so their final error
            # is the format's own: the reference verifies after decoding, not before
            u_res = bzt32_decode(bzt32_encode(np.clip(state["u"][idx], 0.0, 1.0)))
            err = err.copy()
            err[idx] = np.abs(u_res - state["u"][idx])
    worst = float(np.max(err * rng_blk))
    return size, worst


def encode_best(x, rel_tol, blocks=(512, 1024, 2048, 4096, 8192, 16384),
                bits_range=range(8, 38), wrap=None):
    """Byte-identical to `twolayer.encode_best`, without building the losing candidates."""
    x = np.ascontiguousarray(np.asarray(x, dtype=np.float64).ravel())
    n = x.size
    scale = float(np.ptp(x)) or 1.0
    top = bits_range[-1]
    limit = rel_tol * 1.0000001
    measure = (lambda blob: len(wrap(blob))) if wrap else len

    best = None                                    # (size, block, bits, residual)
    for block in blocks:
        if block > n:
            continue
        st = _block_state(x, block)
        header = 42 + 16 * st["nblocks"] + 4
        min_width_bytes = lambda bits: header + (n * (1 + EBITS + bits - 1 - EBITS) + 7) // 8

        def ok(bits: int) -> bool:
            return _score(st, bits, rel_tol, False)[1] / scale <= limit

        free = None
        if ok(top):
            lo_b, hi_b = 8, top
            while lo_b < hi_b:
                mid = (lo_b + hi_b) // 2
                if ok(mid):
                    hi_b = mid
                else:
                    lo_b = mid + 1
            free = lo_b
        if free is not None:
            for bits in (max(8, free - 1), free, min(top, free + 1)):
                size, worst = _score(st, bits, rel_tol, False)
                if worst / scale <= limit and (best is None or size < best[0]):
                    best = (size, block, bits, False)
        floor = 8 if free is None else max(8, free - 8)
        ceiling = free if free is not None else top
        for bits in range(floor, ceiling + 1):
            if best is not None and min_width_bytes(bits) >= best[0]:
                break                              # residual can only add bytes
            size, worst = _score(st, bits, rel_tol, True)
            if worst / scale <= limit and (best is None or size < best[0]):
                best = (size, block, bits, True)
    if best is None:
        raise ValueError("no configuration meets the tolerance")
    _, block, bits, residual = best
    blob = ref.encode(x, bits=bits, block=block, residual=residual,
                      rel_tol=rel_tol if residual else 0.0)
    return blob, {"block": block, "bits": bits, "residual": residual}


# ------------------------------------------------------------------ decode

def decode(blob: bytes):
    """Same stream format as `twolayer.decode`, with a vectorised residual reader."""
    blob = bytes(blob)
    if len(blob) < 42 or blob[:4] != MAGIC:
        raise ValueError("not a BZT-2L stream")
    version, n, block, nblocks, bits, nres, planes, flags = struct.unpack_from("!BQQQiIIB", blob, 4)
    if version != VERSION:
        raise ValueError("unsupported version")
    if block == 0 or nblocks != (n + block - 1) // block or n > (1 << 28):
        raise ValueError("invalid metadata")
    mbits = bits - 1 - EBITS
    width = 1 + EBITS + mbits
    nbase = (n * width + 7) // 8
    head_len = 42 + 16 * nblocks
    if len(blob) < head_len + 4 + nbase:
        raise ValueError("truncated stream")
    lo = np.frombuffer(blob[42:42 + 8 * nblocks], dtype="<f8").astype(np.float64)
    hi = np.frombuffer(blob[42 + 8 * nblocks:42 + 16 * nblocks], dtype="<f8").astype(np.float64)
    pos = head_len
    (crc,) = struct.unpack_from("!I", blob, pos)
    pos += 4
    base = blob[pos:pos + nbase]
    pos += nbase
    res_blob = blob[pos:]
    if zlib.crc32(base + res_blob) & 0xFFFFFFFF != crc:
        raise ValueError("checksum mismatch")

    bits_arr = np.unpackbits(np.frombuffer(base, dtype=np.uint8), count=n * width, bitorder="big")
    bits_arr = bits_arr.reshape((width, n))
    code = np.zeros(n, dtype=np.int64)
    for i in range(width):
        code |= bits_arr[i].astype(np.int64) << np.int64(i)
    side = (code & 1).astype(bool)
    rec = dec_d(code >> 1, mbits)
    u = np.where(side, 1.0 - rec, rec)
    idx_blk = np.minimum(np.arange(n) // block, nblocks - 1)
    rng = np.where(hi > lo, hi - lo, 1.0)
    out = u * rng[idx_blk] + lo[idx_blk]

    if nres:
        if len(res_blob) < 4:
            raise ValueError("truncated residual header")
        (count,) = struct.unpack_from("!I", res_blob, 0)
        if count != nres:
            raise ValueError("residual count mismatch")
        body = res_blob[4:]
        if len(body) < 4 * count:
            raise ValueError("residual length mismatch")
        idxs = unpack_varints(body[:len(body) - 4 * count], count)
        rc = np.frombuffer(body[len(body) - 4 * count:], dtype="<u4").astype(np.uint32)
        u_res = bzt32_decode(rc)
        if idxs.size and (idxs.max() >= n or np.any(idxs < 0)):
            raise ValueError("residual index out of range")
        out[idxs] = u_res * rng[idx_blk[idxs]] + lo[idx_blk[idxs]]
    per_block = float(np.max(rng)) * 2.0 ** -(mbits + 1)
    return out, {"analytic_bound": per_block, "residual_count": int(nres),
                 "bits": bits, "planes": bool(planes)}
