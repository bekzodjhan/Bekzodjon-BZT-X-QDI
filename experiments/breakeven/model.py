"""WP-5: the break-even model, written as a formula with a sensitivity table.

A codec that saves bits costs time. The question a buyer asks is not "how many bits" but
"how slow may the encoder be before the bill goes up". That speed has a closed form:

    P_byte  = storage_usd_per_tb_month * 12 / 1e12 + passes * egress_usd_per_gb / 1e9
    delta   = (bits_rival - bits_bzt) / 8                     bytes saved per value
    budget  = delta * P_byte / (cpu_usd_per_core_hour / 3600) seconds of CPU we may spend
    v_be    = 8 / (8 / (v_rival * 1e6) + budget) / 1e6        MB/s

Two facts fall out of the algebra before any number is quoted:

* **the break-even speed is scale-free** — storage, egress and compute all scale with the sample
  count, so the speed at which the saving turns into a loss does not depend on how many
  satellites the customer has. Only the dollar amount does.
* **the rival's own speed barely matters** — `8/(v_rival*1e6)` is 0.08 % of the budget at
  zfp's 303 MB/s, so `v_be ~ delta * P_byte * 3600 / cpu_usd_per_core_hour / 1e6`.

The elasticities are exact: `v_be ~ cpu_price / (delta * P_byte)`, so +1 % on the CPU price
raises the bar by 1 %, and +1 % on the storage price lowers it by that price's share of
`P_byte` (43.4 % at the defaults).
"""
from __future__ import annotations

from experiments.bzt_ledger.cost import PRICES, WORKLOADS, annual_cost

BYTES_PER_TB = 1e12
BYTES_PER_GB = 1e9
BYTES_PER_MB = 1e6


def price_per_byte_year(prices: dict = PRICES) -> float:
    return (prices["storage_usd_per_tb_month"] * 12.0 / BYTES_PER_TB
            + prices["analytics_passes_per_year"] * prices["egress_usd_per_gb"] / BYTES_PER_GB)


def cpu_per_second(prices: dict = PRICES) -> float:
    return prices["cpu_usd_per_core_hour"] / 3600.0


def breakeven_mb_s(bits_bzt: float, bits_rival: float, rival_mb_s: float,
                   prices: dict = PRICES) -> float:
    """Encoder speed (MB/s) at which BZT's extra CPU exactly cancels its byte saving."""
    saved = (bits_rival - bits_bzt) / 8.0
    if saved <= 0:
        return 0.0
    budget_s = saved * price_per_byte_year(prices) / cpu_per_second(prices)
    rival_s = 8.0 / (rival_mb_s * BYTES_PER_MB)
    return 8.0 / (rival_s + budget_s) / BYTES_PER_MB


def saving_usd(bits_bzt: float, encode_mb_s: float, bits_rival: float, rival_mb_s: float,
               decode_mb_s: float = 118.6, workload: dict | None = None,
               prices: dict = PRICES) -> float:
    """Annual saving of BZT over the rival on one workload; negative below break-even."""
    workload = workload or WORKLOADS[0]
    mine = annual_cost(bits_bzt, encode_mb_s, decode_mb_s, workload, prices)
    rival = annual_cost(bits_rival, rival_mb_s, rival_mb_s, workload, prices)
    return rival["total_usd"] - mine["total_usd"]


def elasticity(bits_bzt: float, bits_rival: float, rival_mb_s: float, name: str,
               prices: dict = PRICES) -> float:
    """d ln v_be / d ln <name>, from the formula (finite difference with h = 1e-6)."""
    base = breakeven_mb_s(bits_bzt, bits_rival, rival_mb_s, prices)
    h = 1e-6
    if name in prices:
        bumped = dict(prices)
        bumped[name] = prices[name] * (1 + h)
        got = breakeven_mb_s(bits_bzt, bits_rival, rival_mb_s, bumped)
    elif name == "bits_rival":
        got = breakeven_mb_s(bits_bzt, bits_rival * (1 + h), rival_mb_s, prices)
    elif name == "bits_bzt":
        got = breakeven_mb_s(bits_bzt * (1 + h), bits_rival, rival_mb_s, prices)
    elif name == "rival_mb_s":
        got = breakeven_mb_s(bits_bzt, bits_rival, rival_mb_s * (1 + h), prices)
    else:
        raise KeyError(name)
    return ((got - base) / base) / h


def scenarios(bits_bzt: float, encode_mb_s: float, bits_rival: float, rival_mb_s: float,
              decode_mb_s: float = 118.6, prices: dict = PRICES) -> list[dict]:
    """The same codec on three customer sizes: the bar is the same, the dollars are not."""
    bar = breakeven_mb_s(bits_bzt, bits_rival, rival_mb_s, prices)
    rows = []
    for workload in WORKLOADS:
        mine = annual_cost(bits_bzt, encode_mb_s, decode_mb_s, workload, prices)
        rival = annual_cost(bits_rival, rival_mb_s, rival_mb_s, workload, prices)
        rows.append({
            "workload": workload["name"],
            "samples_per_year": mine["samples_per_year"],
            "bzt_usd": mine["total_usd"],
            "rival_usd": rival["total_usd"],
            "saving_usd": rival["total_usd"] - mine["total_usd"],
            "saving_percent": 100.0 * (rival["total_usd"] - mine["total_usd"]) / rival["total_usd"],
            "breakeven_mb_s": bar,
            "speed_headroom": encode_mb_s / bar,
        })
    return rows
