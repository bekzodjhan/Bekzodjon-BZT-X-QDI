"""Figures for the AI experiment.

    python3 -m experiments.ai_attention.charts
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
COLOUR = {"bf16": "#F59E0B", "f32": "#2563EB", "posit32": "#8B5CF6", "bztr32": "#10B981",
          "f64": "#334155", "kv": "#10B981", "f32ref": "#94A3B8"}


def _rows(name: str) -> list[dict]:
    with (RESULTS / name).open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def fig_kv() -> str:
    rows = _rows("kv.csv")
    meta = json.loads((RESULTS / "meta.json").read_text(encoding="utf-8"))
    tols = [f"{float(r['tolerance']):.0e}" for r in rows]
    bits = [float(r["bits_per_value"]) for r in rows]
    comp = [float(r["compression_vs_float32"]) for r in rows]
    dnll = [float(r["nll_delta"]) for r in rows]

    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(14.5, 5.6), gridspec_kw={"width_ratios": [1.15, 1]})
    bars = ax.bar(tols, bits, color=COLOUR["kv"], width=0.55)
    ax.axhline(32, color=COLOUR["f32ref"], ls="--", lw=1.2)
    ax.text(1.42, 32.6, "float32 cache: 32 bits/value", ha="right", fontsize=9, color="#64748B")
    for bar, b, c in zip(bars, bits, comp):
        ax.text(bar.get_x() + bar.get_width() / 2, b + 0.7, f"{b:.2f} bits\n{c:.2f}× smaller",
                ha="center", fontsize=9.5, color=INK, fontweight="bold")
    ax.set_ylim(0, 38)
    ax.set_xlabel("channel tolerance (absolute, in each channel's span)", color=INK)
    ax.set_ylabel("bits per cached value", color=INK)
    ax.set_title(f"GPT-2 124M KV cache, {meta['tokens_long']} tokens, {meta['kv_meta']['values']:,} values",
                 fontsize=10.5, color=INK, loc="left")
    ax.grid(axis="y", alpha=0.25)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)

    ax2.bar(tols, dnll, color="#F59E0B", width=0.45)
    for i, (d, r) in enumerate(zip(dnll, rows)):
        ax2.text(i, d + 0.00004, f"{d:+.5f} nats\ntop-1 same: {r['top1_same']}",
                 ha="center", fontsize=9, color=INK)
    ax2.axhline(0, color=INK, lw=0.8)
    ax2.set_ylim(0, max(dnll) * 2.2)
    ax2.set_xlabel("channel tolerance", color=INK)
    ax2.set_ylabel("change in mean NLL (nats/token)", color=INK)
    ax2.set_title(f"base NLL {meta['kv_meta']['nll_base']:.4f} nats/token", fontsize=10.5,
                  color=INK, loc="left")
    ax2.grid(axis="y", alpha=0.25)
    for s in ("top", "right"):
        ax2.spines[s].set_visible(False)
    fig.tight_layout()
    out = FIGURES / "ai_kv_cache.png"
    fig.savefig(out, dpi=180, facecolor="white")
    plt.close(fig)
    return str(out)


def fig_maps() -> str:
    rows = _rows("maps.csv")
    fmts = ["bf16", "f32", "bztr32", "posit32", "f64"]
    data = [[float(r["rel_out_err"]) for r in rows if r["format"] == f] for f in fmts]
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(14.5, 5.4), gridspec_kw={"width_ratios": [1.25, 1]})
    bp = ax.boxplot(data, tick_labels=fmts, patch_artist=True, widths=0.55)
    for patch, f in zip(bp["boxes"], fmts):
        patch.set_facecolor(COLOUR[f])
        patch.set_alpha(0.55)
    for median in bp["medians"]:
        median.set_color(INK)
    ax.set_yscale("log")
    ax.set_ylabel("relative error of the attention output  (P̂V vs PV)", color=INK)
    ax.set_title("36 (layer, head) maps: posit32 is 7-20× better than binary32 at the same\n"
                 "four bytes; BZT-R32 is binary32; bfloat16 is ~10⁵× worse",
                 fontsize=10.5, color=INK, loc="left")
    ax.grid(axis="y", alpha=0.25)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)

    per_head = {}
    for r in rows:
        per_head.setdefault((r["layer"], r["head"]), {})[r["format"]] = float(r["rel_out_err"])
    pmas = [float(r["pmax_median"]) for r in rows if r["format"] == "f32"]
    ratio = [v["bztr32"] / v["f32"] for v in per_head.values()]
    order = np.argsort(pmas)
    ax2.plot(np.array(pmas)[order], np.array(ratio)[order], "o", color=COLOUR["bztr32"], ms=7)
    ax2.axhline(1.0, color=INK, ls="--", lw=1)
    ax2.set_xlabel("median max attention weight in the head (p_max)", color=INK)
    ax2.set_ylabel("BZT-R32 error / binary32 error", color=INK)
    ax2.set_title("diffuse heads: exactly 1.000 (BZT-R32 is binary32 below 0.5)\n"
                  "concentrated heads: 0.53-1.06, median 0.91",
                  fontsize=10.5, color=INK, loc="left")
    ax2.grid(alpha=0.25)
    for s in ("top", "right"):
        ax2.spines[s].set_visible(False)
    fig.tight_layout()
    out = FIGURES / "ai_attention_maps.png"
    fig.savefig(out, dpi=180, facecolor="white")
    plt.close(fig)
    return str(out)


def main() -> int:
    FIGURES.mkdir(parents=True, exist_ok=True)
    for fn in (fig_kv, fig_maps):
        print("wrote", fn())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
