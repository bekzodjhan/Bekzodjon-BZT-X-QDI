"""Acceptance for the distance arithmetic: the theorem holds and the pair (storage, formula) wins."""
from __future__ import annotations

import json
import pathlib

import numpy as np
import pytest

from bztqdi import bztd_math as M

RESULTS = pathlib.Path(__file__).resolve().parents[1] / "results" / "arithmetic.json"


@pytest.fixture(scope="module")
def state() -> dict:
    if not RESULTS.exists():
        pytest.skip("run `python3 -m experiments.bztd_arithmetic.run` first")
    return json.loads(RESULTS.read_text(encoding="utf-8"))


def test_kl_depends_only_on_the_distances() -> None:
    """KL(p||q) == KL(1-p||1-q), which is why the distance form has no p or q in it."""
    for p, q in ((1 - 1e-7, 1 - 3e-7), (0.2, 0.35), (1e-9, 3e-9), (0.5, 0.75)):
        sp, dp = M.split(np.array([p]))
        sq, dq = M.split(np.array([q]))
        a = M.kl_bernoulli(sp, dp, sq, dq)[0]
        b = M.kl_bernoulli(*M.split(np.array([1 - p])), *M.split(np.array([1 - q])))[0]
        assert a == pytest.approx(b, rel=1e-12)
        assert a == pytest.approx(M.exact_kl(p, q), rel=1e-12)


def test_complement_is_a_flag_flip() -> None:
    side, d = M.split(np.array([1 - 1e-10, 1e-10]))
    nside, nd = M.complement(side, d)
    assert np.all(nd == d)                       # the distance is untouched
    assert np.allclose(M.join(nside, nd), np.array([1e-10, 1 - 1e-10]), rtol=1e-15)


def test_the_rewrites_agree_with_the_definitions() -> None:
    p = np.array([1 - 1e-6, 0.3, 1e-6])
    side, d = M.split(p)
    assert np.allclose(M.surprisal(side, d), [-np.log(v) for v in p], rtol=1e-12)
    assert np.allclose(M.logit(side, d), [np.log(v / (1 - v)) for v in p], rtol=1e-12)
    assert np.allclose(M.odds(side, d), [v / (1 - v) for v in p], rtol=1e-12)
    u_side, u_d = M.union(side, d, side, d)
    assert np.allclose(M.join(u_side, u_d), p + p - p * p, rtol=1e-12)


def test_cliff_tasks_are_lost_by_value_first_and_kept_by_distance_first(state: dict) -> None:
    for task in ("kl_cliff", "kl_tail", "surprisal_cliff", "logit_cliff", "odds_cliff"):
        row = state["tasks"][task]["variants"]
        assert row["f32+f"]["over_10pct"] > 0.5, task
        assert row["posit32+f"]["over_10pct"] > 0.5, task
        assert row["bztd32+d"]["over_10pct"] == 0.0, task
        assert row["bztd32+d"]["median"] < 1e-5, task


def test_the_storage_alone_does_not_help(state: dict) -> None:
    """BZT-D storage with the value-first formula is exactly as bad as float32: the pair is the
    contribution, not the encoding on its own."""
    for task in ("kl_cliff", "surprisal_cliff"):
        row = state["tasks"][task]["variants"]
        assert row["bztd32+f"]["median"] == pytest.approx(row["f32+f"]["median"], rel=1e-6)


def test_mid_range_and_rows_are_not_worse(state: dict) -> None:
    for task in ("kl_mid", "softmax_row", "kv_matrix", "sequence"):
        row = state["tasks"][task]["variants"]
        assert row["bztd32+d"]["median"] <= row["f32+f"]["median"] * 1.5, task


def test_the_value_first_form_is_competitive_while_it_lasts() -> None:
    """Honest framing: at k = 16 both forms are accurate (2.8e-9), so the distance form is not
    "always better" -- it is the one that keeps answering once the value stops being representable.
    At k = 30 the value-first logit is infinite; the distance form is still finite."""
    for k, expect_finite in ((16, True), (30, False)):
        p = 1.0 - 2.0 ** -k
        side, d = M.split(np.array([p]))
        truth = M.exact_logit(p)
        f32 = np.float32(p)
        with np.errstate(divide="ignore"):
            f_form = float(np.log(f32 / (np.float32(1) - f32)))
        d_form = float(M.logit(side, d)[0])
        assert np.isfinite(d_form)
        assert abs(d_form - truth) / abs(truth) < 1e-6
        assert np.isfinite(f_form) == expect_finite


def test_no_randomness_in_the_arithmetic() -> None:
    import inspect

    src = inspect.getsource(M)
    for banned in ("import random", "np.random", "default_rng", "secrets."):
        assert banned not in src


def test_the_run_is_deterministic(state: dict) -> None:
    """Two builds of the same task must give byte-identical inputs."""
    from experiments.bztd_arithmetic import run as R

    a, b = R.task_kl_cliff(), R.task_kl_cliff()
    assert all(x == y for x, y in zip(a["d_p"], b["d_p"]))
    assert np.array_equal(a["truth"], b["truth"])
    assert np.array_equal(R.task_sequence()["values_p"], R.task_sequence()["values_p"])


def test_cross_entropy_and_js_are_lost_by_value_first(state: dict) -> None:
    for task in ("ce_cliff", "js_cliff"):
        row = state["tasks"][task]["variants"]
        assert row["f32+f"]["over_10pct"] > 0.5, task
        assert row["bztd32+d"]["over_10pct"] == 0.0, task
        assert row["bztd32+d"]["median"] < 1e-4, task


def test_the_softmax_loss_survives_a_120_nat_margin(state: dict) -> None:
    """log p for the top class: every 32-bit value-first variant loses 19 % of the margins."""
    row = state["tasks"]["attention_margin"]["variants"]
    assert row["f32+f"]["over_10pct"] > 0.1
    assert row["posit32+f"]["over_10pct"] > 0.1
    assert row["bztd32+d"]["over_10pct"] == 0.0


def test_64_bit_only_separates_beyond_k_53(state: dict) -> None:
    """float64 stores 1-2**-k exactly until k = 53; past that only the distance survives."""
    row = state["tasks"]["kl64"]["variants"]
    assert row["f64+f"]["over_10pct"] > 0.1
    assert row["bztd64+d"]["over_10pct"] == 0.0


def test_one_log_is_not_worse_than_two() -> None:
    """The one-log logit closes the accuracy gap the two-log form had."""
    for k in (16, 24, 40):
        p = 1.0 - 2.0 ** -k
        side, d = M.split(np.array([p]))
        truth = M.exact_logit(p)
        one = abs(float(np.float32(M.logit(side, d)[0])) - truth) / abs(truth)
        two = abs(float(np.float32(M.logit_two_logs(side, d)[0])) - truth) / abs(truth)
        assert one <= two * 1.01, k
