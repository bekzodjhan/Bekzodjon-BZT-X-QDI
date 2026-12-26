"""Second-text check of the 2-bit surprise: the perplexity holds, the top-1 edge does not."""
from __future__ import annotations

import json
import pathlib

import pytest

RESULTS = pathlib.Path(__file__).resolve().parents[1] / "results" / "verify_alice.json"


@pytest.fixture(scope="module")
def state() -> dict:
    if not RESULTS.exists():
        pytest.skip("run `python3 -m experiments.three_bits.verify_alice` first")
    return json.loads(RESULTS.read_text(encoding="utf-8"))


def test_the_perplexity_invariance_replicates(state: dict) -> None:
    """x1.006 on a second text, 663 tokens, allocation calibrated on the other text."""
    assert state["tokens"] > 512
    assert 0.98 < state["stores"]["rel"]["perplexity_ratio"] < 1.02


def test_amax_is_worse_on_the_second_text(state: dict) -> None:
    assert state["stores"]["amax"]["perplexity_ratio"] > 100.0
    assert state["stores"]["amax"]["top1_agree"] < 0.1


def test_the_top1_edge_does_not_transfer_at_two_bits(state: dict) -> None:
    """Refusal, pinned: at 4 bits the allocation transferred (WP-17); at 2 bits it does not.
    Its perplexity is marginally better, its top-1 is not."""
    s = state["stores"]
    assert s["alloc"]["top1_agree"] <= s["rel"]["top1_agree"]
    assert s["alloc"]["perplexity_ratio"] <= s["rel"]["perplexity_ratio"]


def test_the_relative_store_survives_at_two_bits(state: dict) -> None:
    assert state["stores"]["rel"]["top1_agree"] > 0.9
