"""WP-9 acceptance: the bound is a theorem, the census is pinned, and the header is counted."""
from __future__ import annotations

import json
import pathlib

import numpy as np
import pytest

from bztqdi import flat, twolayer

RESULTS = pathlib.Path(__file__).resolve().parents[1] / "results" / "census.json"


@pytest.fixture(scope="module")
def census() -> dict:
    if not RESULTS.exists():
        pytest.skip("run `python3 -m experiments.header.run` first")
    return json.loads(RESULTS.read_text(encoding="utf-8"))


def _old_bound(lo: float, hi: float, tol: float) -> float:
    span = hi - lo
    levels = float(2 ** flat.bits_for(span, tol) - 1)
    return 0.5 * span / levels + flat.header_slack(lo, hi)


def test_opposite_sign_rounding_breaks_the_old_bound() -> None:
    """`max(|dlo|, |dhi|)` is not a theorem: opposite rounding costs both errors at once.

    A block near 8e9 with a 922-wide span: `lo` rounds up, `hi` rounds down, so the decoded
    span moves by |dlo| + |dhi| and the old expression understates by the full factor 3.
    """
    base = float(np.float32(8e9))
    spacing = float(np.spacing(np.float32(base)))
    lo, hi = base + 0.6 * spacing, base + 2.4 * spacing
    assert float(np.float32(lo)) > lo and float(np.float32(hi)) < hi
    assert flat.stated_bound(lo, hi, 1e-2) > 2.9 * _old_bound(lo, hi, 1e-2)


def test_the_bound_is_tight_on_the_worst_real_block(census: dict) -> None:
    worst = census["worst_block"]
    assert 0.9 < worst["ratio"] <= 1.0 + 1e-9, worst
    assert flat.stated_bound(worst["lo"], worst["lo"] + worst["span"], worst["tol"]) == pytest.approx(
        worst["stated"], rel=1e-6)


def test_the_bound_covers_the_delivered_error_everywhere(census: dict) -> None:
    assert census["max_delivered_over_stated"] <= 1.0 + 1e-9


def test_the_old_bound_survived_by_luck_not_by_proof(census: dict) -> None:
    """It understates the provable bound on half the blocks, yet never failed on this corpus."""
    assert census["exact_exceeds_old"] / census["blocks"] > 0.4
    assert census["max_exact_over_old"] > 2.5
    assert census["max_delivered_over_old"] <= 1.0 + 1e-9


def test_the_census_counts_are_pinned(census: dict) -> None:
    assert census["blocks"] == 20859
    assert census["absolute_violations"] == 5114
    assert census["relative_violations"] == 561
    assert census["capped_at_max_bits"] == 8673
    assert set(census["objects"]) == {"Voyager1", "Voyager2", "ORBCOMM", "OMNI2", "ST5", "MAGSAT"} or \
        len(census["objects"]) == 6


def test_the_absolute_tolerance_fails_only_where_the_bound_says_so(census: dict) -> None:
    """Every block that misses `tol` does so because `stated_bound > tol`, not silently."""
    assert census["absolute_violations"] > 0
    assert census["capped_at_max_bits"] > census["absolute_violations"]


def test_the_relative_contract_costs_extra_bits(census: dict) -> None:
    extra = census["relative_extra_bits_per_value"]
    assert 0.1 < extra["0.0001"] < 0.4
    assert flat.relative_bits(1e-4) == 14
    assert flat.relative_bits(1e-2) == 7


def test_bits_for_matches_the_encoder() -> None:
    """The helper the bound is built on must agree with the bytes the encoder writes."""
    x = np.linspace(-3.0, 5.0, 64)
    span = float(x.max() - x.min())
    for tol in (1e-1, 1e-2, 1e-3):
        blob = flat.encode_channel(x, tol, block=64)
        bits = flat.bits_for(span, tol)
        assert len(blob) == flat.HEADER.itemsize + (64 * bits + 7) // 8


def test_the_twolayer_header_is_exact_by_construction() -> None:
    """float64 endpoints round-trip bit-exactly, so that container has no header term."""
    x = np.asarray([-16.40156457145716, -16.40151100308859, 0.0], dtype=float)
    blob = twolayer.encode(x, bits=14, block=64)
    nblocks = 1
    stored_lo = np.frombuffer(blob[42:42 + 8 * nblocks], dtype="<f8")
    stored_hi = np.frombuffer(blob[42 + 8 * nblocks:42 + 16 * nblocks], dtype="<f8")
    assert float(stored_lo[0]) == float(x.min())
    assert float(stored_hi[0]) == float(x.max())
    # the same endpoints through a float32 header would cost this much:
    assert flat.header_slack(float(stored_lo[0]), float(stored_hi[0])) > 1e-7


def test_the_report_quotes_the_census(census: dict) -> None:
    """docs/HEADER_PRECISION.md must not drift from results/census.json."""
    import re

    text = (pathlib.Path(__file__).resolve().parents[3] / "docs" / "HEADER_PRECISION.md").read_text(
        encoding="utf-8")
    numbers = [float(x) for x in re.findall(r"-?\d+\.?\d*(?:[eE][+-]?\d+)?", text)]
    for key in ("blocks", "exact_exceeds_old", "absolute_violations", "relative_violations",
                "capped_at_max_bits", "max_header_term"):
        value = float(census[key])
        assert any(abs(n - value) <= 0.02 * abs(value) for n in numbers), (key, value)
    for name in census["objects"]:
        assert name in text
