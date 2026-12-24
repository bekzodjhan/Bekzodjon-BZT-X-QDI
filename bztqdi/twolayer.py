"""BZT-2L: a two-layer codec with a tapered hull base layer.

Layer 1 — per block, `lo`/`hi` as binary64, then one tapered hull code per value:
    1 side bit + 5 exponent bits (k-1, d ~ 2^-k) + m mantissa bits of d.
    Because the exponent is stored explicitly, the relative error of the *residual*
    stays 2^-(m+1) however small d gets. A plain b-bit uniform quantiser cannot do
    that: its error is fixed relative to the block range.
Layer 2 — optional sparse correction: values whose absolute error exceeds the
    target are re-stored as a full 32-bit hull code (index varint + code).

The container is bit-packed and bit-plane shuffled, and can be handed to any
general-purpose entropy coder. Prior art: EBCC v0.2 (arXiv:2510.22265) uses the
same two-layer idea with JPEG2000; the tapered layer is posit/takum-style.

    python3 -m bztx.twolayer        # -> bztx/results/twolayer.json
"""
from __future__ import annotations

import json
import os
import pathlib
import struct
import zlib

import numpy as np

from bztqdi.formats import bzt32_decode, bzt32_encode

MAGIC = b"BZ2L"
VERSION = 1
EBITS = 5
MAX_K = (1 << EBITS) - 1          # k-1 stored, so k in 1..31
OUT = pathlib.Path(__file__).resolve().parent / "results"


# ---------------------------------------------------------------- tapered hull

def enc_d(d: np.ndarray, mbits: int) -> np.ndarray:
    """d in (0, 0.5] -> integer code (EBITS + mbits bits)."""
    d = np.asarray(d, dtype=np.float64)
    pos = d > 0
    safe = np.where(pos, d, 1.0)
    # k = ceil(-log2(d)) is exactly 1 - E for d = f * 2^E with f in [0.5, 1).
    # Deriving it from the exponent instead of log2 keeps the stream identical
    # across libm implementations (glibc log2 and NumPy log2 differ by an ulp).
    _, expo = np.frexp(safe)
    # frexp(0) is (0.0, 0), which used to give k=1 and decode to 0.5 - i.e. every
    # block extreme was wrong by half the block range unless a residual patched it.
    # d == 0 is representable at the top of the taper (k = MAX_K + 1 -> 2^-(MAX_K+1)).
    k = np.where(pos, 1 - expo.astype(np.int64), MAX_K + 1)
    k = np.clip(k, 1, MAX_K + 1)
    f = np.ldexp(d, k.astype(np.int32)) - 1.0   # in [0,1)
    f = np.clip(f, 0.0, np.nextafter(1.0, 0.0))
    q = f * (1 << mbits)
    qi = np.floor(q + 0.5).astype(np.int64)
    # Rounding f up to 1.0 means the next representable value is q = 0 at k - 1
    # (a *larger* d), not k + 1: going the other way turned d = 0.4995 into 0.125.
    carry = qi >= (1 << mbits)
    if np.any(carry):
        k = np.where(carry, np.maximum(k - 1, 1), k)
        qi = np.where(carry, 0, qi)
    qi = np.where(d > 0, qi, 0)
    return ((k - 1) << mbits) | qi


def dec_d(code: np.ndarray, mbits: int) -> np.ndarray:
    k = ((code >> mbits) & MAX_K).astype(np.float64) + 1.0
    q = (code & ((1 << mbits) - 1)).astype(np.float64)
    return np.ldexp(1.0, (-k).astype(np.int32)) * (1.0 + q / (1 << mbits))


def _pack_bits(vals: np.ndarray, width: int, planes: bool) -> bytes:
    """Pack fixed-width codes; `planes=True` writes bit-plane order (shuffle)."""
    n = len(vals)
    bits = np.empty((width, n), dtype=np.uint8)
    for i in range(width):
        bits[i] = (vals >> np.int64(i)) & 1
    flat = bits.reshape(-1) if planes else bits.T.reshape(-1)
    return np.packbits(flat, bitorder="big").tobytes()


def _unpack_bits(buf: bytes, n: int, width: int, planes: bool) -> np.ndarray:
    bits = np.unpackbits(np.frombuffer(buf, dtype=np.uint8), count=n * width, bitorder="big")
    bits = bits.reshape((width, n)) if planes else bits.reshape((n, width)).T
    out = np.zeros(n, dtype=np.int64)
    for i in range(width):
        out |= bits[i].astype(np.int64) << np.int64(i)
    return out


# ---------------------------------------------------------------- container

def encode(x, bits: int = 14, block: int = 1024, *, planes: bool = True,
           residual: bool = True, rel_tol: float = 1e-4) -> bytes:
    """`bits` = total per-value width including the side bit (>= 8)."""
    return _encode_ex(x, bits, block, planes=planes, residual=residual, rel_tol=rel_tol)[0]


def _encode_ex(x, bits: int = 14, block: int = 1024, *, planes: bool = True,
               residual: bool = True, rel_tol: float = 1e-4) -> tuple[bytes, float]:
    """As `encode`, plus the worst error a decoder will see, in u-space.

    The search prunes on this number instead of decoding every candidate; `encode_best` still
    decodes the stream it ships, so the guarantee is checked, not assumed.
    """
    x = np.asarray(x, dtype=np.float64).ravel()
    if not np.all(np.isfinite(x)):
        raise ValueError("BZT-2L needs finite values")
    if bits < 8 or bits > 40:
        raise ValueError("bits must be in [8,40]")
    if block < 1:
        raise ValueError("block must be positive")
    n = x.size
    pad = (-n) % block
    xx = np.concatenate([x, np.repeat(x[-1:], pad)]) if pad else x
    b = xx.reshape(-1, block)
    lo = b.min(axis=1)
    hi = b.max(axis=1)
    rng = np.where(hi > lo, hi - lo, 1.0)
    u = ((b - lo[:, None]) / rng[:, None]).ravel()[:n]
    side = u > 0.5
    d = np.where(side, 1.0 - u, u)
    mbits = bits - 1 - EBITS
    code = enc_d(d, mbits).astype(np.int64) << np.int64(1)
    code |= side.astype(np.int64)
    width = 1 + EBITS + mbits

    base = _pack_bits(code, width, planes)

    # layer 2: sparse corrections
    rec = dec_d((code >> 1).astype(np.int64), mbits)
    u_hat = np.where(side, 1.0 - rec, rec)
    err = np.abs(u_hat - u) * rng[np.minimum(np.arange(n) // block, len(lo) - 1)]
    idx = np.flatnonzero(err > rel_tol * rng[np.minimum(np.arange(n) // block, len(lo) - 1)])
    res_blob = b""
    nres = 0
    worst = float(err.max()) if err.size else 0.0
    if residual and idx.size:
        nres = int(idx.size)
        res_codes = bzt32_encode(np.clip(u[idx], 0.0, 1.0))
        # what a decoder will see at those positions, so the search never needs a full decode
        fixed = np.abs(bzt32_decode(res_codes) - u[idx]) * rng[np.minimum(idx // block, len(lo) - 1)]
        rest = np.delete(err, idx)
        worst = max(float(fixed.max()) if fixed.size else 0.0,
                    float(rest.max()) if rest.size else 0.0)
        payload = bytearray(_put_varints(idx))
        payload += res_codes.astype("<u4").tobytes()
        res_blob = b"".join([struct.pack("!I", idx.size), bytes(payload)])

    head = bytearray(MAGIC)
    head += struct.pack("!BQQQiIIB", VERSION, n, block, len(lo), bits, nres, planes, 1)
    head += lo.astype("<f8").tobytes()
    head += hi.astype("<f8").tobytes()
    head += struct.pack("!I", zlib.crc32(base + res_blob) & 0xFFFFFFFF)
    return bytes(head) + base + res_blob, worst


def _base_u_bound(bits):
    """Worst-case base error in u-space (u is normalised to the block range).

    rel_tol in encode() is also u-space, so the two compare directly. Mixing in an
    absolute block range here is what made the first version of the block search
    return a 42 % error: it compared metres with metres-per-metre.
    """
    mbits = bits - 1 - EBITS
    return 2.0 ** -(mbits + 1)


def encode_best(x, rel_tol, blocks=(512, 1024, 2048, 4096, 8192, 16384),
                bits_range=range(8, 38), wrap=None):
    """Search block size, bits and residual use; return the smallest stream that meets rel_tol.

    Three things are searched, in order of measured impact: the block (§6.9), the base
    width, and whether to spend a residual layer at all.

    The base width is found by bisection on the residual-free error, which is monotone
    in `bits` up to 37: the taper's exponent field is EBITS = 5 bits, so a value at the
    hull is pinned at 2^-32 of the range and wider mantissas buy nothing beyond that.
    The bisection therefore stops at 37 (mbits = 31); `encode` still accepts up to 40 for
    callers who want the raw format, but the search will not waste bytes there. Widening
    the exponent field is a format change with its own tests, not a knob.

    The old search stopped at 18 bits and the format at 25, so it could never reach the
    point where a wide base beats residuals; at 27 bits the ISS downrange channel meets
    1e-7 at 3.16x against ZFP's 2.60x.

    Residual candidates are tried in a short window just below the residual-free
    threshold, where the optimum sits when corrections are still cheap. Every candidate
    is decoded and checked, because the analytic bound is worst-case only.
    """
    x = np.ascontiguousarray(np.asarray(x, dtype=np.float64).ravel())
    n = x.size
    scale = float(np.ptp(x)) or 1.0
    measure = (lambda b: len(wrap(b))) if wrap else len
    top = bits_range[-1]

    def attempt(block, bits, residual):
        key = (block, bits, residual)
        if key in tried:
            return tried[key]
        blob = encode(x, bits=bits, block=block, residual=residual,
                      rel_tol=rel_tol if residual else 0.0)
        rec, _ = decode(blob)
        got = None
        if float(np.max(np.abs(rec - x))) / scale <= rel_tol * 1.0000001:
            got = (measure(blob), blob)
        tried[key] = got
        return got

    best = None
    tried: dict[tuple[int, int, bool], tuple[int, bytes] | None] = {}
    hint = None                                      # previous block's width: bisect around it
    candidates = tuple(b for b in blocks if b <= n)
    if not candidates:
        # A channel shorter than every candidate block: one block of its own length. `encode`
        # pads a short tail, but a block wider than the channel pads the *whole* channel and
        # costs header bytes for nothing; before this, such a channel had no candidate at all
        # and encode_best raised "no configuration meets the tolerance" at every tolerance.
        candidates = (n,)
    for block in candidates:
        free = None                                  # smallest residual-free width that fits
        if attempt(block, top, False) is not None:
            if hint is not None and 8 <= hint <= top and attempt(block, hint, False) is not None:
                lo, hi = 8, hint
            elif hint is not None and 8 <= hint < top:
                lo, hi = hint + 1, top
            else:
                lo, hi = 8, top
            while lo < hi:
                mid = (lo + hi) // 2
                if attempt(block, mid, False) is not None:
                    hi = mid
                else:
                    lo = mid + 1
            free = lo
            hint = free
        if free is not None:
            for bits in (max(8, free - 1), free, min(top, free + 1)):
                got = attempt(block, bits, False)
                if got and (best is None or got[0] < best[0]):
                    best = (got[0], got[1], block, bits, False)
        floor = 8 if free is None else max(8, free - 8)
        # a residual layer at or above `free` can only be larger than the base stream that
        # already fits, so those widths cannot win and are not worth an encode+decode
        ceiling = top if free is None else free - 1
        for bits in range(floor, ceiling + 1):
            got = attempt(block, bits, True)
            if got and (best is None or got[0] < best[0]):
                best = (got[0], got[1], block, bits, True)
    if best is None:
        raise ValueError("no configuration meets the tolerance")
    _, blob, block, bits, residual = best
    return blob, {"block": block, "bits": bits, "residual": residual}


def _put_varint(out: bytearray, n: int):
    while True:
        b = n & 0x7F
        n >>= 7
        out.append(b | (0x80 if n else 0))
        if not n:
            return


def _put_varints(values: np.ndarray) -> bytes:
    """LEB128 for a whole index array, byte-identical to calling _put_varint in a loop.

    The residual index list is the hot path of the encoder (one Python call per value, twice
    per search candidate). Widths are 1..5 bytes, so the four byte lanes are written with
    numpy scatter instead.
    """
    v = np.asarray(values, dtype=np.uint64)
    if v.size == 0:
        return b""
    widths = np.ones(v.size, dtype=np.int64)
    for shift in (7, 14, 21, 28):
        widths += (v >> np.uint64(shift)) > 0
    total = int(widths.sum())
    starts = np.cumsum(widths) - widths
    out = np.zeros(total, dtype=np.uint8)
    for k in range(5):
        lane = widths > k
        if not lane.any():
            break
        byte = ((v[lane] >> np.uint64(7 * k)) & np.uint64(0x7F)).astype(np.uint8)
        byte |= np.where(widths[lane] > k + 1, 0x80, 0x00).astype(np.uint8)
        out[starts[lane] + k] = byte
    return out.tobytes()


def _get_varints(buf: bytes, pos: int, count: int) -> tuple[np.ndarray, int]:
    """Vectorised LEB128 reader for `count` ascending indices; same bytes, same errors."""
    if count == 0:
        return np.zeros(0, dtype=np.int64), pos
    tail = np.frombuffer(buf, dtype=np.uint8, offset=pos)
    cont = (tail & 0x80) != 0
    ends = np.flatnonzero(~cont)
    if ends.size < count:
        raise ValueError("truncated varint")
    stops = ends[:count]
    starts = np.concatenate([[0], stops[:-1] + 1])
    lens = stops - starts + 1
    if int(lens.max()) > 10:
        raise ValueError("varint too long")
    values = np.zeros(count, dtype=np.int64)
    for k in range(int(lens.max())):
        lane = lens > k
        values[lane] |= (tail[starts[lane] + k].astype(np.int64) & 0x7F) << (7 * k)
    return values, pos + int(stops[-1]) + 1


def _get_varint(buf: bytes, pos: int):
    v = s = 0
    while True:
        if pos >= len(buf):
            raise ValueError("truncated varint")
        byte = buf[pos]
        pos += 1
        v |= (byte & 0x7F) << s
        if not byte & 0x80:
            return v, pos
        s += 7
        if s > 70:
            raise ValueError("varint too long")


def decode(blob: bytes):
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

    code = _unpack_bits(base, n, width, bool(planes))
    side = (code & 1).astype(bool)
    rec = dec_d((code >> 1).astype(np.int64), mbits)
    u = np.where(side, 1.0 - rec, rec)
    idx_blk = np.minimum(np.arange(n) // block, nblocks - 1)
    rng = np.where(hi > lo, hi - lo, 1.0)
    x = u * rng[idx_blk] + lo[idx_blk]

    if nres:
        if len(res_blob) < 4:
            raise ValueError("truncated residual header")
        (count,) = struct.unpack_from("!I", res_blob, 0)
        if count != nres:
            raise ValueError("residual count mismatch")
        p = 4
        idxs, p = _get_varints(res_blob, p, count)
        if idxs.size and int(idxs.max()) >= n:
            raise ValueError("residual index out of range")
        need = p + 4 * count
        if len(res_blob) != need:
            raise ValueError("residual length mismatch")
        rc = np.frombuffer(res_blob[p:need], dtype="<u4").astype(np.uint32)
        u_res = bzt32_decode(rc)
        idxs = np.array(idxs, dtype=np.int64)
        x[idxs] = u_res * rng[idx_blk[idxs]] + lo[idx_blk[idxs]]

    bound = float(np.max(rng)) * 0  # per-block bound reported below
    per_block = np.max(rng) * 2.0 ** -(mbits + 1)
    return x, {"analytic_bound": float(per_block), "residual_count": int(nres),
               "bits": bits, "planes": bool(planes)}


def stats(blob: bytes) -> dict:
    n = struct.unpack_from("!Q", blob, 5)[0]
    return {"bytes": len(blob), "bytes_per_value": len(blob) / max(n, 1)}
