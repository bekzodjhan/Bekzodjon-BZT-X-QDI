"""Acceptance: the span gate never fires on this model — a dead end, recorded."""
from __future__ import annotations

import json
import pathlib

import pytest

R = pathlib.Path(__file__).resolve().parents[1] / "results" / "span_gate.json"


@pytest.fixture(scope="module")
def state() -> dict:
    if not R.exists():
        pytest.skip("run `python3 -m experiments.span_gate.run` first")
    return json.loads(R.read_text(encoding="utf-8"))


def test_every_layer_has_a_wide_span(state: dict) -> None:
    """The narrowest layer spans 3.8 bits, so a 1- or 2-bit gate cannot skip anything."""
    assert min(state["layer_spans"]) > 3.0


def test_the_gate_is_inactive_at_both_budgets(state: dict) -> None:
    for budget in ("6", "4"):
        for gate in ("gate 1", "gate 2"):
            assert state["budgets"][budget][gate]["layers_allocated"] == len(state["layer_spans"])


def test_gated_equals_ungated(state: dict) -> None:
    for budget in ("6", "4"):
        b = state["budgets"][budget]
        assert b["gate 1"]["top1_agree"] == b["ungated"]["top1_agree"]
        assert b["gate 2"]["top1_agree"] == b["ungated"]["top1_agree"]


def test_the_six_bit_loss_survives_the_gate(state: dict) -> None:
    """Span has room everywhere and the allocation still loses at 6 bits: the span gates
    *movement*, not the direction of the effect. That is the third confirmation of WP-15."""
    assert state["budgets"]["6"]["ungated"]["top1_agree"] < 0.9955
