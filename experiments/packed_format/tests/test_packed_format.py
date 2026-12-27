"""Acceptance for the real file, and for the correction it forces on the byte table."""
from __future__ import annotations

import json
import pathlib

import pytest

R = pathlib.Path(__file__).resolve().parents[1] / "results"


@pytest.fixture(scope="module")
def packed() -> dict:
    f = R / "packed_format.json"
    if not f.exists():
        pytest.skip("run `python3 -m experiments.packed_format.run` first")
    return json.loads(f.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def micro() -> dict:
    f = R / "microfloat.json"
    if not f.exists():
        pytest.skip("run `python3 -m experiments.packed_format.microfloat` first")
    return json.loads(f.read_text(encoding="utf-8"))


def test_the_files_exist_and_match_the_analytics(packed: dict, micro: dict) -> None:
    """The measured bits per element equal the predicted ones: the bytes are real."""
    for name, e in packed["cases"].items():
        if name.startswith("BFP b=7"):
            assert abs(8.0 * e["file_bytes"] / packed["keys"] - e["bits_per_element"]) < 0.01, name
    for name, e in micro["cases"].items():
        assert abs(e["measured_bits_per_element"] - e["bits_per_element"]) < 0.01, name
        blob = R / f"micro_e{e['e_bits']}_m{e['m_bits']}.bin"
        if blob.exists():           # the .bin files are gitignored; the size is in the JSON
            assert blob.stat().st_size == e["file_bytes"]


def test_block_floating_point_is_destroyed_at_low_bits(packed: dict) -> None:
    """One shared exponent per 16 elements cannot cover a key vector: x313 perplexity."""
    e = packed["cases"]["BFP b=4 block=16"]
    assert e["perplexity_ratio"] > 100.0
    assert e["top1_agree"] < 0.1


def test_block_floating_point_is_fine_at_high_bits(packed: dict) -> None:
    e = packed["cases"]["BFP b=7 block=16"]
    assert e["top1_agree"] > 0.95


def test_the_micro_float_matches_int8_at_equal_bits(micro: dict) -> None:
    """8.125 bits of micro-float gives 0.9834 against int8's 8.02-bit 0.9849 -- parity, not a win."""
    e = micro["cases"]["micro e=3 m=4"]
    assert abs(e["top1_agree"] - 0.9849) < 0.01


def test_below_eight_bits_the_micro_float_collapses_faster_than_int8(micro: dict) -> None:
    """6.125 bits: 0.7089, against int8's 6-bit 0.9453. The accounting win does not survive."""
    e = micro["cases"]["micro e=2 m=3"]
    assert e["top1_agree"] < 0.75
    assert e["top1_agree"] < 0.9453


def test_a_quality_win_costs_more_bits_than_int8(micro: dict) -> None:
    """0.9894 costs 10.125 bits, above int8's 8.02."""
    e = micro["cases"]["micro e=4 m=5"]
    assert e["top1_agree"] > 0.985
    assert e["bits_per_element"] > 8.02
