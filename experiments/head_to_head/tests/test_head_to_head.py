"""Acceptance for the head-to-head: the posit reference is sound and BZT-D wins where it claims."""
from __future__ import annotations

import json
import pathlib
from fractions import Fraction

import numpy as np
import pytest

from bztqdi import formats as F

RESULTS = pathlib.Path(__file__).resolve().parents[1] / "results" / "head_to_head.json"


@pytest.fixture(scope="module")
def state() -> dict:
    if not RESULTS.exists():
        pytest.skip("run `python3 -m experiments.head_to_head.run` first")
    return json.loads(RESULTS.read_text(encoding="utf-8"))


# ---------------------------------------------------------------- posit reference

def test_negative_posits_round_trip() -> None:
    """The vendored encoder used to shift the sign bit into the payload: -0.4 came back +0.4."""
    for nbits, rel in ((16, 0.1), (32, 1e-3), (64, 1e-6)):
        for v in (-0.4, -1e-9, -3.25, -1e5):
            assert F.posit_decode(F.posit_encode(v, nbits, 2), nbits, 2) == pytest.approx(v, rel=rel)


def test_posit_zero_is_zero() -> None:
    assert F.posit_decode(0, 32, 2) == 0.0
    assert F.posit_decode(0, 16, 2) == 0.0


def test_posit_extremes_encode_and_decode() -> None:
    """minpos is 2**-120 at 32/2 and its regime alone fills the payload."""
    tiny = 2.0 ** -120
    code = F.posit_encode(tiny, 32, 2)
    assert code == 1
    assert F.posit_decode(code, 32, 2) == pytest.approx(tiny)
    assert F.posit_encode(-tiny, 32, 2) == (-1) & ((1 << 32) - 1)


def test_encode_decode_are_inverse_on_every_code() -> None:
    """Sampled codes: decoding then re-encoding must return the same code."""
    for nbits, step in ((16, 61), (32, 99991)):
        for code in range(0, 1 << (nbits - 1), step):
            value = F.posit_decode(code, nbits, 2)
            assert F.posit_encode(value, nbits, 2) == code


def test_fraction_input_is_encoded_exactly() -> None:
    truth = Fraction(1) - Fraction(1, 2 ** 60)
    assert F.posit_encode(truth, 64, 2) != F.posit_encode(float(truth), 64, 2)
    assert F.posit_decode_exact(F.posit_encode(truth, 64, 2), 64, 2) == truth


# ---------------------------------------------------------------- BZT-D

def test_bztd_keeps_the_side_and_the_value() -> None:
    xs = np.array([0.0, 1e-9, 0.25, 0.5, 0.75, 1.0 - 1e-9, 1.0])
    for nbits in (16, 32, 64):
        back = F.bztd_roundtrip(xs, nbits, 2)
        assert np.all((back > 0.5) == (xs > 0.5))
        assert np.max(np.abs(back - xs)) <= 2.0 ** -10


def test_bztd_refuses_values_outside_the_unit_interval() -> None:
    for bad in (-0.1, 1.1, np.nan):
        with pytest.raises(ValueError):
            F.bztd_encode(np.array([bad]), 32, 2)


def test_bztd_beats_every_32_bit_format_on_both_metrics(state: dict) -> None:
    s = state["summary"]
    w = state["worst_channel"]
    for rival in ("f32", "posit32", "bztr32"):
        assert s["bztd32"]["u_bits_median"] > s[rival]["u_bits_median"]
        assert w["bztd32"]["u_bits_p10"] > w[rival]["u_bits_p10"]
        assert s["bztd32"]["value_err_median"] < s[rival]["value_err_median"]
        assert w["bztd32"]["value_err_p99"] < w[rival]["value_err_p99"]


def test_bztd_beats_every_16_bit_format(state: dict) -> None:
    s = state["summary"]
    for rival in ("f16", "posit16"):
        assert s["bztd16"]["u_bits_median"] > s[rival]["u_bits_median"]
        assert s["bztd16"]["value_err_median"] < s[rival]["value_err_median"]


def test_no_format_loses_the_hull_side(state: dict) -> None:
    for name, row in state["worst_channel"].items():
        if name in ("f16", "f32", "f64"):
            continue
        assert row["side_flip"] == 0.0, name


def test_64_bit_is_vacuous_on_float64_inputs(state: dict) -> None:
    """The corpus is float64, so f64/posit64/bztd64 all round-trip exactly: no separation."""
    for name in ("f64", "posit64", "bztd64"):
        assert state["worst_channel"][name]["value_err_p99"] == 0.0


def test_64_bit_separates_on_exact_rationals(state: dict) -> None:
    """On inputs with more than 53 bits, only the distance-first codes keep the boundary."""
    rat = state["rational64_summary"]
    assert rat["bztd64"]["bits_min"] >= 60.0
    assert rat["f64"]["bits_min"] == 0.0
    assert rat["bztd64"]["bits_min"] > rat["posit64"]["bits_min"]


def test_the_report_quotes_the_numbers(state: dict) -> None:
    import re

    text = (pathlib.Path(__file__).resolve().parents[3] / "docs" / "HEAD_TO_HEAD.md").read_text(
        encoding="utf-8")
    numbers = [float(x) for x in re.findall(r"-?\d+\.?\d*(?:[eE][+-]?\d+)?", text)]
    for name in ("bztd32", "posit32", "f32"):
        for key in ("u_bits_median",):
            value = float(state["summary"][name][key])
            assert any(abs(n - value) <= 0.05 * abs(value) for n in numbers), (name, value)
    for name in state["summary"]:
        assert name in text
