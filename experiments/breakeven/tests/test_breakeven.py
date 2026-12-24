"""WP-5 acceptance tests: the model must reproduce the pinned number and behave like its formula.

The break-even figure 0.256651 MB/s was measured by the fast-path work (`cost_fast.json`). The
model here is closed-form, so it has to land on the same number, not on a nearby one.
"""
from __future__ import annotations

import json
import pathlib

import pytest

from experiments.breakeven import model
from experiments.bzt_ledger.cost import WORKLOADS

ROOT = pathlib.Path(__file__).resolve().parents[3]
PINNED = ROOT / "experiments" / "bzt_fast" / "results" / "cost_fast.json"


def _inputs() -> dict:
    return json.loads(PINNED.read_text(encoding="utf-8"))


def test_reproduces_the_pinned_breakeven() -> None:
    fast = _inputs()
    got = model.breakeven_mb_s(fast["bits"]["fast"], fast["bits"]["zfp"],
                               fast["encode_mb_s"]["zfp"])
    assert got == pytest.approx(fast["breakeven_mb_s"], abs=1e-4)
    assert got == pytest.approx(0.256651, abs=1e-4)


def test_break_even_is_scale_free() -> None:
    """Every workload gives the same bar; only the dollars change."""
    fast = _inputs()
    rows = model.scenarios(fast["bits"]["fast"], fast["encode_mb_s"]["fast"],
                           fast["bits"]["zfp"], fast["encode_mb_s"]["zfp"],
                           fast["decode_mb_s"]["fast"])
    bars = {round(row["breakeven_mb_s"], 12) for row in rows}
    assert len(bars) == 1
    savings = [row["saving_usd"] for row in rows]
    assert savings == sorted(savings)
    assert savings[-1] / savings[0] == pytest.approx(
        rows[-1]["samples_per_year"] / rows[0]["samples_per_year"], rel=1e-9)


def test_elasticities_are_the_formula() -> None:
    """v_be ~ cpu_price / (delta * P_byte): the shares add up and the signs are fixed."""
    fast = _inputs()
    bits_bzt, bits_rival, rival = fast["bits"]["fast"], fast["bits"]["zfp"], fast["encode_mb_s"]["zfp"]
    storage = model.elasticity(bits_bzt, bits_rival, rival, "storage_usd_per_tb_month")
    egress = model.elasticity(bits_bzt, bits_rival, rival, "egress_usd_per_gb")
    cpu = model.elasticity(bits_bzt, bits_rival, rival, "cpu_usd_per_core_hour")
    assert storage + egress == pytest.approx(-1.0, abs=1e-3)   # the two halves of P_byte
    assert cpu == pytest.approx(1.0, abs=1e-2)
    assert model.elasticity(bits_bzt, bits_rival, rival, "bits_bzt") > 0
    assert model.elasticity(bits_bzt, bits_rival, rival, "bits_rival") < 0
    # the rival's own speed barely matters, which is why the formula can drop it
    assert abs(model.elasticity(bits_bzt, bits_rival, rival, "rival_mb_s")) < 0.01


def test_curve_crosses_zero_at_the_bar() -> None:
    fast = _inputs()
    bits_bzt, bits_rival = fast["bits"]["fast"], fast["bits"]["zfp"]
    rival, decode = fast["encode_mb_s"]["zfp"], fast["decode_mb_s"]["fast"]
    bar = model.breakeven_mb_s(bits_bzt, bits_rival, rival)
    workload = WORKLOADS[0]
    below = model.saving_usd(bits_bzt, bar * 0.5, bits_rival, rival, decode, workload)
    above = model.saving_usd(bits_bzt, bar * 2.0, bits_rival, rival, decode, workload)
    assert below < 0 < above
    at = model.saving_usd(bits_bzt, bar, bits_rival, rival, decode, workload)
    assert abs(at) < 0.02 * above


def test_no_saving_means_no_bar() -> None:
    """A codec that does not save bytes has no encoder budget at all."""
    assert model.breakeven_mb_s(10.49, 10.49, 303.0) == 0.0
    assert model.breakeven_mb_s(11.0, 10.49, 303.0) == 0.0
