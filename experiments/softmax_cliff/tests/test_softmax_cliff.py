"""Tests for the softmax-cliff experiment.

These are not smoke tests. Each one encodes a claim the report makes, so that a change
to a format, a threshold or the gold module breaks the build instead of the paper:

  * the measured cliff equals the half-ulp prediction for every IEEE format
  * BZT-R32's cliff is *not* its own - it is the float64 kernel's, and that is the point
  * BZT-R32 is bit-identical to binary32 below 0.5 (so it is not "better everywhere")
  * the kernel-side fix (expm1) removes the cliff at margin 130
  * storing the residual instead of the probability moves the cliff for all formats
  * the distillation signal survives in BZT-R32 where binary32 loses it completely
  * the committed results still match a fresh measurement (regression guard)
  * no randomness anywhere in the package
"""
from __future__ import annotations

import csv
import json
import math
import pathlib
import re

import numpy as np
import pytest

from bztqdi import gold
from bztqdi.formats import FORMATS, bzt32_roundtrip, f32_roundtrip
from experiments.softmax_cliff import softmax as S

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE.parent / "results"


@pytest.fixture(scope="module")
def cliffs() -> dict:
    return {fmt: S.measured_cliff(fmt, step=0.02) for fmt in S.DEFAULT_FORMATS}


# ------------------------------------------------------------------ the theory

@pytest.mark.parametrize("fmt", ["bfloat16", "float32", "float64"])
def test_measured_cliff_equals_half_ulp_prediction(fmt, cliffs):
    """q < u/2 is the round-to-nearest-even criterion; the measurement must agree."""
    row = cliffs[fmt]
    assert row["measured_cliff"] is not None
    assert abs(row["measured_cliff"] - row["theory_half_ulp"]) < 0.05


def test_bzt32_cliff_belongs_to_the_kernel_not_the_format(cliffs):
    """BZT-R32 stores the residual at its own scale, so its cliff is float64's."""
    assert cliffs["bzt32"]["measured_cliff"] == pytest.approx(
        cliffs["float64"]["measured_cliff"], abs=0.05)
    assert cliffs["bzt32"]["measured_cliff"] > cliffs["float32"]["measured_cliff"] + 19.0


def test_float32_cliff_is_near_the_published_sixteen_six(cliffs):
    """Published tables quote ln(1/u) = 16.64 for the q < u criterion; RNE gives 17.33."""
    row = cliffs["float32"]
    assert row["theory_q_lt_u"] == pytest.approx(16.636, abs=1e-3)
    assert 16.6 <= row["measured_cliff"] <= 17.4


def test_cliff_is_monotone_in_margin():
    """Once p stores as 1.0 it never comes back."""
    margins = np.arange(0.0, 60.0, 0.5)
    for fmt in S.DEFAULT_FORMATS:
        seen_one = False
        for m in margins:
            is_one = float(S.store([S.probability(m)], fmt)[0]) == 1.0
            if seen_one:
                assert is_one, f"{fmt} left the cliff at m={m}"
            seen_one = is_one


def test_gradient_collapse_happens_at_the_cliff(cliffs):
    collapse = {c["format"]: c["gradient_collapse_margin"] for c in S.gradient_collapse(
        margins=np.arange(0.0, 60.0, 0.02))}
    for fmt in S.DEFAULT_FORMATS:
        assert collapse[fmt] == pytest.approx(cliffs[fmt]["measured_cliff"], abs=0.05)


# --------------------------------------------------------------- the format

def test_bzt32_is_bit_identical_to_binary32_below_half():
    """The honest limit of the claim: below 0.5 nothing improves."""
    values = np.linspace(0.0, 0.4999, 5001)
    assert np.array_equal(bzt32_roundtrip(values), f32_roundtrip(values))


@pytest.mark.parametrize("bad", [-1e-9, 1.0000001, float("nan"), float("inf")])
def test_bzt32_rejects_out_of_domain(bad):
    with pytest.raises(ValueError):
        FORMATS["bzt32"][0](np.array([0.5, bad]))


def test_every_format_returns_probabilities_in_range():
    margins = np.arange(0.0, 60.0, 0.37)
    for fmt in S.DEFAULT_FORMATS:
        out = S.store([S.probability(m) for m in margins], fmt)
        assert np.all(out >= 0.0) and np.all(out <= 1.0)


def test_stored_probability_is_non_decreasing_in_margin():
    margins = np.arange(0.0, 60.0, 0.25)
    for fmt in S.DEFAULT_FORMATS:
        out = S.store([S.probability(m) for m in margins], fmt)
        assert np.all(np.diff(out) >= 0.0), fmt


# --------------------------------------------------------------- gold values

def test_gold_sigma_and_residual_sum_to_one():
    for m in (0, 1e-9, 0.5, 5, 20, 40, 130):
        assert float(gold.sigma(m) + gold.residual(m)) == pytest.approx(1.0, abs=1e-15)


def test_gold_agrees_with_float64_where_float64_is_trustworthy():
    for m in (0.0, 0.5, 1.0, 5.0, 10.0):
        assert float(gold.sigma(m)) == pytest.approx(1.0 / (1.0 + math.exp(-m)), rel=1e-14)


def test_the_residual_is_lost_by_conversion_not_by_the_gold_module():
    """At margin 40 the Decimal reference still holds 4.2e-18; float64 does not."""
    m = 40
    assert gold.residual(m) > 0
    assert float(gold.residual(m)) == pytest.approx(4.248e-18, rel=1e-3)
    assert float(gold.sigma(m)) == 1.0          # converting the probability is fatal


# ------------------------------------------------------------------ the fixes

def test_expm1_removes_the_cliff_at_margin_130():
    rows = {r["margin"]: r for r in S.log_domain_table([20.0, 40.0, 130.0])}
    assert rows[130.0]["rel_err_expm1"] < 1e-15
    assert rows[130.0]["rel_err_subtraction"] == 1.0


def test_plain_subtraction_dies_at_the_kernels_own_cliff():
    """float64 survives margin 20 and dies at 40; expm1 survives both."""
    rows = {r["margin"]: r for r in S.log_domain_table([20.0, 40.0])}
    assert rows[20.0]["q_via_subtraction"] > 0.0
    assert rows[20.0]["rel_err_subtraction"] < 1e-6
    assert rows[40.0]["q_via_subtraction"] == 0.0
    assert rows[40.0]["rel_err_subtraction"] == 1.0


def test_storing_the_residual_keeps_the_cliff_away_for_every_format():
    """At m=37 the probability route is dead for float32, the residual route is not."""
    stored_q = {r["format"]: r for r in S.residual_representation([37.0])}
    stored_p = {r["format"]: r for r in S.residual_table([37.0])}
    for fmt in ("float32", "posit32"):
        assert stored_p[fmt]["p_is_exactly_one"] is True
        assert stored_q[fmt]["q_rel_err"] < 1e-4     # four orders better than total loss


# --------------------------------------------------------------- distillation

def test_distillation_signal_survives_bzt32_where_binary32_loses_it():
    rows = {(r["format"], r["delta"]): r for r in S.distillation(margin=20.0, deltas=(1e-6,))}
    assert rows[("float32", 1e-6)]["stored_delta"] == 0.0
    assert rows[("bzt32", 1e-6)]["stored_delta"] != 0.0
    assert rows[("bzt32", 1e-6)]["rel_err"] < 0.5


def test_distillation_resolution_is_a_bracket_not_a_point():
    """The sweep is a grid (1e-1 .. 1e-12), so its answer is an interval.

    `smallest_resolved_delta` alone reads as an exact resolution. It is not: the most
    the sweep proves is that `bracket_hi` resolved and `bracket_lo` one decade below did
    not. `None` means no tested delta resolved -- a statement about the sweep, not a
    measurement that the format resolves nothing.
    """
    rows = {(r["margin"], r["format"]): r for r in S.distillation_resolution(margins=(20.0,))}
    bzt32 = rows[(20.0, "bzt32")]
    assert (bzt32["bracket_lo"], bzt32["bracket_hi"]) == (1e-07, 1e-06)
    float32 = rows[(20.0, "float32")]
    assert float32["smallest_resolved_delta"] is None
    assert float32["bracket_hi"] is None
    assert float32["bracket_lo"] == 0.1      # nothing resolved, even at the largest probe


# ------------------------------------------------------------- sum to zero

def test_sum_to_zero_holds_in_float64_and_breaks_in_float32():
    rows = {r["format"]: r for r in S.sum_to_zero(classes=10, margin=30.0)}
    assert rows["float64"]["max_abs_sum_violation"] < 1e-15
    assert rows["float32"]["max_abs_sum_violation"] > 1e-14


# ------------------------------------------------------------ determinism

def test_no_randomness_in_the_package():
    """A rerun must produce the same bits on any machine, so no RNG may appear."""
    root = HERE.parents[1]
    pattern = re.compile(r"\brandom\b|np\.random|default_rng|RandomState|secrets\.")
    for path in list(root.glob("bztqdi/*.py")) + list(root.glob("experiments/**/*.py")):
        assert not pattern.search(path.read_text(encoding="utf-8")), path


def test_van_der_corput_is_deterministic_and_inside_the_unit_interval():
    a = gold.van_der_corput(64)
    b = gold.van_der_corput(64)
    assert a == b and len(a) == 64
    assert all(0.0 < x < 1.0 for x in a)


def test_committed_results_still_match_a_fresh_measurement(cliffs):
    """Regression guard: the paper's numbers cannot drift away from the code."""
    if not (RESULTS / "cliff.json").exists():
        pytest.skip("results not generated yet")
    committed = {row["format"]: row for row in
                 json.loads((RESULTS / "cliff.json").read_text(encoding="utf-8"))}
    for fmt, row in cliffs.items():
        assert abs(committed[fmt]["measured_cliff"] - row["measured_cliff"]) < 0.02


def test_residual_csv_contains_every_format_and_margin():
    path = RESULTS / "residual.csv"
    if not path.exists():
        pytest.skip("results not generated yet")
    with path.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert {r["format"] for r in rows} == set(S.DEFAULT_FORMATS)
    assert len(rows) == len(S.DEFAULT_FORMATS) * len({r["margin"] for r in rows})
