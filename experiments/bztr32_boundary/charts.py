"""Figures for the boundary experiment.

    python3 -m experiments.bztr32_boundary.charts

`fig_layout` is a schematic; the other two read results/*.csv|json only.
"""
from __future__ import annotations

import csv
import json
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

from . import boundary as B  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
FIGURES = HERE.parents[1] / "docs" / "figures"

COLOUR = {"bf16": "#F59E0B", "f32": "#2563EB", "posit32": "#8B5CF6",
          "bztr32": "#10B981", "f64": "#334155"}
LABEL = {"bf16": "bfloat16 (2 B)", "f32": "binary32 (4 B)", "posit32": "posit32 (4 B)",
         "bztr32": "BZT-R32 (4 B)", "f64": "binary64 (8 B)"}
INK = "#12142B"


def _rows(name: str) -> list[dict]:
    with (RESULTS / name).open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _cell(ax, x, y, w, h, text, colour, ink="white", size=8):
    ax.add_patch(Rectangle((x, y), w, h, facecolor=colour, edgecolor="white", linewidth=0.8))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            color=ink, fontsize=size, family="DejaVu Sans")


def fig_layout() -> str:
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(15.5, 5.4), gridspec_kw={"width_ratios": [2.2, 1]})
    ax.set_xlim(-0.5, 32.5)
    ax.set_ylim(-1.1, 4.0)
    ax.axis("off")

    rows = [
        ("binary32", [(0, "S", "#94A3B8"), (1, "exponent  (8)", "#2563EB"),
                      (9, "significand of f  (23)", "#93C5FD")]),
        ("BZT-R32", [(0, "side", "#10B981"), (1, "exponent of d  (8)", "#2563EB"),
                     (9, "significand of d = min(f, 1−f)  (23)", "#6EE7B7")]),
        ("decoder", [(0, "side = 0 → f = d", "#E2E8F0"), (16, "side = 1 → f = 1 − d", "#E2E8F0")]),
    ]
    for i, (name, cells) in enumerate(rows):
        y = 2.1 - i * 1.05
        ax.text(-0.4, y + 0.3, name, ha="right", va="center", fontsize=11,
                color=INK, fontweight="bold")
        for start, label, colour in cells:
            if name == "decoder":
                _cell(ax, start, y, 16, 0.62, label, colour, ink=INK, size=9)
            else:
                width = 1 if start == 0 else (8 if "8" in label else 23)
                _cell(ax, start, y, width, 0.62, "" if width == 1 else label, colour,
                      ink="white" if width > 2 else INK, size=9 if width > 2 else 8)
                if width == 1:
                    ax.text(start + 0.5, y + 0.78, label, ha="center", va="bottom",
                            fontsize=7.5, color=INK)

    ax.annotate("", xy=(32, -0.62), xytext=(0, -0.62),
                arrowprops=dict(arrowstyle="<->", color="#94A3B8", lw=1))
    ax.text(16, -0.78, "32 bits: both formats, both 4 bytes, same throughput class",
            ha="center", va="top", fontsize=9, color="#64748B")
    ax.text(0, 3.72, "Same width, different question", fontsize=15,
            color=INK, fontweight="bold")
    ax.text(0, 3.34, "binary32 keeps f and loses the small difference; "
                     "BZT-R32 keeps the difference itself",
            fontsize=9.5, color="#475569")

    ax2.set_title("bits of u kept at u = 1e−7, f = 1 − 1e−7", fontsize=10, color=INK)
    names = ["f32", "posit32", "bztr32"]
    vals = [B.theory_bits("f32", np.array([1e-7]))[0],
            B.theory_bits("posit32", np.array([1e-7]))[0], 24.0]
    bars = ax2.bar([LABEL[n] for n in names], vals, color=[COLOUR[n] for n in names], width=0.6)
    for bar, v in zip(bars, vals):
        ax2.text(bar.get_x() + bar.get_width() / 2, v + 0.5, f"{v:.1f}", ha="center",
                 fontsize=10, color=INK, fontweight="bold")
    ax2.set_ylabel("bits on u", color=INK)
    ax2.set_ylim(0, 29)
    ax2.tick_params(axis="x", labelsize=8, rotation=12)
    for s in ("top", "right"):
        ax2.spines[s].set_visible(False)
    ax2.axhline(24, color="#10B981", ls=":", lw=1)
    ax2.text(0.02, 21.0, "BZT-R32 floor: 24 bits at every u",
             fontsize=8, color="#10B981", transform=ax2.transAxes)

    fig.tight_layout()
    out = FIGURES / "bztr32_layout.png"
    fig.savefig(out, dpi=180, facecolor="white")
    plt.close(fig)
    return str(out)


def fig_boundary() -> str:
    sweep = _rows("sweep.csv")
    real = _rows("boundary.csv")
    meta = json.loads((RESULTS / "boundary.json").read_text(encoding="utf-8"))
    u = np.array([float(r["u"]) for r in sweep])
    order = np.argsort(-u)
    u = u[order]

    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(15.5, 6.0), gridspec_kw={"width_ratios": [2.0, 1]})
    grid = np.logspace(-9, -0.2, 200)
    for fmt in ("bf16", "f32", "posit32", "bztr32"):
        ax.plot(grid, B.theory_bits(fmt, grid), ls="--", lw=1, color=COLOUR[fmt], alpha=0.5)
        vals = np.array([float(r[fmt]) for r in sweep])[order]
        ax.plot(u, vals, "o", ms=4, color=COLOUR[fmt])
        ax.plot([], [], "o", color=COLOUR[fmt], label=LABEL[fmt])

    near = [r for r in real if float(r["u_median"]) < 0.05]
    for fmt in ("f32", "bztr32"):
        xs = [max(float(r["u_median"]), 1e-9) for r in near]
        ys = [float(r[f"{fmt}_bits_median"]) for r in near]
        ax.scatter(xs, ys, s=110, facecolor="none", edgecolor=COLOUR[fmt], linewidth=1.6, zorder=5)

    ax.set_xscale("log")
    ax.set_xlabel("u = min(f, 1 − f)   (distance to the nearer boundary)", color=INK)
    ax.set_ylabel("bits of u the format kept", color=INK)
    ax.set_title("dots: measured · dashed: one-ulp bound · rings: real channels",
                 fontsize=10, color=INK)
    ax.set_ylim(-1, 30)
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8, loc="upper right", frameon=False)
    ax.text(1.2e-8, 26.5, "BZT-R32 holds 24 bits at every u", fontsize=8.5, color="#10B981")
    ax.text(1.2e-8, 3.0, "binary32 loses one bit per halving of u", fontsize=8.5, color="#2563EB")

    head = meta["headline"]
    groups = ["near", "mid"]
    width = 0.2
    fmts = ["bf16", "f32", "posit32", "bztr32"]
    for i, fmt in enumerate(fmts):
        xs = np.arange(len(groups)) + (i - 1.5) * width
        ax2.bar(xs, [head[g][fmt] for g in groups], width=width * 0.9, color=COLOUR[fmt],
                label=LABEL[fmt])
    ax2.set_xticks(np.arange(len(groups)),
                   [f"u < 0.05\n({head['near_boundary_channels']} ch)",
                    f"u ≥ 0.05\n({head['mid_range_channels']} ch)"], fontsize=9)
    ax2.set_ylabel("median bits on u", color=INK)
    ax2.set_title("real fractions, 6 objects", fontsize=10, color=INK)
    ax2.set_ylim(0, 30)
    ax2.grid(axis="y", alpha=0.25)
    ax2.legend(fontsize=7.5, frameon=False, loc="upper left")
    for s in ("top", "right"):
        ax2.spines[s].set_visible(False)

    fig.tight_layout()
    out = FIGURES / "bztr32_boundary.png"
    fig.savefig(out, dpi=180, facecolor="white")
    plt.close(fig)
    return str(out)


def fig_map() -> str:
    """Which format is the cheapest one that meets a (u, required-bits) budget."""
    u = np.logspace(-9, -0.3, 400)
    req = np.linspace(0, 30, 300)
    U, R = np.meshgrid(u, req)
    choice = np.full(U.shape, 3)                       # 3 = binary64
    choice = np.where((np.log2(U) + 27 >= R) & (U > 0.031), 2, choice)   # posit32
    choice = np.where((U <= 0.031) & (R <= 24), 1, choice)               # BZT-R32
    choice = np.where(np.log2(U) + 8 >= R, 0, choice)                    # bfloat16

    fig, ax = plt.subplots(figsize=(11.5, 6.4))
    cmap = matplotlib.colors.ListedColormap([COLOUR["bf16"], COLOUR["bztr32"],
                                             COLOUR["posit32"], COLOUR["f64"]])
    ax.pcolormesh(U, R, choice, cmap=cmap, vmin=-0.5, vmax=3.5, shading="nearest", alpha=0.55)
    ax.set_xscale("log")
    ax.set_xlabel("u = min(f, 1 − f)", color=INK)
    ax.set_ylabel("bits of u the application needs", color=INK)
    ax.set_title("Four bytes is enough almost everywhere; which four bytes depends on u",
                 fontsize=11, color=INK)
    ax.axvline(0.031, color=INK, lw=1.4, ls="--")
    ax.text(0.036, 27.4, "measured crossover: u ≈ 0.03\n(posit32 wins above, BZT-R32 below)",
            fontsize=8.5, color=INK)
    handles = [Rectangle((0, 0), 1, 1, color=COLOUR[k], alpha=0.55)
               for k in ("bf16", "bztr32", "posit32", "f64")]
    ax.legend(handles, ["bfloat16 — 2 B", "BZT-R32 — 4 B", "posit32 — 4 B", "binary64 — 8 B"],
              loc="upper left", fontsize=9, frameon=False, title="cheapest sufficient format")
    ax.set_xlim(1e-9, 0.5)
    ax.set_ylim(0, 30)
    ax.grid(alpha=0.2)
    fig.tight_layout()
    out = FIGURES / "bztr32_decision_map.png"
    fig.savefig(out, dpi=180, facecolor="white")
    plt.close(fig)
    return str(out)


def main() -> int:
    FIGURES.mkdir(parents=True, exist_ok=True)
    for fn in (fig_layout, fig_boundary, fig_map):
        print("wrote", fn())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
