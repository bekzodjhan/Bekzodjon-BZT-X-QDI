"""The random-access stream's error contract: a corrupt index must be refused, never trusted.

WP-1's claim is that block `i` decodes exactly. That claim is only worth something if a damaged
index cannot silently produce a plausible block, so every refusal below is pinned.
"""
from __future__ import annotations

import struct

import numpy as np
import pytest

from bztqdi import blockindex as bi


def _stream(n: int = 4096, block: int = 512) -> bytes:
    return bi.encode_indexed(np.sin(np.linspace(0.0, 20.0, n)), bits=14, block=block)


def test_parse_refuses_garbage_version_and_truncation() -> None:
    with pytest.raises(ValueError, match="not a BZT-2L stream"):
        bi.parse(b"nope" * 16)
    blob = _stream()
    bad_version = bytearray(blob)
    struct.pack_into("!B", bad_version, 4, 99)
    with pytest.raises(ValueError, match="unsupported version"):
        bi.parse(bytes(bad_version))
    bad_meta = bytearray(blob)
    struct.pack_into("!Q", bad_meta, 5, 0)              # block size 0 is impossible
    with pytest.raises(ValueError, match="invalid metadata"):
        bi.parse(bytes(bad_meta))
    with pytest.raises(ValueError, match="truncated stream"):
        bi.parse(blob[: 42])                            # header itself is incomplete
    # `parse` is a header probe: a stream whose base layer fits parses, and the tail is the
    # decoder's job. A truncated tail must therefore fail at decode, not silently pass.
    half = blob[: len(blob) // 2]
    assert bi.parse(half)["nblocks"] == bi.parse(blob)["nblocks"]
    with pytest.raises(ValueError, match="checksum mismatch"):
        bi.decode_indexed(half)


def test_decode_block_refuses_an_index_outside_the_stream() -> None:
    blob = _stream()
    geo = bi.parse(blob)
    for bad in (-1, geo["nblocks"], geo["nblocks"] + 7):
        with pytest.raises(ValueError, match="outside the stream"):
            bi.decode_block(blob, bad)


def test_crc_catches_a_flipped_payload_bit() -> None:
    blob = _stream()
    geo = bi.parse(blob)
    damaged = bytearray(blob)
    damaged[geo["base_pos"] + 100] ^= 0x01
    with pytest.raises(ValueError, match="checksum mismatch"):
        bi.decode_block(bytes(damaged), 0, verify_crc=True)
    # and a clean stream verifies
    bi.decode_block(blob, 0, verify_crc=True)


def test_residual_index_cannot_point_outside_the_stream() -> None:
    blob = _stream()
    geo = bi.parse(blob)
    index_pos = geo["base_pos"] + geo["nbase"]
    damaged = bytearray(blob)
    damaged[index_pos:index_pos + 2] = b"\xff\x7f"        # first chunk length ~16 k
    with pytest.raises(ValueError):
        bi.decode_block(bytes(damaged), geo["nblocks"] - 1)


def test_a_truncated_tail_is_refused_by_the_index_check() -> None:
    blob = _stream()
    with pytest.raises(ValueError):
        bi.decode_block(blob[:-16], bi.parse(blob)["nblocks"] - 1)


def test_every_block_round_trips_and_matches_the_full_decode() -> None:
    x = np.sin(np.linspace(0.0, 20.0, 4096))
    blob = bi.encode_indexed(x, bits=14, block=512)
    full = bi.decode_indexed(blob)
    for index in range(bi.parse(blob)["nblocks"]):
        part = bi.decode_block(blob, index)
        assert np.array_equal(part, full[index * 512:(index + 1) * 512]), index
