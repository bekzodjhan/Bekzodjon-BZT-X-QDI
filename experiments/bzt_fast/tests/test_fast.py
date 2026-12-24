"""The vectorised path must be the same codec, only faster."""
from __future__ import annotations

import csv
import json
import pathlib

import numpy as np
import pytest

from bztqdi import container, fast2l, twolayer
from experiments.bzt_ledger.datasets import objects
from experiments.bzt_fast.run import identity

HERE = pathlib.Path(__file__).resolve().parents[1]
RESULTS = HERE / "results"


@pytest.fixture(scope="module")
def objs():
    return objects()


def test_varints_round_trip() -> None:
    rng = np.random.default_rng(0) if False else None
    a = np.array([0, 1, 127, 128, 300, 16383, 16384, 2 ** 21 - 1, 2 ** 28 - 1], dtype=np.int64)
    assert np.array_equal(fast2l.unpack_varints(fast2l.pack_varints(a), a.size), a)


def test_encode_best_is_byte_identical_on_every_channel(objs) -> None:
    """The whole point: the fast path changes speed, never bytes."""
    gap = identity(objs)
    assert gap["byte_mismatches"] == 0, gap
    assert gap["decoded_max_abs_gap"] == 0.0, gap
    assert gap["configurations"] >= 100, gap


def test_fast_decode_matches_reference(objs) -> None:
    x = objs["ISS"]["X"]
    blob, _ = twolayer.encode_best(x, 1e-3)
    a, ma = twolayer.decode(blob)
    b, mb = fast2l.decode(blob)
    assert np.array_equal(a, b)
    assert ma["bits"] == mb["bits"]
    assert ma["residual_count"] == mb["residual_count"]


def test_fast_decode_rejects_a_corrupt_stream(objs) -> None:
    blob, _ = twolayer.encode_best(objs["ISS"]["X"], 1e-3)
    bad = bytearray(blob)
    bad[-1] ^= 0xFF
    with pytest.raises(ValueError):
        fast2l.decode(bytes(bad))


def test_container_fast_mode_still_honours_the_bound(objs) -> None:
    obj = objs["ISS"]
    blob = container.encode_object(obj, 1e-3, fast=True)
    rec, meta = container.decode_object(blob)
    for name, x in obj.items():
        span = float(np.ptp(x)) or 1.0
        assert float(np.max(np.abs(rec[name] - x))) <= 1e-3 * span * 1.0000001, name


def test_speed_table_is_pinned() -> None:
    rows = list(csv.DictReader((RESULTS / "speed_fast.csv").open(encoding="utf-8")))
    costs = json.loads((RESULTS / "cost_fast.json").read_text(encoding="utf-8"))
    fast = [float(r["fast_encode_mb_s"]) for r in rows]
    slow = [float(r["ref_encode_mb_s"]) for r in rows]
    delta = [float(r["bytes_delta_percent"]) for r in rows]
    # the claim in the report: at least 10x faster, the break-even is crossed, and the
    # size penalty of raw-size scoring stays under 10 %
    assert min(fast) / max(slow) >= 10.0, (fast, slow)
    assert np.median(fast) > 10.0 * costs["breakeven_mb_s"], costs["breakeven_mb_s"]
    assert max(delta) <= 10.0, delta
    assert min(delta) >= 0.0, delta                       # faster never means smaller


def test_cost_claim_is_pinned() -> None:
    costs = json.loads((RESULTS / "cost_fast.json").read_text(encoding="utf-8"))
    w = costs["workloads"][1]                              # the 12-satellite constellation
    assert w["results"]["bzt_fast"]["total_usd"] < w["results"]["zfp"]["total_usd"], w
    assert w["saving_vs_zfp_percent"] >= 40.0, w             # reported 45.9 %
    assert w["saving_vs_float64_percent"] >= 90.0, w         # reported 91.1 %
