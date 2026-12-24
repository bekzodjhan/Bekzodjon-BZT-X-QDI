"""The B-fix from the softmax report, now a shipped recipe (`bztqdi.stable`)."""
from __future__ import annotations

import numpy as np

from bztqdi import stable


def test_residual_keeps_relative_precision_at_margin_130() -> None:
    m = 130.0
    q_hat, rel = stable.roundtrip_residual(m)
    assert q_hat > 0.0
    assert float(rel) < 1e-4, rel


def test_naive_subtraction_loses_the_residual_at_the_same_margin() -> None:
    m = 130.0
    assert stable.naive_residual(m) == 0.0


def test_recipe_still_works_far_beyond_the_cliff() -> None:
    # float64 stops representing q itself around e^-745; below that the claim is about the log
    for m in (10.0, 130.0, 500.0):
        q_hat, rel = stable.roundtrip_residual(m)
        assert q_hat > 0.0 and float(rel) < 1e-3, (m, q_hat, rel)


def test_the_log_survives_where_the_value_cannot_be_represented() -> None:
    _, log_q = stable.binary_from_margin(30000.0)
    stored = float(np.float32(log_q))
    assert stored == -30000.0            # the cache holds it exactly
    assert np.exp(float(log_q)) == 0.0    # the value itself is below float64's floor


def test_no_cancellation_in_the_float64_kernel() -> None:
    m = np.array([1.0, 10.0, 50.0, 130.0, 500.0])
    _, log_q = stable.binary_from_margin(m)
    p_direct = stable.softmax(np.stack([np.zeros_like(m), m], axis=0), axis=0)[1]
    # recovering p from the stored log q must match the direct softmax bit for bit
    assert np.allclose(stable.prob_from_log_q(log_q), p_direct, rtol=0, atol=0)
    assert np.allclose(stable.residual_from_log_q(log_q), stable.residual_from_margin(m),
                       rtol=0, atol=0)


def test_gradient_survives_where_p_minus_one_collapses() -> None:
    m = 130.0
    grad = float(stable.gradient_from_margin(m))
    p32 = np.float32(1.0 / (1.0 + np.exp(-m)))
    assert grad > 0.0
    assert float(p32) - 1.0 == 0.0


def test_log_softmax_agrees_with_the_direct_form() -> None:
    rng = np.random.default_rng(5)
    z = rng.normal(size=(7, 11)) * 40.0
    ours = stable.softmax(z)
    direct = np.exp(z - z.max(-1, keepdims=True))
    direct /= direct.sum(-1, keepdims=True)
    assert np.allclose(ours, direct, rtol=1e-12, atol=0)
