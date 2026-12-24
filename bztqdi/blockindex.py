"""Random access for the two codecs: read one block, not the whole stream.

`docs/BZT_LEDGER_REPORT.md` §5 lists random access as a reason the codec is not used in an
archive. This module closes it without touching the frozen v1 format:

* the **base layer needs no index at all** — every block's bits are computable from the header
  (`n`, `block`, `bits`, `planes`), so a block read is arithmetic, not a table;
* the **residual layer does** — v1 writes one sorted varint list, so a reader has to walk it.
  v2 (`encode_indexed`) groups the residuals per block and prefixes each chunk with its length
  in a varint, so the whole index costs about two bytes per block and a block read jumps
  straight to its chunk.

`encode(index=False)` keeps producing v1 bytes; the 60 sha256 hashes in
`experiments/bzt_ledger/results/encode_hashes.json` are the proof and a test recomputes them.
"""
from __future__ import annotations

import struct
import zlib

import numpy as np

from bztqdi import twolayer as tl
from bztqdi.formats import bzt32_decode, bzt32_encode

VERSION_INDEXED = 2
HEAD_STRUCT = "!BQQQiIIB"


def _bits_slice(buf: bytes, start_bit: int, count: int) -> np.ndarray:
    """`count` bits starting at `start_bit`, most-significant-bit first within each byte."""
    start_byte = start_bit // 8
    offset = start_bit % 8
    need = (offset + count + 7) // 8
    chunk = buf[start_byte:start_byte + need]
    if len(chunk) * 8 < offset + count:
        raise ValueError("bit range runs past the end of the stream")
    return np.unpackbits(np.frombuffer(chunk, dtype=np.uint8))[offset:offset + count]


def parse(blob: bytes) -> dict:
    """Header geometry only: no value is decoded, no checksum is verified."""
    blob = bytes(blob)
    if len(blob) < 42 or blob[:4] != tl.MAGIC:
        raise ValueError("not a BZT-2L stream")
    version, n, block, nblocks, bits, nres, planes, flags = struct.unpack_from(HEAD_STRUCT, blob, 4)
    if version not in (tl.VERSION, VERSION_INDEXED):
        raise ValueError("unsupported version")
    if block == 0 or nblocks != (n + block - 1) // block or n > (1 << 28):
        raise ValueError("invalid metadata")
    mbits = bits - 1 - tl.EBITS
    width = 1 + tl.EBITS + mbits
    nbase = (n * width + 7) // 8
    head_len = 42 + 16 * nblocks
    if len(blob) < head_len + 4 + nbase:
        raise ValueError("truncated stream")
    lo = np.frombuffer(blob[42:42 + 8 * nblocks], dtype="<f8").astype(np.float64)
    hi = np.frombuffer(blob[42 + 8 * nblocks:42 + 16 * nblocks], dtype="<f8").astype(np.float64)
    return {"version": version, "n": n, "block": block, "nblocks": nblocks, "bits": bits,
            "nres": nres, "planes": bool(planes), "flags": flags, "width": width, "mbits": mbits,
            "head_len": head_len, "nbase": nbase, "lo": lo, "hi": hi,
            "crc_pos": head_len, "base_pos": head_len + 4}


def _base_block(blob: bytes, geo: dict, index: int) -> np.ndarray:
    """Codes of one block, read straight out of the bit-packed base layer."""
    n, block, width = geo["n"], geo["block"], geo["width"]
    start = index * block
    count = min(block, n - start)
    if count <= 0:
        raise ValueError(f"block {index} is outside the stream ({geo['nblocks']} blocks)")
    base = blob[geo["base_pos"]:geo["base_pos"] + geo["nbase"]]
    if geo["planes"]:
        planes = np.empty((width, count), dtype=np.uint8)
        for p in range(width):
            planes[p] = _bits_slice(base, p * n + start, count)
        code = np.zeros(count, dtype=np.int64)
        for p in range(width):
            code |= planes[p].astype(np.int64) << np.int64(p)
        return code
    bits = _bits_slice(base, start * width, count * width)
    matrix = bits.reshape(count, width).astype(np.int64)
    weights = np.int64(1) << np.arange(width - 1, -1, -1, dtype=np.int64)
    return matrix @ weights


def _u_from_codes(code: np.ndarray, mbits: int) -> np.ndarray:
    side = (code & 1).astype(bool)
    rec = tl.dec_d((code >> 1).astype(np.int64), mbits)
    return np.where(side, 1.0 - rec, rec)


def _residual_chunks_v2(blob: bytes, geo: dict) -> list[tuple[int, int]]:
    """(start, end) byte ranges of each block's residual chunk, from the varint length index."""
    pos = geo["base_pos"] + geo["nbase"]
    lens, pos = tl._get_varints(blob, pos, geo["nblocks"])
    if lens.size and int(lens.min()) < 0:
        raise ValueError("negative chunk length in the index")
    starts = np.cumsum(lens) - lens
    out = []
    for i in range(geo["nblocks"]):
        start = pos + int(starts[i])
        end = start + int(lens[i])
        if end > len(blob) or end < start:
            raise ValueError(f"index entry {i} points outside the stream")
        out.append((start, end))
    if pos + int(lens.sum()) != len(blob):
        raise ValueError("index does not account for the whole residual region")
    return out


def _apply_residuals_v2(blob: bytes, geo: dict, index: int, chunk: tuple[int, int],
                        u: np.ndarray) -> np.ndarray:
    start, end = chunk
    if end == start:
        return u
    counts, pos = tl._get_varints(blob, start, 1)
    count = int(counts[0])
    if count == 0:
        if end != pos:
            raise ValueError("empty residual chunk carries bytes")
        return u
    rel, pos = tl._get_varints(blob, pos, count)
    need = pos + 4 * count
    if need != end:
        raise ValueError("residual chunk length disagrees with its index entry")
    base_index = index * geo["block"]
    absolute = rel + base_index
    if int(absolute.max()) >= geo["n"] or (absolute < base_index).any():
        raise ValueError("residual index out of range for this block")
    codes = np.frombuffer(blob[pos:need], dtype="<u4").astype(np.uint32)
    u = u.copy()
    u[absolute - base_index] = bzt32_decode(codes)
    return u


def _apply_residuals_v1(blob: bytes, geo: dict, index: int, u: np.ndarray) -> np.ndarray:
    """v1 keeps one sorted list: walk it, keep the entries that land in this block."""
    if not geo["nres"]:
        return u
    pos = geo["base_pos"] + geo["nbase"]
    (count,) = struct.unpack_from("!I", blob, pos)
    if count != geo["nres"]:
        raise ValueError("residual count mismatch")
    idxs, pos = tl._get_varints(blob, pos + 4, count)
    codes = np.frombuffer(blob[pos:pos + 4 * count], dtype="<u4").astype(np.uint32)
    lo, hi = index * geo["block"], index * geo["block"] + u.size
    keep = np.flatnonzero((idxs >= lo) & (idxs < hi))
    if keep.size:
        u = u.copy()
        u[idxs[keep] - lo] = bzt32_decode(codes[keep])
    return u


def decode_block(blob: bytes, index: int, *, verify_crc: bool = False) -> np.ndarray:
    """Values of one block, without decoding any other block.

    `verify_crc` is off by default: the checksum covers the whole base and residual region, so
    verifying it means reading the whole stream, which is exactly what a block read avoids.
    A caller who wants the checksum should call `decode` once.
    """
    geo = parse(blob)
    if not 0 <= index < geo["nblocks"]:
        raise ValueError(f"block {index} is outside the stream ({geo['nblocks']} blocks)")
    if verify_crc:
        blob = bytes(blob)
        (crc,) = struct.unpack_from("!I", blob, geo["crc_pos"])
        if zlib.crc32(blob[geo["base_pos"]:]) & 0xFFFFFFFF != crc:
            raise ValueError("checksum mismatch")
    code = _base_block(blob, geo, index)
    u = _u_from_codes(code, geo["mbits"])
    if geo["version"] == VERSION_INDEXED:
        u = _apply_residuals_v2(blob, geo, index, _residual_chunks_v2(blob, geo)[index], u)
    else:
        u = _apply_residuals_v1(blob, geo, index, u)
    rng = float(geo["hi"][index] - geo["lo"][index]) or 1.0
    return u * rng + geo["lo"][index]


def encode_indexed(x, bits: int = 14, block: int = 1024, *, planes: bool = True,
                   residual: bool = True, rel_tol: float = 1e-4) -> bytes:
    """v2 stream: same base layer as v1, residuals grouped per block with a length index."""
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
    mbits = bits - 1 - tl.EBITS
    code = tl.enc_d(d, mbits).astype(np.int64) << np.int64(1)
    code |= side.astype(np.int64)
    width = 1 + tl.EBITS + mbits
    base = tl._pack_bits(code, width, planes)

    rec = tl.dec_d((code >> 1).astype(np.int64), mbits)
    u_hat = np.where(side, 1.0 - rec, rec)
    blk_of = np.minimum(np.arange(n) // block, len(lo) - 1)
    err = np.abs(u_hat - u) * rng[blk_of]
    idx = np.flatnonzero(err > rel_tol * rng[blk_of])
    nres = 0
    chunks: list[bytes] = []
    if residual and idx.size:
        nres = int(idx.size)
        codes = bzt32_encode(np.clip(u[idx], 0.0, 1.0))
        owner = idx // block
        for blk in range(len(lo)):
            keep = np.flatnonzero(owner == blk)
            if not keep.size:
                chunks.append(tl._put_varints(np.array([0])))
                continue
            rel = idx[keep] - blk * block
            chunks.append(tl._put_varints(np.array([keep.size])) + tl._put_varints(rel)
                          + codes[keep].astype("<u4").tobytes())
    else:
        chunks = [tl._put_varints(np.array([0])) for _ in range(len(lo))]
    index = tl._put_varints(np.array([len(c) for c in chunks], dtype=np.uint64))
    res_blob = index + b"".join(chunks)

    head = bytearray(tl.MAGIC)
    head += struct.pack(HEAD_STRUCT, VERSION_INDEXED, n, block, len(lo), bits, nres, planes, 1)
    head += lo.astype("<f8").tobytes()
    head += hi.astype("<f8").tobytes()
    head += struct.pack("!I", zlib.crc32(base + res_blob) & 0xFFFFFFFF)
    return bytes(head) + base + res_blob


def _residual_table_v1(blob: bytes, geo: dict) -> tuple[np.ndarray, np.ndarray] | None:
    """(positions, codes) of the v1 residual list, parsed once."""
    if not geo["nres"]:
        return None
    pos = geo["base_pos"] + geo["nbase"]
    (count,) = struct.unpack_from("!I", blob, pos)
    if count != geo["nres"]:
        raise ValueError("residual count mismatch")
    idxs, pos = tl._get_varints(blob, pos + 4, count)
    if idxs.size and int(idxs.max()) >= geo["n"]:
        raise ValueError("residual index out of range")
    need = pos + 4 * count
    if need > len(blob):
        raise ValueError("truncated residual codes")
    return idxs, np.frombuffer(blob[pos:need], dtype="<u4").astype(np.uint32)


class BlockReader:
    """Parse once, read many blocks.

    `decode_block(blob, i)` is the one-shot convenience wrapper and pays the header (and, for v1,
    the residual-list) parse on every call. An archive reader opens a stream once, so this class
    keeps the geometry, the v2 chunk table or the v1 residual table, and serves block reads from
    them.
    """

    def __init__(self, blob: bytes, *, verify_crc: bool = False):
        self.blob = bytes(blob)
        self.geo = parse(self.blob)
        self.indexed = self.geo["version"] == VERSION_INDEXED
        if verify_crc:
            (crc,) = struct.unpack_from("!I", self.blob, self.geo["crc_pos"])
            if zlib.crc32(self.blob[self.geo["base_pos"]:]) & 0xFFFFFFFF != crc:
                raise ValueError("checksum mismatch")
        self._chunks = (_residual_chunks_v2(self.blob, self.geo) if self.indexed else None)
        self._table = None if self.indexed else _residual_table_v1(self.blob, self.geo)

    @property
    def nblocks(self) -> int:
        return self.geo["nblocks"]

    def block(self, index: int) -> np.ndarray:
        geo = self.geo
        if not 0 <= index < geo["nblocks"]:
            raise ValueError(f"block {index} is outside the stream ({geo['nblocks']} blocks)")
        u = _u_from_codes(_base_block(self.blob, geo, index), geo["mbits"])
        if self.indexed:
            u = _apply_residuals_v2(self.blob, geo, index, self._chunks[index], u)
        elif self._table is not None:
            idxs, codes = self._table
            lo, hi = index * geo["block"], index * geo["block"] + u.size
            keep = np.flatnonzero((idxs >= lo) & (idxs < hi))
            if keep.size:
                u = u.copy()
                u[idxs[keep] - lo] = bzt32_decode(codes[keep])
        rng = float(geo["hi"][index] - geo["lo"][index]) or 1.0
        return u * rng + geo["lo"][index]

    def bytes_touched(self, index: int) -> int:
        """Bytes a reader must have in hand to return this block, from the stream alone.

        v2: one base slice plus this block's residual chunk, plus the length index (~2 B/block).
        v1: the base slice plus the *whole* residual region, because the sorted varint list has
        to be walked from its start to know which entries belong to this block.
        """
        geo = self.geo
        if geo["planes"]:
            base_bytes = geo["width"] * (((geo["block"] + 7) // 8) + 1)
        else:
            base_bytes = ((geo["block"] * geo["width"] + 7) // 8) + 1
        if self.indexed:
            start, end = self._chunks[index]
            return base_bytes + (end - start) + 2 * geo["nblocks"]
        return base_bytes + (len(self.blob) - (geo["base_pos"] + geo["nbase"]))


def decode_indexed(blob: bytes, *, verify_crc: bool = True) -> np.ndarray:
    """Full decode of a v2 stream, block by block (same values as a v1 decode of the same bits)."""
    geo = parse(blob)
    if geo["version"] != VERSION_INDEXED:
        raise ValueError("not a v2 stream")
    if verify_crc:
        (crc,) = struct.unpack_from("!I", bytes(blob), geo["crc_pos"])
        if zlib.crc32(bytes(blob)[geo["base_pos"]:]) & 0xFFFFFFFF != crc:
            raise ValueError("checksum mismatch")
    return np.concatenate([decode_block(blob, i) for i in range(geo["nblocks"])])[:geo["n"]]


def decode(blob: bytes) -> np.ndarray:
    """Values of a v1 or v2 stream; v1 goes through the reference decoder unchanged."""
    version = parse(blob)["version"]
    if version == VERSION_INDEXED:
        return decode_indexed(blob)
    return tl.decode(blob)[0]


def flat_decode_block(blob: bytes, index: int, *, checksum: bool = False) -> np.ndarray:
    """One block of a `bztqdi.flat` channel.

    flat is block-contiguous by construction (8-byte header, then that block's codes), so random
    access needs no index at all — only a walk over the headers, which costs 8 bytes per block
    and decodes no value.
    """
    from bztqdi import flat

    if checksum:
        blob = flat._unseal(blob)
    off = 0
    for i in range(index + 1):
        if off + flat.HEADER.itemsize > len(blob):
            raise ValueError(f"block {index} is outside the stream ({i} blocks present)")
        lo, hi, bits, count = np.frombuffer(blob[off:off + flat.HEADER.itemsize],
                                            dtype=flat.HEADER)[0]
        off += flat.HEADER.itemsize
        count = int(count)
        bits = int(bits)
        if bits == 0:
            if i == index:
                return np.full(count, lo, dtype=np.float64)
            continue
        nbytes = (count * bits + 7) // 8
        if off + nbytes > len(blob):
            raise ValueError(f"block {index} runs past the end of the stream")
        if i == index:
            flat_bits = np.unpackbits(np.frombuffer(blob[off:off + nbytes], dtype=np.uint8))
            matrix = flat_bits[:count * bits].reshape(count, bits).astype(np.int64)
            weights = np.int64(1) << np.arange(bits - 1, -1, -1, dtype=np.int64)
            codes = matrix @ weights
            span = float(hi) - float(lo)
            return float(lo) + codes / float(2 ** bits - 1) * span
        off += nbytes
    raise ValueError(f"block {index} is outside the stream")
