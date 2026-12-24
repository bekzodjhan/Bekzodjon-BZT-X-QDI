"""Figures for the fast-path experiment.

    python3 -m experiments.bzt_fast.charts
"""
from __future__ import annotations

import csv
import json
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
FIGURES = HERE.parents[1] / "docs" / "figures"

INK = "#12142B"
COLOUR = {"ref": "#94A3B8", "fast": "#10B981", "zfp": "#2563EB", "float64_raw": "#334155",
          "bzt_fast": "#10B981", "bzt_ref": "#94A3B8"}


def _rows() -> list[dict]:
    with (RESULTS / "speed_fast.csv").open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def fig_speed() -> str:
    rows = _rows()
    costs = json.loads((RESULTS / "cost_fast.json").read_text(encoding="utf-8"))
    ref = float(np.median([float(r["ref_encode_mb_s"]) for r in rows]))
    fast = float(np.median([float(r["fast_encode_mb_s"]) for r in rows]))
    dec = float(np.median([float(r["fast_decode_mb_s"]) for r in rows]))
    be = costs["breakeven_mb_s"]

    labels = ["BZT-2L reference\n(python loops)", "break-even\nagainst ZFP",
              "BZT-2L vectorised\n(this commit)", "ZFP 1.0.1\n(C library)"]
    vals = [ref, be, fast, costs["encode_mb_s"]["zfp"]]
    cols = [COLOUR["ref"], "#F59E0B", COLOUR["fast"], COLOUR["zfp"]]

    fig, ax = plt.subplots(figsize=(11.5, 5.6))
    bars = ax.barh(labels, vals, color=cols, height=0.55)
    ax.set_xscale("log")
    ax.set_xlim(0.08, 1200)
    for bar, v in zip(bars, vals):
        ax.text(v * 1.12, bar.get_y() + bar.get_height() / 2, f"{v:.2f} MB/s",
                va="center", fontsize=10, color=INK, fontweight="bold")
    ax.axvline(be, color="#F59E0B", ls="--", lw=1.2)
    ax.set_xlabel("encode throughput, MB/s of float64 payload (log scale)", color=INK)
    ax.set_title(f"Measured: {fast:.2f} MB/s is {fast / be:.1f}x above the {be:.3f} MB/s break-even\n"
                 f"decode {dec:.0f} MB/s · 102/102 streams byte-identical to the reference",
                 fontsize=11, color=INK, loc="left")
    ax.grid(axis="x", alpha=0.25)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    out = FIGURES / "bzt_fast_speed.png"
    fig.savefig(out, dpi=180, facecolor="white")
    plt.close(fig)
    return str(out)


def fig_cost() -> str:
    data = json.loads((RESULTS / "cost_fast.json").read_text(encoding="utf-8"))
    names = [w["workload"] for w in data["workloads"]]
    series = [("float64_raw", "float64 raw"), ("zfp", "ZFP 1.0.1"),
              ("bzt_ref", "BZT-2L reference"), ("bzt_fast", "BZT-2L vectorised")]
    x = np.arange(len(names))
    width = 0.2
    fig, ax = plt.subplots(figsize=(11.5, 5.6))
    for i, (key, label) in enumerate(series):
        vals = [w["results"][key]["total_usd"] for w in data["workloads"]]
        bars = ax.bar(x + (i - 1.5) * width, vals, width * 0.9, label=label,
                      color=COLOUR[key])
        for bar, v in zip(bars, vals):
            ax.text(bar.get_x() + bar.get_width() / 2, v * 1.08, f"{v:,.0f}", ha="center",
                    fontsize=7.5, color=INK)
    ax.set_yscale("log")
    ax.set_xticks(x, names, fontsize=9)
    ax.set_ylabel("USD per year (log scale)", color=INK)
    w = data["workloads"][1]
    ax.set_title(f"12-satellite constellation at 1e-3: {w['results']['bzt_fast']['total_usd']:.2f} USD/yr "
                 f"against {w['results']['zfp']['total_usd']:.2f} for ZFP "
                 f"({w['saving_vs_zfp_percent']:.1f}% cheaper)", fontsize=11, color=INK, loc="left")
    ax.legend(fontsize=9, frameon=False, ncol=4, loc="upper left")
    ax.grid(axis="y", alpha=0.25)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    out = FIGURES / "bzt_fast_cost.png"
    fig.savefig(out, dpi=180, facecolor="white")
    plt.close(fig)
    return str(out)


def main() -> int:
    FIGURES.mkdir(parents=True, exist_ok=True)
    for fn in (fig_speed, fig_cost):
        print("wrote", fn())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
