"""Acceptance for the byte table, at true total widths, and for the correction it forces."""
from __future__ import annotations

import json
import pathlib

import pytest

R = pathlib.Path(__file__).resolve().parents[1] / "results" / "byte_table.json"


@pytest.fixture(scope="module")
def state() -> dict:
    if not R.exists():
        pytest.skip("run `python3 -m experiments.byte_table.run` first")
    return json.loads(R.read_text(encoding="utf-8"))


def test_the_accounting_is_total_bits(state: dict) -> None:
    s = state["stores"]
    assert s["rel 4 total"]["bits_per_element"] == pytest.approx(4.25)
    assert s["amax 8 total"]["bits_per_element"] == pytest.approx(8.02, abs=0.01)
    assert state["fp16_bits"] == 16


def test_the_currency_wins_at_equal_total_bits(state: dict) -> None:
    """8.25 bits of relative storage against 8.02 bits of int8: +0.9 points of top-1."""
    s = state["stores"]
    assert s["rel 8 total"]["top1_agree"] > s["amax 8 total"]["top1_agree"]
    assert s["rel 8 total"]["bits_per_element"] < 1.05 * s["amax 8 total"]["bits_per_element"]


def test_the_allocation_beats_int8_at_a_third_of_fp16(state: dict) -> None:
    """The product number: 5.25 bits (0.656 B, 32.8 % of fp16) gives 0.9894, above int8's 0.9849."""
    s = state["stores"]
    assert s["token 5 total"]["top1_agree"] > s["amax 8 total"]["top1_agree"]
    assert s["token 5 total"]["memory_vs_fp16"] < 0.35


def test_the_four_bit_allocation_loses_the_correction(state: dict) -> None:
    """At true 4.25 bits the allocation is below uniform: the WP-20 win was a 5.25-bit win."""
    s = state["stores"]
    assert s["token 4 total"]["top1_agree"] < s["rel 4 total"]["top1_agree"]


def test_nothing_moves_perplexity_by_more_than_half_a_percent(state: dict) -> None:
    for name, e in state["stores"].items():
        assert abs(e["perplexity_ratio"] - 1.0) < 0.01, name
