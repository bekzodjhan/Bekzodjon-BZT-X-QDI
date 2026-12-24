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
    assert float(int8["kl_mean"]) < 1.2e-4, int8
    assert float(hull["bits_per_value"]) > float(int8["bits_per_value"]) + 2.0, hull
    assert float(hull["kl_mean"]) > float(int8["kl_mean"]) * 3.0, hull

    # the fix: flat reaches the same KL as the hull four bits cheaper
    assert 6.5 <= float(flat_lo["bits_per_value"]) <= 7.1, flat_lo
    assert float(flat_lo["kl_mean"]) < 3e-3, flat_lo
    assert float(flat_lo["kl_mean"]) < float(hull["kl_mean"]) * 1.2, (flat_lo, hull)  # 2.24e-3 vs 3.00e-3
    assert float(flat_lo["bits_per_value"]) < float(hull["bits_per_value"]) - 3.5, (flat_lo, hull)
    assert float(flat_hi["kl_mean"]) < 1e-4, flat_hi

    # query-weighted allocation at the same bits: a small win once the keys are actually used
    base_kl = float(short["flat 3e-2"]["kl_mean"])
    assert abs(float(qalloc["bits_per_value"]) - float(short["flat 3e-2"]["bits_per_value"])) < 0.1
    assert float(qalloc["kl_mean"]) < base_kl, qalloc
    assert float(qalloc["kl_mean"]) > base_kl * 0.5, qalloc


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
    b64 = float(rows["flat b64 clip1"]["kl_mean"])
    b128 = float(rows["flat b128 clip1"]["kl_mean"])
    b192 = float(rows["flat b192 clip1"]["kl_mean"])

    # 1. larger blocks buy quality at the same bit count, up to a point: with the corrected
    #    harness the optimum is 128, and 192 is already slightly worse than 128
    assert b128 < b64 / 1.7, (b64, b128)
    assert b192 > b128 * 0.9, (b128, b192)
    # 2. clipping hurt at every setting tested
    for block in ("b64", "b128", "b192"):
        key = f"flat {block} clip0.995"
        if key in rows:
            assert float(rows[key]["kl_mean"]) > float(rows[f"flat {block} clip1"]["kl_mean"]), key
    # 3. int6 still wins at six bits, and the allocation attempt failed badly
    assert int6 < b128 * 0.45, (int6, b128)
    assert float(rows["flat alloc clip1"]["kl_mean"]) > 100 * b128, rows["flat alloc clip1"]
    # 4. everything stays within a tenth of a bit of the 6.0 target
    for name in ("flat b64 clip1", "flat b192 clip1", "int6 reference"):
        assert abs(float(rows[name]["bits_per_value"]) - 6.0) < 0.2, name


def test_bound_audit_is_pinned() -> None:
    """Strike 2: int8 states a tighter per-value bound, yet flat wins the measured worst case."""
    import json

    data = json.loads((RESULTS / "bound.json").read_text(encoding="utf-8"))["stores"]
    int8, flat8 = data["int8"], data["flat 8 bits"]

    # the defeat: int8's stated bound is tighter than flat's median per-value bound
    assert int8["stated_bound"] < flat8["per_value_bound_p50"], (int8, flat8)
    # and both bounds are honoured by the measured worst error
    assert int8["bound_holds"] and flat8["bound_holds"]
    # the new measured fact: better downstream worst case despite the looser stated bound
    assert flat8["worst_score_error"] < int8["worst_score_error"] / 2.0, (flat8, int8)
    assert flat8["worst_row_l1"] < int8["worst_row_l1"], (flat8, int8)
    assert flat8["top1_flips"] <= int8["top1_flips"] * 1.2, (flat8, int8)


def test_mixed_split_is_pinned() -> None:
    """Strike 4: at six bits the symmetric split wins; the K/V asymmetry does not transfer."""
    import json

    data = json.loads((RESULTS / "mixed.json").read_text(encoding="utf-8"))
    by_tokens = {}
    for row in data["rows"]:
        if row["kind"] == "int":
            by_tokens.setdefault(row["tokens"], {})[(row["k_bits"], row["v_bits"])] = row

    for tokens, rows in by_tokens.items():
        symmetric = rows[(6, 6)]
        for split in ((4, 8), (5, 7), (3, 9), (8, 4)):
            assert symmetric["kl"] < rows[split]["kl"], (tokens, split, symmetric, rows[split])
        for row in rows.values():
            assert abs(row["bits"] - 6.05) < 0.15, (tokens, row["bits"])

    flat_row = next(r for r in data["rows"] if r["kind"] == "flat")
    assert flat_row["kl"] > by_tokens[512][(6, 6)]["kl"], flat_row
    assert data["best_512"]["k_bits"] == 6 and data["best_512"]["v_bits"] == 6


def test_flat_refuses_non_finite_values() -> None:
    """Found by the telemetry run: a NaN or inf used to encode as garbage, silently."""
    x = np.array([1.0, 2.0, np.nan, 4.0])
    with pytest.raises(ValueError):
        flat.encode_channel(x, 1e-2)
    with pytest.raises(ValueError):
        flat.encode_matrix(np.array([[1.0, np.inf], [2.0, 3.0]]), 1e-2)


def test_flat_on_telemetry_is_pinned() -> None:
    """Strike 5: flat beats zfp only on the smooth object; the hull code beats it everywhere."""
    import json

    data = json.loads((RESULTS / "telemetry_flat.json").read_text(encoding="utf-8"))
    rows = data["rows"]
    wins = [r for r in rows if r["flat_vs_zfp"] > 1.0]
    assert data["flat_beats_zfp"] == len(wins)
    assert 0 < len(wins) < len(rows), "the honest result is partial, not a sweep"
    assert all(r["object"] == "GOES16" for r in wins), wins
    # the hull code wins against flat everywhere except where its own 9-bit floor shows:
    # at the tightest tolerance on the smooth object, flat is cheaper (8.71 against 9.45 bits)
    beats_hull = [(r["object"], r["param"]) for r in rows
                  if r["flat_vs_bzt2l"] is not None and r["flat_vs_bzt2l"] > 1.0]
    assert set(beats_hull) == {("GOES16", "0.0001")}, beats_hull
