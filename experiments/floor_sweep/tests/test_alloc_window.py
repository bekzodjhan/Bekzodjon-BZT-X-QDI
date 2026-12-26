"""Acceptance: the token allocation has a *window*, and no cap widens it.

WP-21 (floor at 2) and WP-22 (spread cap 1 and 2) both answer the same question: is the 4-bit win a
range or a point? It is a point, and the tests pin all three of its edges.
"""
from __future__ import annotations

import json
import pathlib

import pytest

R = pathlib.Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def floor_sweep() -> dict:
    f = R / "floor_sweep" / "results" / "floor_sweep.json"
    if not f.exists():
        pytest.skip("run `python3 -m experiments.floor_sweep.run` first")
    return json.loads(f.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def spread_cap() -> dict:
    f = R / "spread_cap" / "results" / "spread_cap.json"
    if not f.exists():
        pytest.skip("run `python3 -m experiments.spread_cap.run` first")
    return json.loads(f.read_text(encoding="utf-8"))


def test_the_window_is_four_bits(floor_sweep: dict, spread_cap: dict) -> None:
    b = floor_sweep["budgets"]
    assert b["4"]["stores"]["token"]["top1_agree"] > b["4"]["stores"]["rel"]["top1_agree"]
    assert b["6"]["stores"]["token"]["top1_agree"] < b["6"]["stores"]["rel"]["top1_agree"]
    assert b["3"]["stores"]["token"]["top1_agree"] < b["3"]["stores"]["rel"]["top1_agree"]


def test_at_six_bits_uniform_is_already_nearly_perfect(floor_sweep: dict) -> None:
    """0.9955 uniform: there is nothing to allocate, and any spread costs."""
    assert floor_sweep["budgets"]["6"]["stores"]["rel"]["top1_agree"] > 0.99


def test_a_cap_keeps_the_four_bit_win(spread_cap: dict) -> None:
    cap2 = spread_cap["budgets"]["4"]["cap 2"]
    assert cap2["top1_agree"] >= 0.985
    assert cap2["bits_min"] == 2 and cap2["bits_max"] == 6


def test_a_cap_does_not_save_six_bits(spread_cap: dict, floor_sweep: dict) -> None:
    rel6 = floor_sweep["budgets"]["6"]["stores"]["rel"]["top1_agree"]
    for cap in ("cap 1", "cap 2"):
        assert spread_cap["budgets"]["6"][cap]["top1_agree"] < rel6, cap


def test_perplexity_never_moves(floor_sweep: dict, spread_cap: dict) -> None:
    for b in floor_sweep["budgets"].values():
        assert abs(b["stores"]["token"]["perplexity_ratio"] - 1.0) < 0.02
    for b in spread_cap["budgets"].values():
        for cap in ("cap 1", "cap 2"):
            assert abs(b[cap]["perplexity_ratio"] - 1.0) < 0.02
