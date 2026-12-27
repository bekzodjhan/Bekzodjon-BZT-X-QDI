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


def test_the_currency_wins_at_equal_modelled_bits(state: dict) -> None:
    """8.25 modelled bits of relative storage against 8.02 bits of int8: +0.9 points of top-1.

    "Modelled" matters: the model rows do not pay for the per-element exponent. The file rows
    below do, and there int8 wins.
    """
    s = state["stores"]
    assert s["rel 8 total"]["top1_agree"] > s["amax 8 total"]["top1_agree"]
    assert s["rel 8 total"]["bits_per_element"] < 1.05 * s["amax 8 total"]["bits_per_element"]


def test_the_allocation_beats_int8_at_a_third_of_fp16(state: dict) -> None:
    """Modelled again: 5.25 bits (0.656 B, 32.8 % of fp16) gives 0.9894, above int8's 0.9849.

    No packed token row exists, so this is a bound, not a file size.
    """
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


# ------------------------------------------------------------------ the file

def test_packed_rel_round_trips_bit_identically() -> None:
    """The packed store is the same store: decode(encode(x)) == store_relative_signed(x)."""
    import numpy as np

    from bztqdi.bound_alloc import store_relative_signed
    from experiments.byte_table.packed_rel import decode, encode

    rng = np.random.default_rng(7)
    x = rng.standard_normal((4, 2, 64)) * rng.lognormal(0.0, 3.0, (4, 2, 64))
    x[0, 0, :3] = [0.0, 1e-24, -7.5]
    for b in (3, 4, 7):
        buf, meta = encode(x, b)
        got = decode(buf, x.shape, b, meta["e_bits"])
        assert np.array_equal(got, store_relative_signed(x, b)), b


def test_the_packed_rows_are_files_not_formulas(state: dict) -> None:
    packed = {k: v for k, v in state["stores"].items() if k.endswith("packed")}
    assert len(packed) == 3
    for name, row in packed.items():
        assert row["kind"] == "file", name
        assert row["e_bits"], name
        assert row["bits_per_element"] == pytest.approx(row["file_bits"] / (663 * 12 * 12 * 64),
                                                       rel=0.2)


def test_the_exponent_costs_about_six_bits(state: dict) -> None:
    s = state["stores"]
    for which in ("rel 4", "rel 5", "rel 8"):
        paid = s[f"{which} total packed"]["bits_per_element"] - s[f"{which} total"]["bits_per_element"]
        assert paid == pytest.approx(6.0, abs=0.3), which


def test_relative_storage_loses_to_int8_as_a_format(state: dict) -> None:
    """int8 is 8.02 bits and reaches 0.9849; the cheapest packed `rel` is 10.25 bits and 0.9653."""
    s = state["stores"]
    int8 = s["amax 8 total"]
    cheapest = min((r for k, r in s.items() if k.endswith("packed")),
                   key=lambda r: r["bits_per_element"])
    assert cheapest["bits_per_element"] > int8["bits_per_element"]
    assert cheapest["top1_agree"] < int8["top1_agree"]


def test_the_readme_tables_match_the_results(state: dict) -> None:
    """Every row of the two README tables is a row of byte_table.json, to two decimals."""
    import re

    root = pathlib.Path(__file__).resolve().parents[3]
    for name in ("README.md", "README.uz.md"):
        text = (root / name).read_text(encoding="utf-8")
        rows = {}
        for line in text.splitlines():
            m = re.match(r"\|\s*`([^`]+)`([^|]*)\|([^|]*)\|([^|]*)\|", line)
            if m and "total" in m.group(1):
                suffix = m.group(2).strip()
                rows[f"{m.group(1)} {suffix}" if suffix else m.group(1)] = (m.group(3), m.group(4))
        assert rows, f"{name}: no table rows parsed"
        for label, (bits_cell, bytes_cell) in rows.items():
            assert label in state["stores"], f"{name}: unknown row {label}"
            row = state["stores"][label]
            assert float(bits_cell.replace("*", "").strip()) == pytest.approx(
                row["bits_per_element"], abs=0.01), (name, label)
            assert float(bytes_cell.strip()) == pytest.approx(
                row["bytes_per_element"], abs=0.002), (name, label)
