"""Acceptance: the margin weight is derived, moves a lot, and is worse. Thread closed."""
from __future__ import annotations

import json
import pathlib

import pytest

RESULTS = pathlib.Path(__file__).resolve().parents[1] / "results" / "margin_weight.json"


@pytest.fixture(scope="module")
def state() -> dict:
    if not RESULTS.exists():
        pytest.skip("run `python3 -m experiments.margin_weight.run` first")
    return json.loads(RESULTS.read_text(encoding="utf-8"))


def test_the_margin_weight_has_a_large_span(state: dict) -> None:
    """23.8 bits of room: this is not a no-op, it is a decision that can be wrong."""
    assert state["margin_span_bits"] > 10.0
    assert state["margin_span_bits"] > state["variance_span_bits"]


def test_the_margin_weight_is_worse_than_uniform(state: dict) -> None:
    s = state["stores"]
    assert s["margin"]["top1_agree"] < s["rel"]["top1_agree"]
    assert s["margin"]["perplexity_ratio"] > s["rel"]["perplexity_ratio"]


def test_the_variance_weight_is_at_least_neutral(state: dict) -> None:
    s = state["stores"]
    assert s["var"]["top1_agree"] >= s["rel"]["top1_agree"]


def test_relative_storage_holds_perplexity_here_too(state: dict) -> None:
    assert 0.99 < state["stores"]["rel"]["perplexity_ratio"] < 1.01
