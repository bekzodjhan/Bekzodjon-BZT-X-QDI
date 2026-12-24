"""WP-1 acceptance tests: random access must be exact, cheap, and must not touch v1.

The claim under test is narrow and checkable:

1. with the index off, the encoder still writes the frozen v1 bytes (60 sha256 hashes);
2. `decode_block` returns exactly the slice a full decode returns, for every block;
3. a broken index raises, it never decodes silently;
4. the v2 index costs about two bytes per block;
5. finer blocks buy cheaper access and cost bits — the trade is measured, not assumed.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import struct

import numpy as np
import pytest

from bztqdi import blockindex as bi, flat, twolayer as tl
from experiments.bzt_ledger.datasets import objects

ROOT = pathlib.Path(__file__).resolve().parents[3]
LEDGER_RESULTS = ROOT / "experiments" / "bzt_ledger" / "results"
RESULTS = ROOT / "experiments" / "random_access" / "results"

PAIRS = (("ISS", "X"), ("GOES16", "X"), ("Parker", "VX"))


def _channel(name: str, channel: str) -> np.ndarray:
    values = objects()[name][channel]
    return values[np.isfinite(values)]


def test_v1_bytes_are_unchanged() -> None:
    """The index is a v2 feature: the v1 encoder must still write the pinned bytes."""
    want = json.loads((LEDGER_RESULTS / "encode_hashes.json").read_text(encoding="utf-8"))
    objs = objects()
    for key, digest in want.items():
        name, tol, channel = key.split("|")
        blob, _ = tl.encode_best(objs[name][channel], float(tol))
        assert hashlib.sha256(blob).hexdigest() == digest, key


@pytest.mark.parametrize("name,channel", PAIRS)
def test_v2_values_equal_v1(name: str, channel: str) -> None:
    x = _channel(name, channel)
    v1 = tl.encode(x, bits=14, block=512, rel_tol=1e-3)
    v2 = bi.encode_indexed(x, bits=14, block=512, rel_tol=1e-3)
    full1, _ = tl.decode(v1)
    full2 = bi.decode(v2)
    assert np.array_equal(full1, full2)


@pytest.mark.parametrize("name,channel", PAIRS)
def test_every_block_read_matches_full_decode(name: str, channel: str) -> None:
    x = _channel(name, channel)
    for blob in (tl.encode(x, bits=14, block=512, rel_tol=1e-3),
                 bi.encode_indexed(x, bits=14, block=512, rel_tol=1e-3)):
        full = bi.decode(blob)
        reader = bi.BlockReader(blob)
        assert reader.nblocks == (x.size + 511) // 512
        for i in range(reader.nblocks):
            part = reader.block(i)
            assert np.array_equal(part, full[i * 512:i * 512 + part.size]), (name, i)
            assert np.array_equal(bi.decode_block(blob, i), part), (name, i)


def test_flat_block_read_matches_full_decode() -> None:
    for name, channel in PAIRS:
        x = _channel(name, channel)
        for block in (64, 128):
            blob = flat.encode_channel(x, 1e-2, block=block)
            full = flat.decode_channel(blob)
            nblocks = (x.size + block - 1) // block
            for i in range(nblocks):
                part = bi.flat_decode_block(blob, i)
                assert np.array_equal(part, full[i * block:i * block + part.size]), (name, i)


def test_broken_index_raises() -> None:
    """A corrupted index or chunk must be rejected, never decoded into plausible garbage."""
    x = _channel("ISS", "X")
    v2 = bi.encode_indexed(x, bits=14, block=512, rel_tol=1e-3)
    geo = bi.parse(v2)
    index_pos = geo["base_pos"] + geo["nbase"]

    # 1. a length that no longer accounts for the residual region
    broken = bytearray(v2)
    broken[index_pos] = 0x7F
    with pytest.raises(ValueError):
        bi.decode(bytes(broken))
    with pytest.raises(ValueError):
        bi.BlockReader(bytes(broken))

    # 2. a corrupted count inside a chunk: the chunk's own header must agree with its index entry
    dense = bi.encode_indexed(x, bits=8, block=512, rel_tol=1e-5)   # residuals actually used
    reader = bi.BlockReader(dense)
    assert reader.geo["nres"] > 0
    lengths = [end - start for start, end in reader._chunks]
    chunk = next(i for i, length in enumerate(lengths) if length > 2)
    damaged = bytearray(dense)
    damaged[reader._chunks[chunk][0]] = 0x7F
    with pytest.raises(ValueError):
        bi.BlockReader(bytes(damaged)).block(chunk)

    # 3. an index entry pointing past the end of the stream
    tail = bytearray(v2)
    tail[index_pos] = 0xFF
    tail[index_pos + 1] = 0x7F
    with pytest.raises(ValueError):
        bi.BlockReader(bytes(tail))


def test_crc_catches_a_corrupted_base_byte() -> None:
    """Without the CRC a block read trusts the base layer; with it, a flipped bit is refused."""
    x = _channel("ISS", "X")
    blob = bytearray(bi.encode_indexed(x, bits=14, block=512, rel_tol=1e-3))
    blob[bi.parse(bytes(blob))["base_pos"] + 5] ^= 0xFF
    with pytest.raises(ValueError):
        bi.BlockReader(bytes(blob), verify_crc=True)
    with pytest.raises(ValueError):
        bi.decode(bytes(blob))


def test_block_index_out_of_range_raises() -> None:
    x = _channel("ISS", "X")
    blob = tl.encode(x, bits=14, block=512, rel_tol=1e-3)
    reader = bi.BlockReader(blob)
    for bad in (-1, reader.nblocks):
        with pytest.raises(ValueError):
            reader.block(bad)
        with pytest.raises(ValueError):
            bi.decode_block(blob, bad)


def test_truncated_stream_raises() -> None:
    x = _channel("ISS", "X")
    blob = bi.encode_indexed(x, bits=14, block=512, rel_tol=1e-3)
    with pytest.raises(ValueError):
        bi.BlockReader(blob[:-8])
    with pytest.raises(ValueError):
        bi.parse(b"BZ2L" + b"\x00" * 10)


def test_index_cost_is_pinned() -> None:
    """Two bytes per block, +0.13 % of bits over 102 real channels."""
    summary = json.loads((RESULTS / "summary.json").read_text(encoding="utf-8"))
    assert summary["rows"] == 102
    assert abs(summary["index_bytes_per_block_median"] - 2.0) < 0.51
    assert summary["index_delta_percent"] < 0.5, summary["index_delta_percent"]


def test_access_granularity_costs_bits() -> None:
    """Finer blocks buy cheaper access and cost bits; both sides are recorded."""
    rows = json.loads((RESULTS / "granularity.json").read_text(encoding="utf-8"))
    omni = {r["block"]: r for r in rows if r["object"] == "OMNI2" and r["channel"] == "V_sw"}
    assert omni[128]["touched"] < 0.02, omni[128]
    assert omni[8192]["touched"] > 0.05, omni[8192]
    price = omni[128]["v1_bits"] - omni[8192]["v1_bits"]
    assert 0.5 < price < 1.5, price               # measured 0.98 bits for 64x finer access
    assert omni[128]["nblocks"] > 10 * omni[8192]["nblocks"]


def test_long_stream_read_is_cheaper_than_full_decode() -> None:
    """On the longest real channel a block read must cost a fraction of a full decode."""
    rows = json.loads((RESULTS / "granularity.json").read_text(encoding="utf-8"))
    long_rows = [r for r in rows if r["n"] >= 20000]
    assert long_rows
    for row in long_rows:
        assert row["touched"] < 0.15, row
        assert row["reader_ratio"] < 0.5, row
