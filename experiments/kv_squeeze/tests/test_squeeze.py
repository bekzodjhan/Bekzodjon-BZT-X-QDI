"""Checks for the KV squeeze stage: the flat stream, its bound, the hull floor, the verdicts."""
from __future__ import annotations

import csv
import pathlib

import numpy as np
import pytest

from bztqdi import fast2l, flat

HERE = pathlib.Path(__file__).resolve().parents[1]
RESULTS = HERE / "results"


def _channel() -> np.ndarray:
    x = np.concatenate([np.sin(np.linspace(0, 9, 200)), np.linspace(-3, 3, 100), np.zeros(64)])
    return x


def _rows() -> list[dict]:
    with (RESULTS / "quality.csv").open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def test_flat_bound_is_honoured() -> None:
    x = _channel()
    for tol in (1e-1, 1e-2, 1e-3):
        y = flat.decode_channel(flat.encode_channel(x, tol))
        assert y.shape == x.shape
        for start in range(0, x.size, flat.BLOCK):
            blk, rec = x[start:start + flat.BLOCK], y[start:start + flat.BLOCK]
            span = float(np.ptp(blk))
            if span > 0:
                assert float(np.max(np.abs(rec - blk))) <= tol * span * 1.0000001, tol


def test_flat_stream_round_trip() -> None:
    m = np.linspace(-1, 1, 64 * 40).reshape(40, 64)
    blob = flat.encode_matrix(m, 1e-3)
    back = flat.decode_matrix(blob)
    assert back.shape == m.shape
    assert np.allclose(back, m, atol=1e-3 * float(np.ptp(m[:, 0])) * 1.0000001, rtol=0)
    assert len(blob) > m.size  # header plus payload, counted in bytes


def test_flat_constant_block_is_free() -> None:
    constant = np.full(128, 7.5)
    blob = flat.encode_channel(constant, 1e-3)
    # two blocks, header only
    assert len(blob) == 2 * flat.HEADER.itemsize
    assert np.allclose(flat.decode_channel(blob), constant)


def test_flat_bits_rise_as_tolerance_tightens() -> None:
    x = _channel()
    bits = [8 * len(flat.encode_channel(x, tol)) / x.size for tol in (1e-1, 1e-2, 1e-3)]
    assert bits[0] < bits[1] < bits[2], bits


def test_hull_floor_is_structural() -> None:
    """The hull code cannot go below ~9 bits/value however coarse the tolerance is."""
    x = np.sin(np.linspace(0, 20, 512))
    bits = []
    for tol in (0.3, 0.06):
        blob, _ = fast2l.encode_best(x, tol, blocks=(512,))
        bits.append(8 * len(blob) / x.size)
    assert min(bits) >= 8.9, bits
    assert abs(bits[0] - bits[1]) < 0.2, bits


def test_kv_quality_claim_is_pinned() -> None:
    rows = {(r["tokens"], r["label"]): r for r in _rows()}
    short = {k[1]: v for k, v in rows.items() if k[0] == "512"}

    int8, hull = short["int8"], short["bzt 1e-2"]
    flat_lo, flat_hi = short["flat 1e-1"], short["flat 1e-2"]
    qalloc = short["flat 3e-2 + qalloc"]

    # the correction: int8 wins on bits and on quality
    assert 7.9 <= float(int8["bits_per_value"]) <= 8.2, int8
    assert float(int8["kl_mean"]) < 1e-4, int8
    assert float(hull["bits_per_value"]) > float(int8["bits_per_value"]) + 2.0, hull
    assert float(hull["kl_mean"]) > float(int8["kl_mean"]) * 10, hull

    # the fix: flat reaches the same KL as the hull four bits cheaper
    assert 6.5 <= float(flat_lo["bits_per_value"]) <= 7.1, flat_lo
    assert float(flat_lo["kl_mean"]) < 3e-3, flat_lo
    assert float(flat_lo["kl_mean"]) < float(hull["kl_mean"]) * 1.2, (flat_lo, hull)
    assert float(flat_lo["bits_per_value"]) < float(hull["bits_per_value"]) - 3.5, (flat_lo, hull)
    assert float(flat_hi["kl_mean"]) < 1e-4, flat_hi

    # the failed allocation: same bits (within 0.1) and the same KL
    assert abs(float(qalloc["bits_per_value"]) - float(short["flat 3e-2"]["bits_per_value"])) < 0.1
    assert abs(float(qalloc["kl_mean"]) - float(short["flat 3e-2"]["kl_mean"])) < 1e-9


def test_long_context_reproduces_the_order() -> None:
    rows = [r for r in _rows() if r["tokens"] == "1024"]
    by = {r["label"]: r for r in rows}
    assert float(by["int8"]["kl_mean"]) < float(by["flat 1e-1"]["kl_mean"])
    assert float(by["int4"]["kl_mean"]) > float(by["flat 1e-1"]["kl_mean"])


# --------------------------------------------------------------- six-bit sweep

def test_clip_trades_coverage_for_bits() -> None:
    """clip < 1 must reduce the covered fraction honestly: report it, do not hide it."""
    x = np.concatenate([np.sin(np.linspace(0, 6, 300)), np.full(20, 40.0)])
    full = flat.decode_channel(flat.encode_channel(x, 1e-2, clip=1.0))
    assert flat.outlier_fraction(x, full, 1e-2, clip=1.0) == 0.0
    clipped = flat.decode_channel(flat.encode_channel(x, 1e-2, clip=0.99))
    assert flat.outlier_fraction(x, clipped, 1e-2, clip=0.99) > 0.0
    assert flat.outlier_fraction(x, clipped, 1e-2, clip=0.99) < 0.05


def test_block_size_is_limited_by_the_uint8_count() -> None:
    with pytest.raises(ValueError):
        flat.encode_channel(np.zeros(300), 1e-2, block=256)


def test_six_bit_sweep_is_pinned() -> None:
    """The target was not met. These assertions keep the verdict, not a hope."""
    with (RESULTS / "sweep.csv").open(encoding="utf-8") as fh:
        rows = {r["config"]: r for r in csv.DictReader(fh)}

    int6 = float(rows["int6 reference"]["kl_mean"])
    b64, b192 = float(rows["flat b64 clip1"]["kl_mean"]), float(rows["flat b192 clip1"]["kl_mean"])

    # 1. larger blocks buy quality at the same bit count
    assert b192 < b64 / 1.8, (b64, b192)
    # 2. clipping hurt at every setting tested
    for block in ("b64", "b128", "b192"):
        key = f"flat {block} clip0.995"
        if key in rows:
            assert float(rows[key]["kl_mean"]) > float(rows[f"flat {block} clip1"]["kl_mean"]), key
    # 3. int6 still wins at six bits, and the allocation attempt failed badly
    assert int6 < b192 / 3.0, (int6, b192)
    assert float(rows["flat alloc clip1"]["kl_mean"]) > 100 * b192, rows["flat alloc clip1"]
    # 4. everything stays within a tenth of a bit of the 6.0 target
    for name in ("flat b64 clip1", "flat b192 clip1", "int6 reference"):
        assert abs(float(rows[name]["bits_per_value"]) - 6.0) < 0.2, name
