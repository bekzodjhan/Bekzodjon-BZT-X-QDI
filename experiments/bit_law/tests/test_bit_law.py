"""WP-2 acceptance tests: the bit law must predict, and its constants must be the format's.

The law is only worth having if it is falsifiable:

1. its constants are the format's own fields (1 side bit, 5 exponent bits, 16/10 header bytes),
   so changing one must break the fit — the test proves the constant is load-bearing;
2. it predicts the measured cost of 261 real rows before the search runs;
3. it predicts the block that the search then picks;
4. it predicts the structural floor (8 bits + header), including the 8.97 the floor test pins;
5. it does **not** predict a universal optimal block — the counter-example is kept as a test.
"""
from __future__ import annotations

import csv
import json
import pathlib

import numpy as np
import pytest

from experiments.bit_law import model
from experiments.bzt_ledger.datasets import objects

ROOT = pathlib.Path(__file__).resolve().parents[3]
RESULTS = ROOT / "experiments" / "bit_law" / "results"
KV_SWEEP = ROOT / "experiments" / "kv_squeeze" / "results" / "sweep.csv"

HULL_GRID = (32, 64, 128, 192, 256, 384, 512, 1024, 2048)
FLAT_GRID = (32, 64, 96, 128, 192, 255)
CHANNELS = (("GOES16", "X"), ("ISS", "X"), ("Moon", "Y"), ("Parker", "VX"),
            ("Voyager1", "X"), ("OMNI2", "V_sw"))


def _x(name: str, channel: str) -> np.ndarray:
    values = objects()[name][channel]
    return values[np.isfinite(values)]


def _rows() -> list[dict]:
    return list(csv.DictReader((RESULTS / "bit_law.csv").open(encoding="utf-8")))


def test_law_constants_are_the_format_fields() -> None:
    assert model.SIDE_BITS == 1
    assert model.EXP_BITS == 5
    assert model.MIN_MANTISSA == 2
    assert model.HULL_HEADER_BITS == 128          # 16 bytes: lo, hi as float64
    assert model.FLAT_HEADER_BITS == 80           # 10 bytes: lo, hi (f4), bits, count
    assert model.FLAT_MAX_BITS == 16
    assert model.FIXED_HEADER_BITS == 368         # 42 + 4 bytes, once per stream


def test_a_wrong_header_constant_breaks_the_fit() -> None:
    """The header term is load-bearing: doubling it moves the prediction by ~1 bit at B=64."""
    rows = [r for r in _rows() if r["codec"] == "flat" and int(r["block"]) == 64]
    x = _x(rows[0]["object"], rows[0]["channel"])
    measured = float(rows[0]["measured_bits"])
    good = model.flat_bits(x, float(rows[0]["tol"]), 64)
    wrong = good + (model.FLAT_HEADER_BITS / 64)
    assert abs(good - measured) < 0.01
    assert abs(wrong - measured) > 0.5


def test_law_predicts_measured_bits() -> None:
    summary = json.loads((RESULTS / "summary.json").read_text(encoding="utf-8"))
    hull = summary["by_codec"]["hull"]
    flat = summary["by_codec"]["flat"]
    assert hull["median_abs_error_bits"] <= 0.5, hull
    assert hull["p90_abs_error_bits"] <= 0.5, hull
    assert flat["median_abs_error_bits"] <= 0.5, flat
    assert flat["max_abs_error_bits"] <= 0.5, flat


def test_law_predicts_the_block_the_search_picks() -> None:
    summary = json.loads((RESULTS / "summary.json").read_text(encoding="utf-8"))
    assert summary["optimal_block"]["rows"] == 36
    assert summary["optimal_block"]["share"] == 1.0, summary["optimal_block"]


def test_law_predicts_the_floor() -> None:
    """Coarse tolerance: the width clamps to 8, so bits -> 8 + 128/B + 368/n."""
    rows = list(csv.DictReader((RESULTS / "floor.csv").open(encoding="utf-8")))
    for row in rows:
        assert abs(float(row["measured_bits"]) - float(row["predicted_bits"])) < 0.02, row
    x = np.sin(np.linspace(0, 20, 512))
    predicted = model.hull_bits(x, 0.3, 512)
    assert abs(predicted - 8.97) < 0.05, predicted   # the number test_hull_floor_is_structural pins
    assert model.hull_width(x, 0.3, 512) == 8


def test_local_optimality_criterion() -> None:
    """Exact criterion: grow B only if the header saving beats the extra width.

    128*(1/B1 - 1/B2) > w(B2) - w(B1). At the block the search picks, going one step up must
    fail that test; otherwise the search would have taken it.
    """
    checked = 0
    holds = 0
    for name, channel in CHANNELS:
        x = _x(name, channel)
        for tol in (1e-2, 1e-3, 1e-4):
            blocks = [b for b in HULL_GRID if b <= x.size]
            best = min(blocks, key=lambda b: model.hull_bits(x, tol, b))
            i = blocks.index(best)
            if i + 1 >= len(blocks):
                continue
            up = blocks[i + 1]
            saving = model.HULL_HEADER_BITS * (1 / best - 1 / up)
            width_growth = model.hull_width(x, tol, up) - model.hull_width(x, tol, best)
            checked += 1
            holds += saving <= width_growth
    assert checked >= 12
    assert holds == checked, (holds, checked)


def test_closed_form_is_indicative_only() -> None:
    """B* = h ln2 / alpha is a continuum approximation; the discrete optimum can sit far away.

    Measured on ISS: alpha = 0.41 gives B* = 218, while the width stays flat out to 2048 and the
    exact law therefore prefers 2048. The counter-example is the point: quote the discrete
    argmin, never the closed form alone.
    """
    grid = (32, 64, 128, 256, 512, 1024, 2048)
    far = 0
    for name, channel in CHANNELS:
        x = _x(name, channel)
        blocks = [b for b in grid if b <= x.size]
        m_values = np.array([model.edge_distance_max(x, b) for b in blocks])
        alpha = float(np.polyfit(np.log2(blocks), np.log2(m_values), 1)[0])
        assert 0.05 < alpha < 1.5, (name, alpha)
        closed = model.HULL_HEADER_BITS * np.log(2) / alpha
        assert blocks[0] <= closed <= blocks[-1] * 4, (name, closed)
        exact = min(blocks, key=lambda b: model.hull_bits(x, 1e-3, b))
        far += abs(np.log2(exact) - np.log2(closed)) > 1.0
    assert far >= 1, "the closed form never disagrees; then the test is not testing anything"


def test_there_is_no_universal_optimal_block() -> None:
    """Counter-example to the plan: alpha spans 0.15..1.02, so B* spans 87..573, not 128."""
    grid = (32, 64, 128, 256, 512, 1024, 2048)
    stars = []
    for name, channel in CHANNELS:
        x = _x(name, channel)
        blocks = [b for b in grid if b <= x.size]
        m_values = np.array([model.edge_distance_max(x, b) for b in blocks])
        alpha = float(np.polyfit(np.log2(blocks), np.log2(m_values), 1)[0])
        stars.append(model.HULL_HEADER_BITS * np.log(2) / alpha)
    assert max(stars) / min(stars) > 3.0, stars
    assert not all(abs(s - 128) < 30 for s in stars), stars


def test_kv_sweep_prefers_128_for_quality_not_for_bits() -> None:
    """The KV 'optimal block 128' is a rate-distortion statement; the bits law says 192.

    At the same tolerance (0.1241) the 192-value block is *smaller* (6.083 vs 6.146 bits) but
    its KL is worse (3.834e-3 vs 3.571e-3). A bits law cannot choose between them.
    """
    rows = list(csv.DictReader(KV_SWEEP.open(encoding="utf-8")))
    clip1 = {(int(r["block"]), round(float(r["tolerance"]), 6)): r
             for r in rows if r["config"].endswith("clip1") and int(r["block"])}
    tol = 0.12409377607517195
    b128, b192 = clip1[(128, round(tol, 6))], clip1[(192, round(tol, 6))]
    assert float(b192["bits_per_value"]) < float(b128["bits_per_value"])
    assert float(b192["kl_mean"]) > float(b128["kl_mean"])
