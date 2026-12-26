"""Acceptance for the low-budget sweep: the currency holds, and the allocation finally pays."""
from __future__ import annotations

import json
import pathlib

import pytest

RESULTS = pathlib.Path(__file__).resolve().parents[1] / "results" / "low_budget.json"


@pytest.fixture(scope="module")
def state() -> dict:
    if not RESULTS.exists():
        pytest.skip("run `python3 -m experiments.low_budget.run` first")
    return json.loads(RESULTS.read_text(encoding="utf-8"))


def test_amax_collapses_at_four_bits(state: dict) -> None:
    e = state["budgets"]["4"]["amax"]
    assert e["loss_delta"] > 0.2
    assert e["top1_agree"] < 0.8


def test_relative_storage_degrades_gracefully(state: dict) -> None:
    e = state["budgets"]["4"]["rel"]
    assert abs(e["loss_delta"]) < 0.01
    assert e["top1_agree"] > 0.95


def test_the_allocation_pays_at_four_bits(state: dict) -> None:
    """Same average budget, nearly half the top-1 flips: 1.17 % against 2.15 %."""
    a, r = state["budgets"]["4"]["alloc"], state["budgets"]["4"]["rel"]
    assert a["top1_agree"] > r["top1_agree"]
    assert (1 - a["top1_agree"]) * 1.5 < (1 - r["top1_agree"])


def test_the_allocation_has_nothing_to_do_at_eight_bits(state: dict) -> None:
    """The span is 3.96 bits, so at 8 bits the allocation barely moves and lands on rel."""
    a, r = state["budgets"]["8"]["alloc"], state["budgets"]["8"]["rel"]
    assert a["top1_agree"] == r["top1_agree"]
    assert abs(a["row_kl_mean"] / r["row_kl_mean"] - 1.0) < 0.15


def test_the_allocation_always_has_room_to_move(state: dict) -> None:
    for budget in ("8", "6", "4"):
        assert state["budgets"][budget]["alloc"]["unique_bit_counts"] > 1


def test_amax_degrades_monotonically(state: dict) -> None:
    d8 = state["budgets"]["8"]["amax"]["loss_delta"]
    d6 = state["budgets"]["6"]["amax"]["loss_delta"]
    d4 = state["budgets"]["4"]["amax"]["loss_delta"]
    assert d8 < d6 < d4


def test_six_bits_is_where_the_gap_opens(state: dict) -> None:
    """At 6 bits the allocation halves the loss delta of the relative store."""
    a, r = state["budgets"]["6"]["alloc"], state["budgets"]["6"]["rel"]
    assert a["loss_delta"] < r["loss_delta"] / 2


def test_four_bits_with_the_bound_beats_eight_bits_amax(state: dict) -> None:
    """The headline: half the memory and a better output.

    4 bits + the bound: top-1 0.9883, loss 3.1570. 8 bits + amax: top-1 0.9844, loss 3.1588.
    """
    four, eight = state["budgets"]["4"]["alloc"], state["budgets"]["8"]["amax"]
    assert four["top1_agree"] > eight["top1_agree"]
    assert four["loss"] < eight["loss"]
    # and the proxy disagrees with the end metric: the 4-bit store has the *worse* row-KL
    assert four["row_kl_mean"] > eight["row_kl_mean"]
