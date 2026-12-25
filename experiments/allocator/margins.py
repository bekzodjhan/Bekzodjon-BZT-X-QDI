"""Two-sided bit allocation on measured margins.

WP-4 measured that KL is convex in bits: at the 6-bit operating point, removing a bit costs
3.0-7.7x (median 4.4x) what adding one gains, in 24 of 24 groups. A one-sided gain rule therefore
cannot price a two-sided move, and the allocator that used one lost (+1.19e-3 KL against uniform).

This module states and solves the problem correctly. With per-group measured costs `kl[g][b]`:

    minimise   sum_g kl[g][b_g]
    subject to sum_g b_g <= B,   b_g in LEVELS

Because every `kl[g]` is convex in `b`, the separable problem is solved exactly by a DP, and its
continuous relaxation has a closed form: the optimum equalises the marginal damage per bit,

    gamma_g * A_g * 2**(-gamma_g * b_g) = lambda      for every active group,

so the groups that should give up bits are the ones with the *smallest marginal cost*, not the
ones with the smallest total KL and not the ones with the smallest gain. Water-filling itself is
classical (Huang & Schultheiss 1963; Shoham & Gersho 1988); what is new here is that the margins
are measured on a real model, that the rule is checked against a brute-force optimum, and that the
predicted win is compared with a measured one.
"""
from __future__ import annotations

import math
from itertools import product

LEVELS = (5, 6, 7)


def cost_of_lowering(per_group: dict[str, dict[str, float]], b_from: float = 6.0) -> dict[str, float]:
    """Damage of moving one bit down, `kl[b-1] - kl[b]`. Positive when KL is convex."""
    return {key: row[f"kl_{b_from - 1:g}"] - row[f"kl_{b_from:g}"] for key, row in per_group.items()}


def gain_of_raising(per_group: dict[str, dict[str, float]], b_from: float = 6.0) -> dict[str, float]:
    """Benefit of moving one bit up, `kl[b] - kl[b+1]`."""
    return {key: row[f"kl_{b_from:g}"] - row[f"kl_{b_from + 1:g}"] for key, row in per_group.items()}


def dp_allocate(kl: dict[str, dict[int, float]], budget: int,
                levels: tuple[int, ...] = LEVELS) -> dict[str, int]:
    """Exact optimum of the separable problem, by dynamic programming over the bit budget."""
    groups = sorted(kl)
    best: dict[int, tuple[float, tuple[int, ...]]] = {0: (0.0, ())}
    for key in groups:
        nxt: dict[int, tuple[float, tuple[int, ...]]] = {}
        for spent, (cost, chosen) in best.items():
            for level in levels:
                total = spent + level
                if total > budget:
                    continue
                candidate = (cost + kl[key][level], chosen + (level,))
                if total not in nxt or candidate[0] < nxt[total][0]:
                    nxt[total] = candidate
        best = nxt
    if not best:
        raise ValueError("budget too small for the levels")
    cost, chosen = min(best.values(), key=lambda item: item[0])
    return dict(zip(groups, chosen))


def brute_force(kl: dict[str, dict[int, float]], budget: int,
                levels: tuple[int, ...] = LEVELS) -> dict[str, int]:
    """Every assignment, for instances small enough to enumerate. Test oracle only."""
    groups = sorted(kl)
    best_cost, best = math.inf, None
    for combo in product(levels, repeat=len(groups)):
        if sum(combo) > budget:
            continue
        cost = sum(kl[key][level] for key, level in zip(groups, combo))
        if cost < best_cost:
            best_cost, best = cost, combo
    if best is None:
        raise ValueError("budget too small for the levels")
    return dict(zip(groups, best))


def waterfill(cost: dict[str, float], budget: int, *, base: int = 6,
              levels: tuple[int, ...] = LEVELS) -> dict[str, int]:
    """The greedy rule: while bits are left to give up, lower the cheapest group first.

    `cost[g]` is the measured damage of moving `g` from `base` to `base-1`. For convex costs this
    greedy is optimal (exchange argument: if a dearer group is lowered while a cheaper one is not,
    swapping the two cannot increase the total).
    """
    chosen = {key: base for key in cost}
    remaining = sum(chosen.values()) - budget
    if remaining < 0:
        raise ValueError("budget above the starting point; use a raise rule instead")
    for key in sorted(cost, key=lambda k: cost[k]):
        if remaining <= 0:
            break
        lower = base - 1
        if lower in levels and remaining >= base - lower:
            chosen[key] = lower
            remaining -= base - lower
    if remaining > 0:
        raise ValueError("budget unreachable by lowering single steps")
    return chosen


def closed_form(kl: dict[str, dict[int, float]], budget: int) -> dict[str, float]:
    """The continuous relaxation: b_g = (log2(gamma_g A_g) - log2(lambda)) / gamma_g.

    `A_g, gamma_g` are fitted from the two measured margins around the base level:
    `cost = A(1 - 2**-gamma)` and `gain = cost / 2**gamma`.
    """
    params = {}
    for key, row in kl.items():
        cost = row[5] - row[6]          # damage of lowering: positive when convex
        gain = row[6] - row[7]          # benefit of raising
        if cost <= 0 or gain <= 0:
            params[key] = None
            continue
        gamma = math.log2(cost / gain)
        params[key] = (cost / (1.0 - 2.0 ** -gamma), gamma)
    active = [k for k, p in params.items() if p]
    if not active:
        raise ValueError("no group has a usable margin")

    def allocate(lam: float) -> dict[str, float]:
        return {k: (math.log2(params[k][0] * params[k][1]) - math.log2(lam)) / params[k][1]
                for k in active}

    lo, hi = 1e-12, 1e12
    for _ in range(200):
        mid = math.sqrt(lo * hi)
        if sum(allocate(mid).values()) > budget:
            lo = mid
        else:
            hi = mid
    out = allocate(math.sqrt(lo * hi))
    for key, param in params.items():
        if not param:
            out[key] = 6.0
    return out


def to_levels(continuous: dict[str, float], budget: int,
              levels: tuple[int, ...] = LEVELS) -> dict[str, int]:
    """Round the relaxation to legal levels, then repair the budget by the cheapest moves."""
    chosen = {key: min(levels, key=lambda lv: abs(lv - value)) for key, value in continuous.items()}
    while sum(chosen.values()) > budget:
        movable = [k for k in chosen if chosen[k] > min(levels)]
        if not movable:
            raise ValueError("cannot reach the budget")
        key = min(movable, key=lambda k: continuous[k])
        chosen[key] -= 1
    while sum(chosen.values()) < budget:
        movable = [k for k in chosen if chosen[k] < max(levels)]
        if not movable:
            break
        key = max(movable, key=lambda k: continuous[k])
        chosen[key] += 1
    return chosen


def predicted_kl(kl: dict[str, dict[int, float]], chosen: dict[str, int]) -> float:
    """First-order prediction: the sum of the per-group measured KL at the chosen levels."""
    return sum(kl[key][level] for key, level in chosen.items())


def naive_by_importance(kl: dict[str, dict[int, float]], budget: int) -> dict[str, int]:
    """The plausible-but-wrong rule: keep the groups that matter most (largest KL at 6)."""
    chosen = {key: 6 for key in kl}
    remaining = sum(chosen.values()) - budget
    for key in sorted(kl, key=lambda k: kl[k][6]):          # least important first
        if remaining <= 0:
            break
        chosen[key] = 5
        remaining -= 1
    if remaining > 0:
        raise ValueError("budget unreachable")
    return chosen
