"""Acceptance for the span rule: necessary, not sufficient."""
from __future__ import annotations

import json
import pathlib

import pytest

RESULTS = pathlib.Path(__file__).resolve().parents[1] / "results" / "span_rule.json"


@pytest.fixture(scope="module")
def state() -> dict:
    if not RESULTS.exists():
        pytest.skip("run `python3 -m experiments.span_rule.run` first")
    return json.loads(RESULTS.read_text(encoding="utf-8"))


def test_the_channel_targets_do_move(state: dict) -> None:
    """Span > 1 bit on keys, values and c_fc: none of them collapses to a single bit count."""
    for name in ("keys", "values", "c_fc"):
        e = state["targets"][name]
        assert e["weight_span_bits"] > 1.0, name
        assert e["unique_bit_counts"] > 1, name
        assert e["actually_no_op"] is False, name


def test_room_is_not_a_gain(state: dict) -> None:
    """The key allocation has 3.96 bits of room and still loses: the span gates movement only."""
    e = state["targets"]["keys"]
    assert e["weight_span_bits"] > 1.0
    assert e["gain"] < 0.0


def test_values_gain_on_loss_and_lose_on_top1(state: dict) -> None:
    e = state["targets"]["values"]
    assert e["gain"] > 0.0
    assert e["top1_allocated"] < e["top1_uniform"]


def test_the_mlp_allocation_is_negligible(state: dict) -> None:
    e = state["targets"]["c_fc"]
    assert abs(e["gain"]) < 1e-5


def test_every_target_is_within_a_hair_of_the_baseline(state: dict) -> None:
    """At 8-bit relative storage the model is already lossless to 5 digits, which is why no
    allocation can win much here -- the row-level KL of WP-13 is where the difference lives."""
    base = state["baseline_loss"]
    for e in state["targets"].values():
        assert abs(e["loss_allocated"] - base) / base < 1e-3


def test_the_row_span_is_the_wide_one(state: dict) -> None:
    assert state["row_target"]["weight_span_bits_p50"] > 10.0
