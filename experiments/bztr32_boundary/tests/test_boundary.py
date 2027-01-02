"""Tests for the boundary experiment: the codec contract, the theory, and the claims."""
from __future__ import annotations

import csv
import json
import pathlib

import numpy as np
import pytest

from bztqdi.formats import bf16_roundtrip, bzt32_decode, bzt32_encode, bzt32_roundtrip, f32_roundtrip
from experiments.bztr32_boundary import boundary as B
from experiments.bztr32_boundary.fractions import boundary_distance, effective_bits, fraction_channels

HERE = pathlib.Path(__file__).resolve().parents[1]
RESULTS = HERE / "results"


def _rows(name: str) -> list[dict]:
    with (RESULTS / name).open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


# ------------------------------------------------------------------ format contract

@pytest.mark.parametrize("decades", [1, 3, 6, 9, 12, 15])
def test_bztr32_keeps_u_to_its_own_ulp(decades: int) -> None:
    u = np.array([10.0 ** -decades, 1.0 - 10.0 ** -decades])
    back = bzt32_roundtrip(u)
    err = np.abs(boundary_distance(back) - boundary_distance(u))
    assert np.all(err <= boundary_distance(u) * 2.0 ** -23), (decades, err)


def test_f32_cannot_resolve_u_far_below_its_spacing() -> None:
    """The claim the experiment is built on: below 2^-24, binary32 returns f = 1.0."""
    for u in (1e-8, 1e-9, 1e-10):
        f = np.array([1.0 - u])
        assert float(f32_roundtrip(f)[0]) == 1.0
        assert float(bzt32_roundtrip(f)[0]) < 1.0


def test_bztr32_is_bit_identical_to_binary32_below_half() -> None:
    """Exhaustive: every one of the 2**30 float32 patterns in [0, 0.5).

    This used to check four values -- 0.0, 0.125, 0.25, 0.4999999 -- while the claim
    it backs ("below 0.5 the encoding is bit-identical to binary32") is universal.
    A four-point test cannot support a universal statement, and the gap is exactly
    the kind the register is supposed to close.

    The full sweep runs in about 8 s: patterns 0 .. 0x3F000000-1 are the non-negative
    float32 values below 0.5, including every subnormal, so the statement is checked
    over the whole domain rather than at samples. `results/bit_identity_sweep.json`
    records the same sweep for readers who do not run the tests.
    """
    chunk = 1 << 25
    limit = 0x3F000000
    for lo in range(0, limit, chunk):
        pat = np.arange(lo, min(lo + chunk, limit), dtype=np.uint32)
        f = pat.view(np.float32).astype(np.float64)
        assert np.array_equal(bzt32_encode(f) & np.uint32(0x7FFFFFFF), pat), \
            f"mismatch in bit patterns [{lo:#x}, {min(lo + chunk, limit):#x})"


def test_decoder_needs_no_side_information() -> None:
    f = np.array([1e-9, 0.3, 0.7, 1.0 - 1e-7])
    codes = bzt32_encode(f)
    assert np.array_equal(bzt32_decode(codes), bzt32_roundtrip(f))


def test_domain_is_enforced() -> None:
    for bad in (-1e-9, 1.0 + 1e-9, np.nan, np.inf):
        with pytest.raises(ValueError):
            bzt32_encode(np.array([bad]))


# ------------------------------------------------------------------ metric

def test_effective_bits_is_capped_and_zero_on_a_miss() -> None:
    u = np.array([1e-3, 1e-6])
    exact = effective_bits(u, u.copy(), cap=24.0)
    assert np.all(exact == 24.0)
    lost = effective_bits(u, np.array([0.0, 1.5e-6]), cap=24.0)
    assert lost[0] == 0.0 and 0.9 <= lost[1] <= 1.1


def test_boundary_distance_is_symmetric() -> None:
    f = np.linspace(0.0, 1.0, 101)
    assert np.allclose(boundary_distance(f), boundary_distance(1.0 - f))


def test_no_format_beats_its_own_ulp() -> None:
    """A format cannot keep fewer bits of u than u/ulp: the one-ulp bound is a floor.

    One bit of slack: at the floor both sides sit near zero and the model is one rounding
    away from the measurement.
    """
    sweep = _rows("sweep.csv")
    for fmt in ("bf16", "f32", "posit32"):
        for row in sweep:
            u = float(row["u"])
            if u <= 0.0 or u > 0.05:
                continue
            bound = float(B.theory_bits(fmt, np.array([u]))[0])
            assert float(row[fmt]) + 1.0 >= bound, (fmt, u, row[fmt], bound)


# ------------------------------------------------------------------ real data

def test_fractions_are_fractions() -> None:
    from experiments.bzt_ledger.datasets import objects

    fr = fraction_channels(objects())
    for chans in fr.values():
        for f in chans.values():
            live = f[np.isfinite(f)]
            assert live.min() >= 0.0 and live.max() <= 1.0


def test_omni2_coverage_hovers_at_the_boundary() -> None:
    from experiments.bzt_ledger.datasets import objects

    cov = fraction_channels(objects())["OMNI2"]["coverage"]
    u = boundary_distance(cov[np.isfinite(cov)])
    assert np.mean(u < 1e-3) > 0.9


def test_headline_numbers_are_pinned() -> None:
    head = json.loads((RESULTS / "boundary.json").read_text(encoding="utf-8"))["headline"]
    assert head["near_boundary_channels"] >= 6
    # near the boundary BZT-R32 must beat both 4-byte rivals by bits, not by adjectives
    assert head["near"]["bztr32"] >= 23.0
    assert head["near"]["bztr32"] - head["near"]["f32"] >= 6.0
    assert head["near"]["bztr32"] - head["near"]["posit32"] >= 3.0
    # in the middle it must lose nothing and gain nothing: posit32 is the better 4-byte
    # choice there, and the report says so
    assert abs(head["mid"]["bztr32"] - head["mid"]["f32"]) <= 1.0
    assert head["mid"]["posit32"] > head["mid"]["bztr32"]


def test_no_channel_claims_more_bits_than_its_code_width() -> None:
    for row in _rows("boundary.csv"):
        for fmt, cap in B.CAP.items():
            assert float(row[f"{fmt}_bits_median"]) <= cap + 1e-9
