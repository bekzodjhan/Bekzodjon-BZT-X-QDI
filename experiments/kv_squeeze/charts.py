"""One figure: quality against bits per cached value, for every store measured.

    python3 -m experiments.kv_squeeze.charts
"""
from __future__ import annotations

import csv
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
FIGURES = HERE.parents[1] / "docs" / "figures"
INK = "#12142B"
MARK = {"bf16": "s", "int8": "^", "int6": "v", "int4": "D", "flat": "o", "bzt": "X"}
COLOUR = {"bf16": "#94A3B8", "int8": "#2563EB", "int6": "#0EA5E9", "int4": "#F59E0B",
          "flat": "#10B981", "bzt": "#DC2626"}


def load() -> list[dict]:
    with (RESULTS / "quality.csv").open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def fig_quality() -> str:
    rows = load()
    fig, ax = plt.subplots(figsize=(9.6, 6.2))
    for tokens, marker_scale in ((512, 1.0), (1024, 0.55)):
        sel = [r for r in rows if int(r["tokens"]) == tokens]
        for store in ("bf16", "int8", "int6", "int4", "bzt", "flat"):
            pts = [r for r in sel if r["store"] == store]
            if not pts:
                continue
            xs = [float(p["bits_per_value"]) for p in pts]
            ys = [max(float(p["kl_mean"]), 1e-7) for p in pts]
            order = sorted(range(len(xs)), key=lambda i: xs[i])
            line = "--" if tokens == 1024 else "-"
            ax.plot([xs[i] for i in order], [ys[i] for i in order], line,
                    marker=MARK[store], ms=7 * marker_scale, color=COLOUR[store],
                    label=f"{store} ({tokens} tokens)", lw=1.6)
            if store == "flat":
                for i in order:
                    ax.annotate(f"{float(pts[i]['tolerance']):.0e}"
                                if float(pts[i]['tolerance']) else "",
                                (xs[i], ys[i]), textcoords="offset points",
                                xytext=(6, -12), fontsize=8, color=COLOR_FIX)
    ax.set_yscale("log")
    ax.set_xlabel("bits per cached value (bytes the cache really pays)", color=INK)
    ax.set_ylabel("mean per-token KL to the exact model (lower is better)", color=INK)
    ax.set_title("GPT-2 124M KV cache: quality per bit, full forward pass per point\n"
                 "flat mode reaches the same KL as the hull codec four bits cheaper",
                 fontsize=10.5, color=INK, loc="left")
    ax.grid(alpha=0.25, which="both")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.legend(fontsize=8.5, frameon=False, ncols=2)
    fig.tight_layout()
    out = FIGURES / "kv_quality_per_bit.png"
    fig.savefig(out, dpi=180, facecolor="white")
    plt.close(fig)
    return str(out)


COLOR_FIX = "#64748B"


def main() -> int:
    FIGURES.mkdir(parents=True, exist_ok=True)
    print("wrote", fig_quality())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
