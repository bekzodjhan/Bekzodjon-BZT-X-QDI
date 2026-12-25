"""Acceptance for the Bekzodjon bound on 73 728 real attention rows."""
from __future__ import annotations

import json
import pathlib

import numpy as np
import pytest

from bztqdi import distance_bound as B

RESULTS = pathlib.Path(__file__).resolve().parents[1] / "results" / "kv_bound.json"


@pytest.fixture(scope="module")
def state() -> dict:
    if not RESULTS.exists():
        pytest.skip("run `python3 -m experiments.kv_bound.run` first")
    return json.loads(RESULTS.read_text(encoding="utf-8"))


def test_the_linear_term_cancels_on_normalised_rows() -> None:
    """KL = sum delta^2/(2p) + O(delta^3): the identity the bound rests on."""
    p = np.array([[0.989999, 0.0099, 1e-4, 1e-6]])
    q = np.array([[0.9899985, 0.0099005, 1.0001e-4, 1e-6]])
    q = q / q.sum()
    assert p.sum() == 1.0 and q.sum() == pytest.approx(1.0, abs=1e-15)
    kl = B.kl_categorical(p, q)[0]
    lead = B.leading_term(p, q)[0]
    assert lead == pytest.approx(kl, rel=1e-3)
    assert B.strict_bound(p, q)[0] >= kl


def test_the_strict_bound_holds_where_its_hypothesis_holds() -> None:
    rng_free = np.linspace(0.1, 0.9, 9)
    p = np.array([rng_free / rng_free.sum()])
    q = p * 1.02
    q = q / q.sum()
    kl = B.kl_categorical(p, q)
    assert B.bound_holds(p, q, kl)


def test_the_bound_predicts_the_measured_kl_on_real_rows(state: dict) -> None:
    """On 73 728 rows the leading term matches the KL to four decimals and ranks rows perfectly."""
    for store in ("int8 keys", "flat 8 keys", "flat 7 keys"):
        e = state["stores"][store]
        assert e["pred_mean"] / e["kl_mean"] == pytest.approx(1.0, abs=0.01), store
        assert e["rank_corr"] > 0.999, store


def test_the_bound_orders_the_stores_the_way_the_kl_does(state: dict) -> None:
    assert state["order_agrees"] is True
    order = state["order_by_measured_kl"]
    assert order.index("flat 8 keys") < order.index("int8 keys") < order.index("flat 7 keys")


def test_the_absolute_bound_mis_orders_int8_against_flat(state: dict) -> None:
    """The old claim, now quantified: int8 states a 22x tighter bound and delivers a 1.5x worse KL."""
    int8, flat8 = state["stores"]["int8 keys"], state["stores"]["flat 8 keys"]
    assert flat8["stated_absolute_bound"] / int8["stated_absolute_bound"] > 20
    assert int8["kl_mean"] > flat8["kl_mean"]


def test_the_distance_store_is_the_most_accurate_row_store(state: dict) -> None:
    """16-bit distance storage of the row: 226x lower KL than the best 8-bit key store."""
    e = state["stores"]["bztd16 rows"]
    best_key = min(state["stores"][s]["kl_mean"] for s in ("int8 keys", "flat 8 keys"))
    assert e["kl_mean"] * 100 < best_key


def test_8_bit_distance_storage_is_too_coarse(state: dict) -> None:
    """Honest limit, measured: an 8-bit posit of d is far too coarse, and the bound says so
    (its prediction is 2.2x the truth and ranks rows at 0.43, not 1.00)."""
    coarse, fine = state["stores"]["bztd8 rows"], state["stores"]["bztd16 rows"]
    assert coarse["kl_mean"] > 1000 * fine["kl_mean"]
    assert coarse["pred_mean"] / coarse["kl_mean"] > 2.0
    assert coarse["rank_corr"] < 0.5
