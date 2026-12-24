"""What the bytes cost, in dollars, for a stated workload and stated prices.

Compression ratios are not a business result; a bill is. This module turns the measured
bits-per-value and MB/s into an annual cost with every input written down, so the answer
can be argued with instead of believed:

    storage     bytes/year at steady state x $/TB-month x 12
    egress      analytics passes per year x bytes/year x $/GB
    compute     encode once + decode per pass, at the measured throughput, x $/core-hour

The prices are public list prices (S3 Standard, S3 egress, a small cloud instance),
recorded here as defaults and meant to be replaced with the reader's own contract. Nothing
in the model is fitted to the result: every number is either a price, a measured
throughput, or the workload definition.

The interesting output is `breakeven_encode_mb_s`: because encode cost scales with samples
and storage scales with bytes, a faster encoder trades directly against the storage saving.
That single number is the engineering target a compiled kernel has to beat.
"""
from __future__ import annotations

PRICES = {
    "storage_usd_per_tb_month": 23.0,
    "egress_usd_per_gb": 0.09,
    "cpu_usd_per_core_hour": 0.048,
    "retention_months": 12,
    "analytics_passes_per_year": 4,
}

WORKLOADS = [
    {"name": "one satellite, housekeeping", "satellites": 1, "channels": 48, "hz": 1.0},
    {"name": "constellation of 12", "satellites": 12, "channels": 48, "hz": 1.0},
    {"name": "fleet of 100, 10 Hz", "satellites": 100, "channels": 48, "hz": 10.0},
]

SECONDS_PER_YEAR = 365 * 24 * 3600
BYTES_PER_TB = 1e12
BYTES_PER_GB = 1e9


def samples_per_year(workload: dict) -> float:
    """Samples per single channel per year; storage is reported per channel-set below."""
    return workload["hz"] * SECONDS_PER_YEAR


def annual_cost(bits_per_value: float, encode_mb_s: float, decode_mb_s: float,
                workload: dict, prices: dict = PRICES) -> dict:
    """Annual cost of keeping one year of this workload in one codec."""
    samples = samples_per_year(workload) * workload["channels"] * workload["satellites"]
    bytes_year = samples * bits_per_value / 8.0
    stored_bytes = bytes_year * prices["retention_months"] / 12.0
    storage = stored_bytes / BYTES_PER_TB * prices["storage_usd_per_tb_month"] * 12.0
    passes = prices["analytics_passes_per_year"]
    egress = passes * bytes_year / BYTES_PER_GB * prices["egress_usd_per_gb"]
    payload_mb = samples * 8.0 / 1e6                    # encoding sees the raw float64 payload
    encode_h = payload_mb / encode_mb_s / 3600.0 if encode_mb_s else float("inf")
    decode_h = passes * samples * bits_per_value / 8.0 / 1e6 / decode_mb_s / 3600.0
    compute = (encode_h + decode_h) * prices["cpu_usd_per_core_hour"]
    return {"bits_per_value": bits_per_value, "samples_per_year": samples,
            "bytes_per_year": bytes_year, "bytes_per_year_tb": bytes_year / BYTES_PER_TB,
            "storage_usd": storage, "egress_usd": egress, "compute_usd": compute,
            "total_usd": storage + egress + compute,
            "storage_share": storage / (storage + egress + compute) if storage + egress + compute else 0.0}


def breakeven_encode_mb_s(bzt_bits: float, rival_bits: float, rival_encode_mb_s: float,
                          rival_decode_mb_s: float, bzt_decode_mb_s: float,
                          prices: dict = PRICES) -> float:
    """Encoder speed at which BZT's extra CPU equals its storage+egress saving.

    Per sample, BZT is cheaper on bytes and dearer on time. Solving
        (b_rival - b_bzt)/8 * price_per_byte_year == dt * cpu_price
    for dt gives the encoder budget; dt = 8 B / (speed in B/s).
    """
    saved_bytes = max(rival_bits - bzt_bits, 0.0) / 8.0
    price_per_byte_year = (prices["storage_usd_per_tb_month"] * 12.0 / BYTES_PER_TB
                           + prices["analytics_passes_per_year"] * prices["egress_usd_per_gb"] / BYTES_PER_GB)
    budget_usd = saved_bytes * price_per_byte_year
    cpu_per_second = prices["cpu_usd_per_core_hour"] / 3600.0
    budget_seconds = budget_usd / cpu_per_second
    t_rival = 8.0 / (rival_encode_mb_s * 1e6) if rival_encode_mb_s else 0.0
    t_bzt_allowed = t_rival + budget_seconds
    if t_bzt_allowed <= 0:
        return float("inf")
    return 8.0 / t_bzt_allowed / 1e6


def net_saving_curve(bzt_bits: float, rival_bits: float, rival_encode_mb_s: float,
                     rival_decode_mb_s: float, bzt_decode_mb_s: float,
                     speeds=(0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 5.0, 10.0, 50.0, 200.0),
                     workload: dict = None, prices: dict = PRICES) -> list[dict]:
    """Annual saving of BZT over its rival as a function of the BZT encoder speed."""
    workload = workload or WORKLOADS[0]
    rival = annual_cost(rival_bits, rival_encode_mb_s, rival_decode_mb_s, workload, prices)
    rows = []
    for speed in speeds:
        mine = annual_cost(bzt_bits, speed, bzt_decode_mb_s, workload, prices)
        rows.append({"encode_mb_s": speed, "bzt_total_usd": mine["total_usd"],
                     "rival_total_usd": rival["total_usd"],
                     "saving_usd": rival["total_usd"] - mine["total_usd"],
                     "saving_percent": 100.0 * (1.0 - mine["total_usd"] / rival["total_usd"])})
    return rows
