"""Corruption, the optional checksum, and bit-exactness under batching (roadmap B3, A6)."""
from __future__ import annotations

import numpy as np
import pytest

from bztqdi import fast32, fast2l, flat, formats
from experiments.robustness import fuzz


def test_fuzz_finds_no_defects_in_the_shipped_decoders() -> None:
    result = fuzz.run(count=6000)
    for name, row in result["decoders"].items():
        assert row["defects"] == 0, (name, row)
        assert row["worst_seconds"] < 5.0, (name, row["worst_seconds"])


def test_fuzz_is_reproducible_from_its_seed() -> None:
    a = fuzz.run(count=300, seed=1234)
    b = fuzz.run(count=300, seed=1234)
    counts = lambda r: {k: (v["accepted"], v["rejected"], v["defects"]) for k, v in r["decoders"].items()}
    assert counts(a) == counts(b)


def test_checksum_catches_corruption_that_flat_would_otherwise_accept() -> None:
    x = np.sin(np.linspace(0, 30, 512)) * 5.0
    sealed = flat.encode_channel(x, 1e-2, checksum=True)
    assert len(sealed) == len(flat.encode_channel(x, 1e-2)) + 4
    broken = bytearray(sealed)
    broken[20] ^= 0x40
    with pytest.raises(ValueError):
        flat.decode_channel(bytes(broken), checksum=True)
    # and the unsealed stream is the documented risk: it decodes anyway
    unsealed = flat.encode_channel(x, 1e-2)
    broken2 = bytearray(unsealed)
    broken2[20] ^= 0x40
    flat.decode_channel(bytes(broken2))          # no exception, silently wrong
    assert np.allclose(flat.decode_channel(sealed, checksum=True), x, atol=1e-1)


def test_matrix_checksum_round_trip() -> None:
    m = np.linspace(-2, 2, 64 * 9).reshape(9, 64)
    blob = flat.encode_matrix(m, 1e-3, checksum=True)
    assert flat.decode_matrix(blob, checksum=True).shape == m.shape
    with pytest.raises(ValueError):
        flat.decode_matrix(blob[:-6] + b"\x00\x00\x00\x00", checksum=True)


def test_batching_is_bit_exact_for_bzt_r32() -> None:
    """A6: arbitrary batch shapes must produce the same codes as the reference."""
    t = np.arange(100_000, dtype=np.float64)
    x = 0.5 + 0.5 * np.sin(t / 97.0) * np.cos(t / 31.0)
    x = np.clip(x, 0.0, 1.0)
    reference = formats.bzt32_encode(x)
    for batch in (1, 3, 7, 64, 1000, 99_999):
        codes = np.concatenate([fast32.encode(x[i:i + batch]) for i in range(0, x.size, batch)])
        assert np.array_equal(codes, reference), batch


def test_vectorised_encoder_is_bit_exact_for_the_telemetry_channel() -> None:
    t = np.arange(4096, dtype=np.float64)
    channel = np.sin(t / 13.0) + 0.25 * np.cos(t / 3.0)
    from bztqdi import twolayer

    blob_fast, _ = fast2l.encode_best(channel, 1e-2, blocks=(1024,))
    blob_ref, _ = twolayer.encode_best(channel, 1e-2, blocks=(1024,))
    assert blob_fast == blob_ref
