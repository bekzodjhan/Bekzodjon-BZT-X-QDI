"""docs/SYNTHESIS.md must quote the numbers its results files contain.

A report that drifts from its data is worse than no report: it looks checked. Every headline
number in the synthesis is recomputed here from the JSON that produced it.
"""
from __future__ import annotations

import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[3]
DOC = ROOT / "docs" / "SYNTHESIS.md"


def _doc_numbers() -> list[float]:
    text = DOC.read_text(encoding="utf-8")
    return [float(x) for x in re.findall(r"-?\d+\.?\d*(?:[eE][+-]?\d+)?", text)]


def _load(*parts: str) -> dict:
    return json.loads(ROOT.joinpath(*parts).read_text(encoding="utf-8"))


def _expected() -> dict[str, float]:
    bit = _load("experiments", "bit_law", "results", "summary.json")
    att = _load("experiments", "attention_metric", "results", "metric.json")["stores"]
    add = _load("experiments", "additivity", "results", "per_group.json")["theorem"]
    be = _load("experiments", "breakeven", "results", "breakeven.json")
    hull = bit["by_codec"]["hull"]
    int8, flat8 = att["int8"], att["flat 8 bits"]
    return {
        "hull median bits": hull["median_abs_error_bits"],
        "hull p90 bits": hull["p90_abs_error_bits"],
        "hull max bits": hull["max_abs_error_bits"],
        "int8 worst KL": int8["worst_kl"],
        "flat worst KL": flat8["worst_kl"],
        "KL ratio": int8["worst_kl"] / flat8["worst_kl"],
        "bound ratio": int8["per_value_bound_max"] / flat8["per_value_bound_max"],
        "spearman E int8": int8["spearman_kl_vs_E"],
        "spearman E flat": flat8["spearman_kl_vs_E"],
        "cost over gain": add["cost_over_gain_median"],
        "predicted delta": add["predicted_delta_kl"],
        "measured delta": add["measured_delta_kl"],
        "non-additivity": add["non_additivity_factor"],
        "kappa": 1.0 / add["non_additivity_factor"],
        "breakeven": be["breakeven_mb_s"],
    }


def test_every_headline_number_appears_in_the_synthesis() -> None:
    numbers = _doc_numbers()
    missing = []
    for label, value in _expected().items():
        if not any(abs(n - value) <= 0.02 * abs(value) for n in numbers):
            missing.append((label, value))
    assert not missing, missing


def test_the_refuted_bound_is_quoted_with_both_numbers() -> None:
    text = DOC.read_text(encoding="utf-8")
    assert "5.36e-9" in text and "2.71e-5" in text       # promised against delivered
    assert "header_slack" in text and "PROOF GAP" in text


def test_the_honesty_ratio_is_quoted() -> None:
    sources = _load("experiments", "prior_art", "sources.json")["sources"]
    known = sum(1 for row in sources if row["verdict"] == "KNOWN")
    partly = sum(1 for row in sources if row["verdict"] == "PARTLY NEW")
    text = DOC.read_text(encoding="utf-8")
    assert f"{len(sources)} manba" in text
    assert f"{known} tasi KNOWN" in text
    assert f"{partly} tasi qisman yangi" in text


def test_the_verdict_section_names_the_open_problems() -> None:
    text = DOC.read_text(encoding="utf-8")
    for phrase in ("Ochiq masalalar", "Gappa", "ikki tomonlama", "PROOF OK"):
        assert phrase in text, phrase
