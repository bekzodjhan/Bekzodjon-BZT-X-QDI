"""Acceptance for the closed loop: the currency wins at equal bits, and the span decides the rest."""
from __future__ import annotations

import json
import pathlib

import numpy as np
import pytest

from experiments.closed_loop.run import bits_from_weights

RESULTS = pathlib.Path(__file__).resolve().parents[1] / "results"


@pytest.fixture(scope="module")
def state() -> dict:
    f = RESULTS / "closed_loop.json"
    if not f.exists():
        pytest.skip("run `python3 -m experiments.closed_loop.run` first")
    return json.loads(f.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def spans() -> dict:
    f = RESULTS / "spans.json"
    if not f.exists():
        pytest.skip("run `python3 -m experiments.closed_loop.spans` first")
    return json.loads(f.read_text(encoding="utf-8"))


def test_relative_storage_beats_amax_at_the_same_bits(state: dict) -> None:
    s = state["stores"]
    assert s["rel 8"]["mean_bits"] == pytest.approx(s["int8"]["mean_bits"])
    assert s["rel 8"]["row_kl_mean"] * 10 < s["int8"]["row_kl_mean"]


def test_amax_flips_the_most_tokens(state: dict) -> None:
    s = state["stores"]
    assert s["int8"]["top1_agree"] < s["rel 8"]["top1_agree"]
    assert s["int8"]["loss_delta"] > 0.0


def test_twelve_bits_is_the_most_accurate(state: dict) -> None:
    s = state["stores"]
    assert s["fisher @ 12"]["row_kl_mean"] == min(v["row_kl_mean"] for v in s.values())
    assert s["fisher @ 12"]["top1_agree"] == 1.0


def test_the_channel_allocation_is_a_no_op(state: dict, spans: dict) -> None:
    """The corrected weights span 0.68 bits, so integer bits cannot move: every channel gets 8 and
    the result is bit-identical to uniform relative 8. The earlier 'loss' was a slice bug."""
    s = state["stores"]
    assert s["fisher @ 8"]["row_kl_mean"] == pytest.approx(s["rel 8"]["row_kl_mean"], rel=1e-12)
    assert s["var @ 8"]["row_kl_mean"] == pytest.approx(s["rel 8"]["row_kl_mean"], rel=1e-12)
    assert spans["channel_bits_unique"] == 1


def test_the_span_decides_whether_an_allocation_can_help(spans: dict) -> None:
    """Channel weights span < 1 bit (no room); row weights span > 6 bits (room, and WP-13 shows
    the 99x). This is the structural reason the bound pays on the row and not on the channel."""
    assert spans["channel_weight_span_bits"] < 1.0
    assert spans["row_weight_span_bits_p50"] > 6.0


def test_the_budget_is_respected() -> None:
    w = np.array([[1e-3, 1.0, 1e3, 1e6]])
    for budget in (6, 8, 12):
        bits = bits_from_weights(w, budget)
        assert abs(bits.mean() - budget) < 1.0 / w.size


def test_bits_follow_the_weight() -> None:
    w = np.array([[1e-6, 1e-3, 1.0, 1e3]])
    bits = bits_from_weights(w, 8)
    assert np.all(np.diff(bits[0]) >= 0)
