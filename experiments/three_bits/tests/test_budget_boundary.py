"""The boundary map: where the allocation's cross-text edge dies, pinned."""
from __future__ import annotations

import json
import pathlib

import pytest

R = pathlib.Path(__file__).resolve().parents[1] / "results"


@pytest.fixture(scope="module")
def b3() -> dict:
    f = R / "boundary.json"
    if not f.exists():
        pytest.skip("run `python3 -m experiments.three_bits.boundary` first")
    return json.loads(f.read_text(encoding="utf-8"))


def test_three_bits_refuses_the_allocation(b3: dict) -> None:
    s = b3["stores"]
    assert s["alloc"]["top1_agree"] < s["rel"]["top1_agree"]


def test_three_bits_still_holds_perplexity(b3: dict) -> None:
    assert 0.98 < b3["stores"]["rel"]["perplexity_ratio"] < 1.02


def test_amax_is_broken_at_three_bits_on_the_second_text(b3: dict) -> None:
    assert b3["stores"]["amax"]["perplexity_ratio"] > 5.0
    assert b3["stores"]["amax"]["top1_agree"] < 0.25
