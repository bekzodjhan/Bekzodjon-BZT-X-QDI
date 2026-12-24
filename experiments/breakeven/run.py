"""WP-5 run: the break-even number, its sensitivity, three customer sizes, one figure."""
from __future__ import annotations

import json
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from experiments.breakeven import model  # noqa: E402
from experiments.bzt_ledger.cost import WORKLOADS  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
FIGURES = HERE.parents[1] / "docs" / "figures"
SPEEDS = (0.01, 0.03, 0.1, 0.25, 0.5, 1.0, 3.0, 10.0, 30.0, 100.0)


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    fast = json.loads((HERE.parent / "bzt_fast" / "results" / "cost_fast.json").read_text(encoding="utf-8"))
    bits_bzt = fast["bits"]["fast"]
    bits_rival = fast["bits"]["zfp"]
    rival_speed = fast["encode_mb_s"]["zfp"]
    my_speed = fast["encode_mb_s"]["fast"]
    my_decode = fast["decode_mb_s"]["fast"]

    bar = model.breakeven_mb_s(bits_bzt, bits_rival, rival_speed)
    state = {
        "inputs": {"bits_bzt": bits_bzt, "bits_rival": bits_rival,
                   "rival_mb_s": rival_speed, "bzt_mb_s": my_speed, "bzt_decode_mb_s": my_decode},
        "pinned_breakeven_mb_s": fast["breakeven_mb_s"],
        "breakeven_mb_s": bar,
        "reproduces_pinned": bool(abs(bar - fast["breakeven_mb_s"]) < 1e-4),
        "price_per_byte_year": model.price_per_byte_year(),
        "storage_share_of_price": 23.0 * 12 / 1e12 / model.price_per_byte_year(),
        "elasticity": {name: model.elasticity(bits_bzt, bits_rival, rival_speed, name)
                       for name in ("storage_usd_per_tb_month", "egress_usd_per_gb",
                                    "cpu_usd_per_core_hour", "analytics_passes_per_year",
                                    "bits_rival", "bits_bzt", "rival_mb_s")},
        "scenarios": model.scenarios(bits_bzt, my_speed, bits_rival, rival_speed, my_decode),
        "curve": [],
    }

    fig, ax = plt.subplots(figsize=(8, 4.5))
    for workload in WORKLOADS:
        ys = [model.saving_usd(bits_bzt, s, bits_rival, rival_speed, my_decode, workload)
              for s in SPEEDS]
        state["curve"].append({"workload": workload["name"], "speeds": list(SPEEDS), "saving_usd": ys})
        ax.plot(SPEEDS, ys, "o-", ms=4, label=workload["name"])
    ax.axvline(bar, color="crimson", ls="--", lw=1.4, label=f"break-even {bar:.3f} MB/s")
    ax.axvline(my_speed, color="black", ls=":", lw=1.2, label=f"bzt_fast {my_speed:.2f} MB/s")
    ax.set_xscale("log")
    ax.set_xlabel("BZT encoder speed (MB/s)")
    ax.set_ylabel("annual saving vs zfp (USD)")
    ax.set_title("One bar, three customers: break-even is scale-free, the dollars are not")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(FIGURES / "bzt_breakeven.png", dpi=150)

    (RESULTS / "breakeven.json").write_text(json.dumps(state, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in state.items() if k != "curve"}, indent=2))
    print("->", RESULTS / "breakeven.json", "and", FIGURES / "bzt_breakeven.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
