"""The container's error contract and its CLI, locked.

The format validates its own header, so a corrupt file must fail loudly rather than decode
garbage. These tests pin each refusal and run the shipped encode/decode path end to end.
"""
from __future__ import annotations

import json
import struct

import numpy as np
import pytest

from bztqdi import container


def _channels(n: int = 2048) -> dict:
    t = np.linspace(0.0, 6.0, n)
    return {"X": np.sin(t), "Y": np.cos(t), "V": np.linspace(-7.0, 7.0, n)}


def test_round_trip_keeps_every_channel_and_the_bound() -> None:
    channels = _channels()
    blob = container.encode_object(channels, 1e-3)
    back, meta = container.decode_object(blob)
    assert sorted(back) == sorted(channels)
    assert meta["tol"] == pytest.approx(1e-3)
    for name, values in channels.items():
        span = float(np.ptp(values))
        assert float(np.max(np.abs(back[name] - values))) <= 1e-3 * span


def test_backends_agree_and_are_interchangeable() -> None:
    channels = _channels(512)
    for backend in ("lzma6", "zlib9"):
        blob = container.encode_object(channels, 1e-2, backend=backend)
        back, _ = container.decode_object(blob)          # backend is sniffed, not stored
        assert np.allclose(back["X"], channels["X"], atol=1e-2 * np.ptp(channels["X"]))


def test_encode_refuses_impossible_inputs() -> None:
    with pytest.raises(ValueError, match="no channels"):
        container.encode_object({}, 1e-2)
    with pytest.raises(ValueError, match="at most"):
        container.encode_object({f"c{i}": np.zeros(8) for i in range(container.MAX_CHANNELS + 1)}, 1e-2)
    with pytest.raises(ValueError, match="tolerance"):
        container.encode_object(_channels(64), 0.0)
    with pytest.raises(ValueError, match="tolerance"):
        container.encode_object(_channels(64), 1.0)
    with pytest.raises(ValueError, match="one-dimensional"):
        container.encode_object({"bad": np.zeros((4, 4))}, 1e-2)
    with pytest.raises(ValueError, match="unsupported backend"):
        container.encode_object(_channels(64), 1e-2, backend="nope")


def test_decode_refuses_a_corrupt_container() -> None:
    pack = container.backends()["lzma6"]
    blob = container.encode_object(_channels(256), 1e-2)
    with pytest.raises(ValueError, match="unsupported backend"):
        container.decode_object(b"x" * 32)          # not compressed by any candidate backend
    with pytest.raises(ValueError, match="not a BZTO container"):
        container.decode_object(pack(container.MAGIC + b"\x00\x01\x02\x03"))
    raw = container._decompress(blob)
    version, nchan, tol, head_len = struct.unpack_from("!BBdI", raw, 4)
    head = json.loads(raw[18:18 + head_len].decode())
    payload = raw[18 + head_len:]

    def build(header: dict, count: int, body: bytes) -> bytes:
        text = json.dumps(header).encode()
        return pack(container.MAGIC + struct.pack("!BBdI", version, count, tol, len(text)) + text + body)

    with pytest.raises(ValueError, match="unsupported container version"):
        container.decode_object(build(head, nchan, payload)[:0] or pack(
            container.MAGIC + struct.pack("!BBdI", 99, nchan, tol, head_len) + raw[18:]))
    with pytest.raises(ValueError, match="channel count"):
        container.decode_object(build(dict(head, channels=head["channels"][:2]), nchan, payload))
    with pytest.raises(ValueError, match="payload length"):
        container.decode_object(build(dict(head, channels=[dict(head["channels"][0], bytes=10 ** 6)]),
                                     1, payload))
    wrong_n = dict(head, channels=[dict(head["channels"][0], n=head["channels"][0]["n"] + 1)]
                   + head["channels"][1:])
    with pytest.raises(ValueError, match="wrong sample count"):
        container.decode_object(build(wrong_n, nchan, payload))


def test_cli_encode_then_decode(tmp_path) -> None:
    source = tmp_path / "obj.npz"
    channels = _channels(1024)
    np.savez_compressed(source, **channels)
    blob = tmp_path / "obj.bzto"
    assert container.main(["encode", str(source), "-o", str(blob), "--tol", "1e-2"]) == 0
    assert blob.stat().st_size > 0
    back = tmp_path / "back.npz"
    assert container.main(["decode", str(blob), "-o", str(back)]) == 0
    with np.load(back) as z:
        assert sorted(z.files) == sorted(channels)
        assert np.allclose(z["V"], channels["V"], atol=1e-2 * np.ptp(channels["V"]))


def test_cli_loads_npy_and_refuses_other_suffixes(tmp_path) -> None:
    single = tmp_path / "one.npy"
    np.save(single, np.linspace(-1.0, 1.0, 512))
    loaded = container._load(single)
    assert list(loaded) == ["one"]
    other = tmp_path / "x.txt"
    other.write_text("nope", encoding="utf-8")
    with pytest.raises(ValueError, match="unsupported input"):
        container._load(other)


def test_short_channels_encode_at_every_length() -> None:
    """Regression: a channel shorter than the smallest block used to have no candidate.

    `encode_best` skipped every block wider than the channel, so a 300-sample housekeeping
    channel raised "no configuration meets the tolerance" at every tolerance. A block of the
    channel's own length is now a candidate, and the bound still holds.
    """
    for n in (1, 2, 16, 64, 128, 300, 511):
        x = np.sin(np.linspace(0.0, 6.0, n)) if n > 1 else np.array([1.0])
        for tol in (1e-1, 1e-2, 1e-3):
            blob, info = container.encode_best(x, tol)
            rec, _ = container.decode(blob)
            assert info["block"] <= n, (n, info)
            assert float(np.max(np.abs(rec - x))) <= tol * (float(np.ptp(x)) or 1.0), (n, tol)
    short = {"A": np.sin(np.linspace(0, 6, 300)), "B": np.linspace(-1, 1, 96)}
    back, meta = container.decode_object(container.encode_object(short, 1e-2))
    assert sorted(back) == ["A", "B"]
    assert [c["n"] for c in meta["channels"]] == [300, 96]
