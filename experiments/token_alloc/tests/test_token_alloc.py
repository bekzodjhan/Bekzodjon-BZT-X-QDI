"""Acceptance for the per-token allocation: the first allocation that wins on both sequences."""
from __future__ import annotations

import json
import pathlib

import pytest

R = pathlib.Path(__file__).resolve().parents[1] / "results"


@pytest.fixture(scope="module")
def alice() -> dict:
    f = R / "token_alloc.json"
    if not f.exists():
        pytest.skip("run `python3 -m experiments.token_alloc.run` first")
    return json.loads(f.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def long_() -> dict:
    f = R / "verify_long.json"
    if not f.exists():
        pytest.skip("run `python3 -m experiments.token_alloc.verify_long` first")
    return json.loads(f.read_text(encoding="utf-8"))


def test_the_token_weight_has_room(alice: dict) -> None:
    assert alice["token_span_bits"] > 10.0


def test_it_wins_at_four_bits_on_alice(alice: dict) -> None:
    """Flips 2.56 % -> 1.06 %: 2.4x fewer."""
    a, r = alice["budgets"]["4"]["stores"]["token"], alice["budgets"]["4"]["stores"]["rel"]
    assert a["top1_agree"] > r["top1_agree"]
    assert (1 - a["top1_agree"]) * 2 < (1 - r["top1_agree"])


def test_it_wins_at_four_bits_on_the_second_sequence(long_: dict) -> None:
    a, r = long_["stores"]["token"], long_["stores"]["rel"]
    assert a["top1_agree"] > r["top1_agree"]


def test_it_loses_at_two_bits(alice: dict) -> None:
    """Refusal: with a 2-bit budget the floor of 1 bit starves tokens and the win reverses."""
    a, r = alice["budgets"]["2"]["stores"]["token"], alice["budgets"]["2"]["stores"]["rel"]
    assert a["top1_agree"] < r["top1_agree"]


def test_perplexity_is_untouched_at_four_bits(alice: dict, long_: dict) -> None:
    for st in (alice["budgets"]["4"]["stores"], long_["stores"]):
        assert 0.99 < st["token"]["perplexity_ratio"] < 1.01


def test_the_sink_prediction_was_wrong(alice: dict) -> None:
    """Recorded refusal: the weight gives the attention sink the *most* bits (7.6), not the fewest.
    The algorithm wins anyway, so the mechanism story needs revising, not the result."""
    b4 = alice["budgets"]["4"]
    assert b4["bits_at_sink"] > b4["bits_at_lowest_weight"]
    assert b4["bits_at_sink"] > 4.0
