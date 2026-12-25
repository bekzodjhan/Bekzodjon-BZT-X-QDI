"""Acceptance for the closed loop: the currency wins at equal bits, and one claim is refused."""
from __future__ import annotations

import json
import pathlib

import numpy as np
import pytest

from experiments.closed_loop.run import bits_from_weights

RESULTS = pathlib.Path(__file__).resolve().parents[1] / "results" / "closed_loop.json"


@pytest.fixture(scope="module")
def state() -> dict:
    if not RESULTS.exists():
        pytest.skip("run `python3 -m experiments.closed_loop.run` first")
    return json.loads(RESULTS.read_text(encoding="utf-8"))


def test_relative_storage_beats_amax_at_the_same_bits(state: dict) -> None:
    s = state["stores"]
    assert s["rel 8"]["mean_bits"] == pytest.approx(s["int8"]["mean_bits"])
    assert s["rel 8"]["row_kl_mean"] * 10 < s["int8"]["row_kl_mean"]


def test_amax_flips_the_most_tokens(state: dict) -> None:
    s = state["stores"]
    assert s["int8"]["top1_agree"] < s["rel 8"]["top1_agree"]
    assert s["int8"]["loss_delta"] > 0.0


def test_twelve_bits_of_the_bound_is_the_most_accurate(state: dict) -> None:
    s = state["stores"]
    assert s["bound @ 12"]["row_kl_mean"] == min(v["row_kl_mean"] for v in s.values())
    assert s["bound @ 12"]["top1_agree"] == 1.0


def test_the_channel_allocation_is_refused(state: dict) -> None:
    """Negative result, kept: the Fisher-weighted channel allocation at 8 bits does NOT beat
    uniform relative 8 on this model. The row-level allocation (WP-13) is where the bound pays."""
    s = state["stores"]
    assert s["bound @ 8"]["row_kl_mean"] > s["rel 8"]["row_kl_mean"]
    assert s["bound @ 8"]["top1_agree"] <= s["rel 8"]["top1_agree"]


def test_the_budget_is_respected() -> None:
    w = np.array([[1e-3, 1.0, 1e3, 1e6]])
    for budget in (6, 8, 12):
        bits = bits_from_weights(w, budget)
        assert abs(bits.mean() - budget) < 1.0 / w.size


def test_bits_follow_the_fisher_weight() -> None:
    w = np.array([[1e-6, 1e-3, 1.0, 1e3]])
    bits = bits_from_weights(w, 8)
    assert np.all(np.diff(bits[0]) >= 0)
