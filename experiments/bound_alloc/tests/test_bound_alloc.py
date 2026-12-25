"""Acceptance for the bound-driven allocation: the tail earns the bits, and the budget buys KL."""
from __future__ import annotations

import json
import pathlib

import numpy as np
import pytest

from bztqdi import bound_alloc as A
from bztqdi import distance_bound as B

RESULTS = pathlib.Path(__file__).resolve().parents[1] / "results" / "bound_alloc.json"


@pytest.fixture(scope="module")
def state() -> dict:
    if not RESULTS.exists():
        pytest.skip("run `python3 -m experiments.bound_alloc.run` first")
    return json.loads(RESULTS.read_text(encoding="utf-8"))


def test_bits_follow_the_mass_not_the_value() -> None:
    """c_i = d^2/(2p) rises as p falls, so the smallest probability earns the most bits."""
    p = np.array([[0.9, 0.05, 0.04, 0.009, 1e-3, 1e-4, 1e-5]])
    bits = A.optimal_bits(p, 8.0)
    assert bits[0, 0] < bits[0, -1]
    assert np.all(np.diff(bits[0]) >= 0)


def test_the_budget_is_respected() -> None:
    p = np.array([[0.6, 0.3, 0.09, 0.01]])
    for budget in (6, 8, 12):
        bits = A.optimal_bits(p, budget)
        assert abs(bits.mean() - budget) < 1.0 / p.size


def test_the_store_keeps_the_promised_relative_precision() -> None:
    d = np.array([[0.5, 0.1, 1e-3, 1e-9]])
    for b in (6, 10, 16):
        d_hat = A.store_relative(d, np.full(d.shape, b))
        rel = np.abs(d_hat - d) / d
        assert np.all(rel <= 2.0 ** -(b - 1) + 1e-15)


def test_bound_allocation_beats_uniform_at_the_same_budget(state: dict) -> None:
    a = state["allocations"]
    assert a["bound @ 8"]["mean_bits"] == pytest.approx(a["uniform 8"]["mean_bits"], abs=0.01)
    assert a["bound @ 8"]["kl_mean"] * 50 < a["uniform 8"]["kl_mean"]


def test_the_amax_heuristic_buys_nothing(state: dict) -> None:
    """Head protect spends 16 bits on the top 1 % and lands on top of uniform 8."""
    a = state["allocations"]
    assert a["head protect"]["kl_mean"] == pytest.approx(a["uniform 8"]["kl_mean"], rel=0.05)
    assert a["bound @ 8"]["kl_mean"] * 50 < a["head protect"]["kl_mean"]


def test_twelve_bits_of_the_bound_beat_sixteen_bits_uniform(state: dict) -> None:
    a = state["allocations"]
    assert a["bound @ 12"]["mean_bits"] < a["uniform 16"]["mean_bits"]
    assert a["bound @ 12"]["kl_mean"] * 10 < a["uniform 16"]["kl_mean"]


def test_the_head_gets_fewer_bits_than_the_tail(state: dict) -> None:
    e = state["allocations"]["bound @ 8"]
    assert e["bits_at_max_p"] < e["bits_at_tail"]


def test_the_bound_ranks_the_top_three_correctly(state: dict) -> None:
    assert state["order_by_kl"][:3] == state["order_by_pred"][:3]
    assert state["order_by_kl"][0] == "bound @ 12"


def test_the_floor_is_applied_identically() -> None:
    """A positive mass stored as zero makes the KL infinite; the common floor is what keeps the
    comparison finite, and it is the same number for every allocation."""
    p = np.array([[0.999999, 1e-6]])
    q = A.round_trip_row(p, A.uniform_bits(p, 8), floor=1e-12)
    assert np.all(q > 0)
    assert np.isfinite(B.kl_categorical(p, q)).all()
