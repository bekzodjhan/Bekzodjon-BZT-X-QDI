"""WP-4 acceptance tests: the asymmetry must be universal, and it must predict the failure.

The allocator's loss (+1.19e-3 KL) is predicted by summing the two-sided prices it never
measured. If the prediction ever stops matching, the theorem is wrong — not the data.
"""
from __future__ import annotations

import json
import pathlib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[3]
DATA = ROOT / "experiments" / "additivity" / "results" / "per_group.json"


def _state() -> dict:
    return json.loads(DATA.read_text(encoding="utf-8"))


def _groups() -> dict[str, dict]:
    return _state()["groups"]


def test_every_group_is_asymmetric() -> None:
    """Removing a bit costs more than adding one gains, in 24 of 24 groups."""
    groups = _groups()
    assert len(groups) == 24
    for key, row in groups.items():
        assert row["cost_6_to_5"] > row["gain_6_to_7"], key
        assert row["kl_5"] > row["kl_6"] > row["kl_7"], key       # KL decreases with bits
        assert (row["kl_5"] - row["kl_6"]) > (row["kl_6"] - row["kl_7"]), key   # convex
    ratios = [row["ratio"] for row in groups.values()]
    assert 3.0 <= float(np.median(ratios)) <= 8.0, float(np.median(ratios))


def test_prediction_matches_the_measured_loss() -> None:
    """Summing cost on the lowered half and gain on the raised half predicts +1.19e-3."""
    theorem = _state()["theorem"]
    assert theorem["sign_agrees"] is True
    predicted, measured = theorem["predicted_delta_kl"], theorem["measured_delta_kl"]
    assert predicted > 0 and measured > 0
    assert abs(predicted - measured) / measured < 0.30, (predicted, measured)


def test_layers_amplify() -> None:
    """The joint KL is larger than the sum of single-group KLs: 1/0.886 = 1.13x."""
    theorem = _state()["theorem"]
    factor = theorem["non_additivity_factor"]
    assert factor < 1.0, factor                       # sum underestimates the joint
    assert 0.8 <= factor <= 1.0, factor
    assert 1.0 <= 1.0 / factor <= 1.25


def test_a_two_sided_allocator_would_have_won() -> None:
    """The same budget, priced on both sides, picks a different half and improves on uniform."""
    groups = _groups()
    keys = sorted(groups)
    score = {k: groups[k]["gain_6_to_7"] + groups[k]["cost_6_to_5"] for k in keys}
    raise_these = sorted(keys, key=lambda k: score[k], reverse=True)[:12]
    lower_these = [k for k in keys if k not in raise_these]
    predicted = (sum(groups[k]["cost_6_to_5"] for k in lower_these)
                 - sum(groups[k]["gain_6_to_7"] for k in raise_these))
    assert predicted < 0, predicted


def test_the_allocator_chose_by_gain_alone() -> None:
    """The recorded allocation raised the top half by one-sided gain — the mistake, on file."""
    alloc = json.loads((ROOT / "experiments" / "kv_squeeze" / "results" / "alloc_e2e.json")
                       .read_text(encoding="utf-8"))
    raised = [k for k, v in alloc["alloc"].items() if v > 6.0]
    top = sorted(alloc["gains"], key=lambda k: alloc["gains"][k], reverse=True)[:12]
    assert sorted(raised) == sorted(top)
