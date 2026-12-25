"""The measured allocator result, pinned as measured — including the part where it lost.

These assertions are the source of truth for `docs/ALLOCATOR.md`. If a future change to the
codec or the model moves these numbers, this file fails and the report must be rewritten, which
is the point.
"""
from __future__ import annotations

import json
import pathlib

import pytest

RESULTS = pathlib.Path(__file__).resolve().parents[1] / "results" / "allocator.json"


@pytest.fixture(scope="module")
def run() -> dict:
    if not RESULTS.exists():
        pytest.skip("run `python3 -m experiments.allocator.run` first")
    return json.loads(RESULTS.read_text(encoding="utf-8"))


def test_every_selective_plan_beats_uniform_five_bits_by_far(run: dict) -> None:
    assert run["uniform5_kl"] > 2.0 * run["measured"]["dp"]
    assert run["uniform5_kl"] > 2.0 * run["measured"]["waterfill"]


def test_the_three_selective_plans_are_within_five_percent(run: dict) -> None:
    plans = [run["measured"][name] for name in ("dp", "waterfill", "naive")]
    assert max(plans) / min(plans) < 1.05, plans


def test_the_dp_plan_lost_to_the_simple_rule_and_that_is_recorded(run: dict) -> None:
    """The first-order model predicted the DP would win; it measured 4 % worse. Keep it visible."""
    assert run["measured"]["waterfill"] < run["measured"]["dp"]
    assert run["predicted"]["dp"] < run["predicted"]["waterfill"]


def test_the_first_order_prediction_is_accurate_to_five_percent_for_sparse_plans(run: dict) -> None:
    """A plan that moves one bit in 12-14 of 24 groups is predicted to 1.6-3.5 %."""
    for name in ("dp", "waterfill", "naive"):
        assert abs(run["prediction_error_" + name]) < 0.05, (name, run["prediction_error_" + name])


def test_the_additive_model_degrades_when_every_group_moves(run: dict) -> None:
    """Uniform plans move all 24 groups at once, and that is where kappa bites: 7-11 % error."""
    sparse = max(abs(run["prediction_error_" + n]) for n in ("dp", "waterfill", "naive"))
    dense = min(abs(run["prediction_error_" + n]) for n in ("uniform6", "uniform5"))
    assert dense > 0.05 and dense > 2.0 * sparse, (sparse, dense)


def test_the_dp_plan_is_a_two_sided_move(run: dict) -> None:
    dp = run["plans"]["dp"]
    waterfill = run["plans"]["waterfill"]
    assert sorted(dp.values()).count(7) == 1
    assert sorted(dp.values()).count(5) == 13
    assert dp != waterfill
    assert sum(dp.values()) == sum(waterfill.values()) == run["budget"]


def test_the_budget_curve_is_steep_between_132_and_120(run: dict) -> None:
    """Going from 144 to 120 bits multiplies KL by more than three: the budget dominates."""
    assert run["uniform5_kl"] / run["measured"]["uniform6"] > 3.0


def test_the_report_quotes_the_measured_numbers(run: dict) -> None:
    """docs/ALLOCATOR.md must not drift from results/allocator.json."""
    import re

    doc = pathlib.Path(__file__).resolve().parents[3] / "docs" / "ALLOCATOR.md"
    text = doc.read_text(encoding="utf-8")
    numbers = [float(x) for x in re.findall(r"-?\d+\.?\d*(?:[eE][+-]?\d+)?", text)]
    for name in ("dp", "waterfill", "naive", "uniform6", "uniform5"):
        value = run["measured"][name]
        assert any(abs(n - value) <= 0.02 * abs(value) for n in numbers), (name, value)
    for name in ("excess_dp", "excess_waterfill", "excess_naive", "cost_spread", "cost_median"):
        value = run[name]
        assert any(abs(n - value) <= 0.02 * abs(value) for n in numbers), (name, value)
