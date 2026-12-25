"""The allocator must be exact, must price both sides, and must not rank by importance."""
from __future__ import annotations

import math

import pytest

from experiments.allocator import margins as m


def _convex(n: int, *, amp_scale: float = 1.0, gamma: float = 2.0) -> dict[str, dict[int, float]]:
    """Deterministic synthetic groups: KL_g(6) = A_g, each bit away costs/gains 2**gamma."""
    out = {}
    for i in range(n):
        amp = amp_scale * 10.0 ** (-(i % 6) / 5.0)
        out[f"g{i:02d}"] = {5: amp * 2.0 ** gamma, 6: amp, 7: amp * 2.0 ** -gamma}
    return out


def test_dp_matches_brute_force() -> None:
    kl = _convex(6)
    for budget in (30, 32, 34, 36, 38, 40):
        dp = m.dp_allocate(kl, budget)
        bf = m.brute_force(kl, budget)
        assert sum(dp.values()) <= budget
        assert m.predicted_kl(kl, dp) == pytest.approx(m.predicted_kl(kl, bf), rel=1e-12)


def test_waterfill_is_optimal_within_the_reduction_family() -> None:
    kl = _convex(8)
    cost = {key: row[5] - row[6] for key, row in kl.items()}
    budget = 8 * 6 - 3
    greedy = m.waterfill(cost, budget)
    restricted = {key: {b: row[b] for b in (5, 6)} for key, row in kl.items()}
    best = m.brute_force(restricted, budget, levels=(5, 6))
    assert m.predicted_kl(kl, greedy) == pytest.approx(m.predicted_kl(kl, best), rel=1e-12)


def test_the_cheapest_groups_give_up_the_bits() -> None:
    kl = _convex(8)
    cost = {key: row[5] - row[6] for key, row in kl.items()}
    chosen = m.waterfill(cost, 8 * 6 - 3)
    lowered = sorted(k for k, b in chosen.items() if b == 5)
    cheapest = sorted(sorted(cost, key=lambda k: cost[k])[:3])
    assert lowered == cheapest


def _flat(n: int, level: float = 1e-4) -> dict[str, dict[int, float]]:
    """Groups whose margins are symmetric and tiny: no interesting move of their own."""
    return {f"f{i:02d}": {5: level * 1.2, 6: level, 7: level * 0.9} for i in range(n)}


def test_a_two_sided_move_beats_a_reduction_only_move() -> None:
    """One group has a huge gain at 7 bits; paying for it by lowering a cheap group wins."""
    kl = _flat(5)
    kl["g00"] = {5: 1.0e-2, 6: 9.0e-3, 7: 1.0e-6}          # concave: +1 bit buys 9e-3
    budget = 6 * len(kl)
    dp = m.dp_allocate(kl, budget)
    assert dp["g00"] == 7, dp
    assert sorted(dp.values()).count(5) == 1, dp
    cost = {key: row[5] - row[6] for key, row in kl.items()}
    reduction_only = m.waterfill(cost, budget)              # nothing to lower: stays uniform
    assert m.predicted_kl(kl, dp) < m.predicted_kl(kl, reduction_only)
    assert m.predicted_kl(kl, reduction_only) - m.predicted_kl(kl, dp) > 8e-3


def test_importance_ranking_is_not_the_same_as_cost_ranking() -> None:
    """The largest KL can be the cheapest to lower: rank by the margin, not by the level."""
    kl = {
        "A": {5: 1.0e-2, 6: 1.0e-2 - 1e-6, 7: 1.0e-2 - 1.5e-6},   # important, saturating
        "B": {5: 1.1e-3, 6: 1.0e-6, 7: 9.0e-7},                    # unimportant, dear margin
    }
    budget = 6 * 2 - 1
    dp = m.dp_allocate(kl, budget)
    naive = m.naive_by_importance(kl, budget)
    assert naive["A"] == 6 and naive["B"] == 5, naive
    assert dp["A"] == 5 and dp["B"] == 6, dp
    # the right measure is the excess over the optimum at the same budget, not the ratio of
    # totals: A dominates both totals, and only the excess shows which rule paid what.
    best = m.brute_force(kl, budget)
    assert m.predicted_kl(kl, dp) == pytest.approx(m.predicted_kl(kl, best), rel=1e-12)
    assert m.predicted_kl(kl, naive) - m.predicted_kl(kl, dp) > 1.0e-3


def test_closed_form_agrees_with_the_dp_within_one_level() -> None:
    kl = _convex(12)
    budget = 12 * 6 - 6
    relaxed = m.to_levels(m.closed_form(kl, budget), budget)
    dp = m.dp_allocate(kl, budget)
    worst = max(abs(relaxed[key] - dp[key]) for key in dp)
    assert worst <= 1, {k: (relaxed[k], dp[k]) for k in dp}


def test_closed_form_is_monotone_in_the_budget() -> None:
    kl = _convex(10)
    tight = m.closed_form(kl, 10 * 6 - 8)
    loose = m.closed_form(kl, 10 * 6 - 2)
    assert sum(tight.values()) == pytest.approx(10 * 6 - 8, abs=1e-6)
    assert sum(loose.values()) == pytest.approx(10 * 6 - 2, abs=1e-6)
    for key in tight:
        assert tight[key] <= loose[key] + 1e-9


def test_a_group_with_no_measured_margin_is_left_at_the_base() -> None:
    kl = _convex(3)
    kl["g00"] = {5: 0.0, 6: 0.0, 7: 0.0}                    # damage-free group: no ratio
    relaxed = m.closed_form(kl, 3 * 6 - 1)
    assert relaxed["g00"] == 6.0
    assert math.isfinite(sum(relaxed.values()))
