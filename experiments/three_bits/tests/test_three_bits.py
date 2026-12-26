"""Acceptance for the floor: perplexity is blind, top-1 is not, and amax breaks both."""
from __future__ import annotations

import json
import pathlib

import pytest

RESULTS = pathlib.Path(__file__).resolve().parents[1] / "results" / "three_bits.json"


@pytest.fixture(scope="module")
def state() -> dict:
    if not RESULTS.exists():
        pytest.skip("run `python3 -m experiments.three_bits.run` first")
    return json.loads(RESULTS.read_text(encoding="utf-8"))


def test_amax_breaks_perplexity_at_two_bits(state: dict) -> None:
    assert state["budgets"]["2"]["amax"]["perplexity_ratio"] > 50.0
    assert state["budgets"]["2"]["amax"]["top1_agree"] < 0.1


def test_amax_degrades_monotonically(state: dict) -> None:
    r3 = state["budgets"]["3"]["amax"]["perplexity_ratio"]
    r2 = state["budgets"]["2"]["amax"]["perplexity_ratio"]
    assert 1.0 < r3 < r2


def test_relative_storage_holds_perplexity_at_two_bits(state: dict) -> None:
    """2 bits per key element and the next-token distribution is within noise of the baseline."""
    e = state["budgets"]["2"]["rel"]
    assert 0.98 < e["perplexity_ratio"] < 1.02
    assert e["top1_agree"] > 0.9


def test_perplexity_is_blind_while_top1_moves(state: dict) -> None:
    """The point of the strike: at 2 bits rel loses 6 % of top-1 and none of its perplexity."""
    e = state["budgets"]["2"]["rel"]
    assert e["top1_agree"] < 0.95
    assert abs(e["perplexity_ratio"] - 1.0) < 0.02
    a = state["budgets"]["2"]["amax"]
    assert a["perplexity_ratio"] > 50.0


def test_the_allocation_still_pays_at_two_bits(state: dict) -> None:
    a, r = state["budgets"]["2"]["alloc"], state["budgets"]["2"]["rel"]
    assert a["top1_agree"] > r["top1_agree"]


def test_the_allocation_has_room_below_eight_bits(state: dict) -> None:
    for budget in ("3", "2"):
        assert state["budgets"][budget]["alloc"]["bit_counts"] > 1
