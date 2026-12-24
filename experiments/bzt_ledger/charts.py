"""Figures for the BZT ledger: one architecture schematic and four measured curves.

    python3 -m experiments.bzt_ledger.charts

Everything except the schematic is read from results/*.json|csv, so a figure cannot show a
number that the ledger did not produce.
"""
from __future__ import annotations

import csv
import json
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
FIGURES = HERE.parents[1] / "docs" / "figures"

COLOUR = {"bzt2l": "#10B981", "zfp_fixed_accuracy": "#2563EB", "zfp_fixed_rate": "#6366F1",
          "uint16+lzma6": "#F59E0B", "float32+lzma6": "#334155"}
LABEL = {"bzt2l": "BZT-2L", "zfp_fixed_accuracy": "ZFP (fixed accuracy)",
         "zfp_fixed_rate": "ZFP (fixed rate)", "uint16+lzma6": "uint16 + LZMA-6",
         "float32+lzma6": "float32 + LZMA-6"}
INK = "#12142B"


def _rows(name: str) -> list[dict]:
    with (RESULTS / name).open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _num(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return float("nan")


# ------------------------------------------------------------------ schematic

def fig_pipeline() -> pathlib.Path:
    fig, ax = plt.subplots(figsize=(10.5, 4.2))
    ax.set_xlim(0, 10.5)
    ax.set_ylim(0, 4.2)
    ax.axis("off")

    boxes = [
        (0.15, 2.55, 1.55, 1.0, "sensor\nchannels", "#E0E7FF",
         "X Y Z VX VY VZ\n+ Bz Np Vsw Pdyn"),
        (2.05, 2.55, 1.95, 1.0, "BZT-2L layer 1\nhull code", "#D1FAE5",
         "1 side bit + 5-bit exponent\n+ m mantissa of d"),
        (2.05, 1.05, 1.95, 1.0, "layer 2\nresidual fixup", "#D1FAE5",
         "only values that\nbroke the bound"),
        (4.35, 2.55, 1.75, 1.0, "container\none object", "#FEF3C7",
         "all channels together,\nheader + payload"),
        (6.45, 2.55, 1.65, 1.0, "backend\nLZMA-6 / zstd", "#FEE2E2",
         "one pass over\nthe whole object"),
        (8.45, 2.55, 1.75, 1.0, "store + downlink", "#DBEAFE",
         "5.3 bits/value\nvs 64 for float64"),
    ]
    for x, y, w, h, title, face, sub in boxes:
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.06",
                                    facecolor=face, edgecolor=INK, linewidth=1.2))
        ax.text(x + w / 2, y + h * 0.66, title, ha="center", va="center",
                fontsize=9, weight="bold", color=INK)
        ax.text(x + w / 2, y + h * 0.26, sub, ha="center", va="center",
                fontsize=7, color="#3F4254")

    arrows = [((1.70, 3.05), (2.05, 3.05)), ((4.00, 3.05), (4.35, 3.05)),
              ((4.00, 1.55), (4.35, 2.62)), ((6.10, 3.05), (6.45, 3.05)),
              ((8.10, 3.05), (8.45, 3.05))]
    for start, end in arrows:
        ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=13,
                                     color=INK, linewidth=1.3))

    ax.text(5.25, 0.55, "accuracy knob: one tolerance per object -> worst-case error is bounded by construction",
            ha="center", fontsize=8.5, style="italic", color="#3F4254")
    ax.add_patch(FancyArrowPatch((3.02, 1.05), (3.02, 0.75), arrowstyle="-|>",
                                 mutation_scale=10, color="#10B981", linewidth=1.2))
    ax.text(0.15, 3.85, "BZT-2L pipeline: where the bytes go", fontsize=12, weight="bold", color=INK)
    ax.text(0.15, 1.95, "decode path\n99 MB/s", fontsize=8, color="#10B981", weight="bold")
    ax.text(8.45, 1.95, "encode path\n0.23 MB/s (Python)\nbreak-even 0.26 MB/s",
            fontsize=8, color="#B91C1C", weight="bold")

    out = FIGURES / "bzt_pipeline.png"
    fig.tight_layout()
    fig.savefig(out, dpi=170)
    plt.close(fig)
    return out


# -------------------------------------------------------------- rate-accuracy

def fig_rate_accuracy() -> pathlib.Path:
    rows = _rows("ledger.csv")
    objects = sorted({r["object"] for r in rows})
    fig, axes = plt.subplots(2, 3, figsize=(11.5, 6.6), sharey=True)
    for ax, obj in zip(axes.ravel(), objects):
        for method, colour in COLOUR.items():
            pts = sorted((_num(r["worst_err_rel_span"]), _num(r["bits_per_value"]))
                         for r in rows
                         if r["object"] == obj and r["method"] == method
                         and r["worst_err_rel_span"] not in ("", "None"))
            pts = [(e, b) for e, b in pts if e > 0]
            if not pts:
                continue
            marker = "o" if method == "bzt2l" else ("s" if "zfp" in method else "^")
            style = "-" if method != "zfp_fixed_rate" else "--"
            ax.plot(*zip(*pts), marker + style, ms=6 if method == "bzt2l" else 4.5, lw=1.5,
                    color=colour, label=LABEL[method], alpha=0.95)
        ax.set_xscale("log")
        ax.set_title(obj, fontsize=10, weight="bold", color=INK)
        ax.grid(alpha=0.25, which="both")
        ax.axhline(64, color="#94A3B8", lw=0.8, ls="--")
        ax.text(1e-6, 60, "float64", fontsize=6.5, color="#64748B")
    for ax in axes[1]:
        ax.set_xlabel("worst-case error / channel span")
    for ax in axes[:, 0]:
        ax.set_ylabel("bits per value stored")
    axes[0, 0].legend(fontsize=6.8, frameon=False, loc="upper right")
    fig.suptitle("Rate-accuracy: bits needed to reach an error, on real data",
                 fontsize=12, weight="bold", color=INK)
    out = FIGURES / "bzt_rate_accuracy.png"
    fig.tight_layout()
    fig.savefig(out, dpi=160)
    plt.close(fig)
    return out


# ------------------------------------------------------------------- frontier

def fig_pareto() -> pathlib.Path:
    rows = _rows("speed.csv")
    fig, ax = plt.subplots(figsize=(8.4, 5.0))
    for codec, colour in (("bzt2l", "#10B981"), ("zfp", "#2563EB"),
                          ("lzma6", "#F59E0B"), ("brotli11", "#8B5CF6"),
                          ("zstd19", "#64748B")):
        pts = [(_num(r["encode_mb_s"]), _num(r["bits_per_value"])) for r in rows
               if r["codec"] == codec]
        pts = [p for p in pts if p[0] == p[0]]
        if not pts:
            continue
        ax.scatter(*zip(*pts), s=52, color=colour,
                   label={"bzt2l": "BZT-2L", "zfp": "ZFP", "lzma6": "float32+LZMA-6",
                          "brotli11": "float32+brotli-11", "zstd19": "float32+zstd-19"}[codec],
                   alpha=0.9, edgecolor="white", linewidth=0.6)
    ax.set_xscale("log")
    ax.set_xlabel("encoder throughput  (MB/s of float64 payload, log scale)")
    ax.set_ylabel("bits per value stored")
    ax.set_title("The trade we are actually making: smaller files, slower encoder")
    ax.grid(alpha=0.25, which="both")
    ax.annotate("better", xy=(0.93, 0.10), xytext=(0.72, 0.22), fontsize=9,
                color="#10B981", weight="bold",
                arrowprops=dict(arrowstyle="-|>", color="#10B981", lw=1.4))
    ax.legend(frameon=False, fontsize=8.5, loc="upper left")
    out = FIGURES / "bzt_pareto.png"
    fig.tight_layout()
    fig.savefig(out, dpi=160)
    plt.close(fig)
    return out


# ---------------------------------------------------------------------- cost

def fig_cost() -> pathlib.Path:
    data = json.loads((RESULTS / "cost.json").read_text(encoding="utf-8"))
    labels = ["float64_raw", "float32+lzma6", "uint16+lzma6", "zfp", "bzt2l"]
    pretty = {"float64_raw": "float64 raw", "float32+lzma6": "float32+LZMA",
              "uint16+lzma6": "uint16+LZMA", "zfp": "ZFP", "bzt2l": "BZT-2L"}
    colours = {"float64_raw": "#CBD5E1", "float32+lzma6": "#334155",
               "uint16+lzma6": "#F59E0B", "zfp": "#2563EB", "bzt2l": "#10B981"}
    workloads = data["workloads"]
    fig, ax = plt.subplots(figsize=(9.4, 4.8))
    width = 0.16
    for i, label in enumerate(labels):
        vals = [w["results"].get(label, {}).get("total_usd", 0.0) for w in workloads]
        xs = [j + (i - 2) * width for j in range(len(workloads))]
        ax.bar(xs, vals, width=width, color=colours[label], label=pretty[label],
               edgecolor="white", linewidth=0.5)
        for x, v in zip(xs, vals):
            if v:
                ax.text(x, v * 1.06, f"{v:,.0f}", ha="center", fontsize=6.5, color=INK)
    ax.set_yscale("log")
    ax.set_xticks(range(len(workloads)))
    ax.set_xticklabels([f"{w['workload']['name']}\n"
                        f"{w['workload']['satellites']}x{w['workload']['channels']}ch @ {w['workload']['hz']} Hz"
                        for w in workloads], fontsize=8)
    ax.set_ylabel("annual cost, USD (log scale)")
    ax.set_title("Annual cost at 1e-3 error: storage + egress + measured CPU time")
    ax.legend(frameon=False, fontsize=8, ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.22))
    ax.grid(alpha=0.25, axis="y", which="both")
    out = FIGURES / "bzt_cost.png"
    fig.tight_layout()
    fig.savefig(out, dpi=160)
    plt.close(fig)
    return out


# ----------------------------------------------------------------- break-even

def fig_breakeven() -> pathlib.Path:
    data = json.loads((RESULTS / "cost.json").read_text(encoding="utf-8"))
    be = data["breakeven"]
    curve = be["net_saving_curve"]
    xs = [c["encode_mb_s"] for c in curve]
    ys = [c["saving_percent"] for c in curve]
    fig, ax = plt.subplots(figsize=(8.6, 4.8))
    ax.plot(xs, ys, "o-", color="#10B981", lw=1.8, ms=5, label="BZT-2L vs ZFP, total annual cost")
    ax.axhline(0, color="#B91C1C", lw=1.0, ls="--")
    ax.axvline(be["breakeven_encode_mb_s"], color="#B91C1C", lw=1.2, ls=":")
    ax.text(be["breakeven_encode_mb_s"] * 1.08, min(ys) * 0.55,
            f"break-even {be['breakeven_encode_mb_s']:.2f} MB/s", fontsize=8.5, color="#B91C1C")
    ax.axvline(be["bzt_encode_mb_s_measured"], color="#334155", lw=1.2, ls=":")
    ax.text(be["bzt_encode_mb_s_measured"] * 0.9, max(ys) * 0.95,
            f"Python reference {be['bzt_encode_mb_s_measured']:.2f} MB/s",
            fontsize=8.5, color="#334155", ha="right")
    ax.set_xscale("log")
    ax.set_xlabel("BZT-2L encoder throughput  (MB/s, log scale)")
    ax.set_ylabel("annual saving vs ZFP  (%)")
    ax.set_title("How fast must the encoder be before the smaller file pays for itself?")
    ax.grid(alpha=0.25, which="both")
    ax.legend(frameon=False, fontsize=8.5, loc="lower right")
    out = FIGURES / "bzt_breakeven.png"
    fig.tight_layout()
    fig.savefig(out, dpi=160)
    plt.close(fig)
    return out


def main() -> int:
    FIGURES.mkdir(parents=True, exist_ok=True)
    for fn in (fig_pipeline, fig_rate_accuracy, fig_pareto, fig_cost):
        print("wrote", fn())
    data = json.loads((RESULTS / "cost.json").read_text(encoding="utf-8"))
    if "breakeven" in data:
        print("wrote", fig_breakeven())
    else:
        print("skipped the break-even figure: no rival was measured")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
