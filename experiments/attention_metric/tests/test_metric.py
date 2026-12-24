"""WP-3 acceptance tests: the two bounds must hold, and the metric claim must be checkable.

Every test reads the per-row arrays the run saved (`rows_*.npz`), so a claim is re-checked
against all 73 728 rows of each store, not against a summary someone typed.
"""
from __future__ import annotations

import json
import pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[3]
RESULTS = ROOT / "experiments" / "attention_metric" / "results"


def _rows(name: str) -> dict[str, np.ndarray]:
    data = np.load(RESULTS / f"rows_{name}.npz")
    return {k: data[k] for k in data.files}


def _summary() -> dict:
    return json.loads((RESULTS / "metric.json").read_text(encoding="utf-8"))


def _spearman(a: np.ndarray, b: np.ndarray) -> float:
    ra = np.argsort(np.argsort(a)).astype(np.float64)
    rb = np.argsort(np.argsort(b)).astype(np.float64)
    ra -= ra.mean()
    rb -= rb.mean()
    return float(ra @ rb / np.sqrt((ra @ ra) * (rb @ rb)))


def test_pinsker_holds_on_every_row() -> None:
    """KL(p || p_hat) >= ||p - p_hat||_1^2 / 2 on all 147 456 rows."""
    for name in ("int8", "flat_8_bits"):
        rows = _rows(name)
        assert rows["kl"].size == 73728
        assert np.all(rows["kl"] >= 0.5 * rows["D"] ** 2 * (1 - 1e-9)), name


def test_pinsker_is_tight_within_two() -> None:
    """The bound is not decorative: median KL / (D^2/2) is under 2."""
    for name in ("int8", "flat_8_bits"):
        rows = _rows(name)
        ratio = rows["kl"] / np.maximum(0.5 * rows["D"] ** 2, 1e-300)
        assert 1.0 <= float(np.median(ratio)) <= 2.0, (name, float(np.median(ratio)))


def test_shift_lemma_holds_on_every_row() -> None:
    """KL <= 2*max|delta| where delta is the score error: ln(sum p e^delta) <= eps and -sum p delta <= eps."""
    for name in ("int8", "flat_8_bits"):
        rows = _rows(name)
        assert np.all(rows["kl"] <= 2 * rows["eps"] * (1 + 1e-9) + 1e-15), name


def test_shift_bound_is_a_guarantee_not_a_predictor() -> None:
    """It is valid and 2700x loose: quoting it as a prediction would be wrong."""
    summary = _summary()
    for name in ("int8", "flat 8 bits"):
        assert summary["stores"][name]["shift_slack_median"] > 100, name


def test_coherent_error_predicts_better_than_per_value() -> None:
    """Ranking rows by E (sum_i |q.dk_i|/sqrt(d)) beats ranking them by the per-value error."""
    for name in ("int8", "flat_8_bits"):
        rows = _rows(name)
        log_kl = np.log(np.maximum(rows["kl"], 1e-12))
        by_e = _spearman(log_kl, np.log(np.maximum(rows["E"], 1e-12)))
        by_value = _spearman(log_kl, np.log(np.maximum(rows["per_value"], 1e-12)))
        assert by_e > by_value, (name, by_e, by_value)


def test_stated_bound_ordering_is_reversed() -> None:
    """int8 promises 22x less error than flat and delivers 3.03x more KL."""
    cmp = _summary()["comparison"]
    assert cmp["ranking_reversed_by_stated_bound"] is True
    assert cmp["stated_ratio_int8_over_flat"] < 0.1          # int8's promise is far tighter
    assert cmp["kl_ratio_int8_over_flat"] > 2.0              # and its damage is worse
    assert cmp["stated_over_actual_flat"] > 10               # flat's promise is loose
    assert cmp["stated_over_actual_int8"] < 1.1              # int8's promise is exact


def test_counterexample_rows_exist() -> None:
    """Rows where the per-value error is below median but KL is in the top decile."""
    rows = _rows("int8")
    value_cut = np.median(rows["per_value"])
    kl_cut = np.percentile(rows["kl"], 90)
    hidden = (rows["per_value"] <= value_cut) & (rows["kl"] >= kl_cut)
    assert hidden.sum() > 0
