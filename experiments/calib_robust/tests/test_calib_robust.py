"""Acceptance: the allocation is not a fit -- it transfers, and the held-out half gains most."""
from __future__ import annotations

import json
import pathlib

import pytest

RESULTS = pathlib.Path(__file__).resolve().parents[1] / "results" / "calib_robust.json"


@pytest.fixture(scope="module")
def state() -> dict:
    if not RESULTS.exists():
        pytest.skip("run `python3 -m experiments.calib_robust.run` first")
    return json.loads(RESULTS.read_text(encoding="utf-8"))


def test_the_allocation_beats_uniform_everywhere(state: dict) -> None:
    for name, e in state["tests"].items():
        assert e["alloc"]["top1_agree"] >= e["rel"]["top1_agree"], name


def test_the_held_out_half_gains_the_most(state: dict) -> None:
    """Calibration is the first half; the second half must benefit, or this is a fit."""
    for name, e in state["tests"].items():
        assert e["alloc"]["top1_agree_second_half"] >= e["rel"]["top1_agree_second_half"], name
    self_case = state["tests"]["self (half 1 -> half 2)"]
    assert self_case["alloc"]["top1_agree_second_half"] > self_case["rel"]["top1_agree_second_half"] + 0.01


def test_the_allocation_transfers_to_a_different_text(state: dict) -> None:
    """Weights calibrated on ALICE_LONG still help on ALICE, and the other way round."""
    a = state["tests"]["cross (long -> alice)"]
    b = state["tests"]["cross (alice -> long)"]
    assert a["alloc"]["top1_agree"] > a["rel"]["top1_agree"]
    assert b["alloc"]["top1_agree"] > b["rel"]["top1_agree"]
    assert b["alloc"]["top1_agree_second_half"] > b["rel"]["top1_agree_second_half"] + 0.01


def test_the_loss_is_a_wash_and_that_is_said_out_loud(state: dict) -> None:
    """The gain is in top-1, not in the loss: every loss delta is under 0.005."""
    for name, e in state["tests"].items():
        assert abs(e["alloc"]["loss"] - e["rel"]["loss"]) < 0.005, name


def test_both_texts_are_measured(state: dict) -> None:
    assert state["texts"]["long"] == 512
    assert state["texts"]["alice"] > 512
