"""Figures for the softmax-cliff report.

    python3 -m experiments.softmax_cliff.charts

Reads results/*.csv, writes docs/figures/*.png. Matplotlib only, no seaborn, no
randomness: the same data always draws the same picture.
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

COLOURS = {
    "bfloat16": "#8B5CF6",
    "float32": "#EF4444",
    "bzt32": "#10B981",
    "posit32": "#F59E0B",
    "float64": "#334155",
}
ORDER = ["bfloat16", "float32", "posit32", "bzt32", "float64"]


def _rows(name: str) -> list[dict]:
    with (RESULTS / name).open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _num(value: str):
    return float(value) if value not in ("", "None", "nan") else float("nan")


def fig_residual_vs_margin() -> pathlib.Path:
    rows = _rows("residual.csv")
    fig, ax = plt.subplots(figsize=(8.2, 5.0))
    for fmt in ORDER:
        pts = [(float(r["margin"]), _num(r["q_rel_err"])) for r in rows if r["format"] == fmt]
        pts = [(m, e) for m, e in pts if e == e]
        if not pts:
            continue
        ax.plot(*zip(*pts), "o-", ms=4, lw=1.6, color=COLOURS[fmt], label=fmt)
    ax.set_yscale("log")
    ax.set_xlabel("logit margin  m = z₁ − z₀")
    ax.set_ylabel("relative error of  1 − p   after a store/load round trip")
    ax.set_title("The precision cliff: residuals die where the format runs out of spacing")
    ax.grid(alpha=0.25, which="both")
    ax.legend(frameon=False)
    out = FIGURES / "residual_vs_margin.png"
    fig.tight_layout()
    fig.savefig(out, dpi=160)
    plt.close(fig)
    return out


def fig_gradient_collapse() -> pathlib.Path:
    rows = _rows("residual.csv")
    fig, ax = plt.subplots(figsize=(8.2, 4.6))
    for fmt in ORDER:
        pts = [(float(r["margin"]), abs(_num(r["gradient"]))) for r in rows if r["format"] == fmt]
        pts = [(m, g) for m, g in pts if g == g]
        if not pts:
            continue
        ax.semilogy(*zip(*pts), "o-", ms=4, lw=1.6, color=COLOURS[fmt], label=fmt)
    ax.set_xlabel("logit margin  m")
    ax.set_ylabel("| p̂ − 1 |   (the target gradient)")
    ax.set_title("Gradient collapse: below the cliff the learning signal is exactly zero")
    ax.grid(alpha=0.25, which="both")
    ax.legend(frameon=False)
    out = FIGURES / "gradient_collapse.png"
    fig.tight_layout()
    fig.savefig(out, dpi=160)
    plt.close(fig)
    return out


def fig_log_domain_fix() -> pathlib.Path:
    rows = _rows("log_domain.csv")
    fig, ax = plt.subplots(figsize=(8.2, 4.6))
    margins = [float(r["margin"]) for r in rows]
    ax.semilogy(margins, [_num(r["rel_err_subtraction"]) for r in rows], "s-",
                color="#EF4444", label="1 − p  (subtraction)")
    ax.semilogy(margins, [_num(r["rel_err_expm1"]) for r in rows], "o-",
                color="#10B981", label="−expm1(log σ(m))  (log domain)")
    ax.set_xlabel("logit margin  m")
    ax.set_ylabel("relative error of the residual  1 − p")
    ax.set_title("The kernel-side fix: the cliff belongs to the subtraction, not the format")
    ax.grid(alpha=0.25, which="both")
    ax.legend(frameon=False)
    out = FIGURES / "log_domain_fix.png"
    fig.tight_layout()
    fig.savefig(out, dpi=160)
    plt.close(fig)
    return out


def fig_distillation_resolution() -> pathlib.Path:
    rows = _rows("distillation_resolution.csv")
    fig, ax = plt.subplots(figsize=(8.2, 4.6))
    for fmt in ORDER:
        pts = []
        for r in rows:
            if r["format"] != fmt:
                continue
            d = _num(r["smallest_resolved_delta"])
            if d == d:
                pts.append((float(r["margin"]), d))
        if pts:
            ax.semilogy(*zip(*pts), "o-", ms=5, lw=1.6, color=COLOURS[fmt], label=fmt)
    ax.set_xlabel("teacher margin  m")
    ax.set_ylabel("smallest resolvable margin difference  δ*")
    ax.set_title("Softmax cancellation: what a distilled student can still see")
    ax.grid(alpha=0.25, which="both")
    ax.legend(frameon=False)
    out = FIGURES / "distillation_resolution.png"
    fig.tight_layout()
    fig.savefig(out, dpi=160)
    plt.close(fig)
    return out


def fig_representation() -> pathlib.Path:
    rows = _rows("residual_representation.csv")
    fig, ax = plt.subplots(figsize=(8.2, 4.6))
    for fmt in ORDER:
        pts = [(float(r["margin"]), _num(r["q_rel_err"])) for r in rows if r["format"] == fmt]
        pts = [(m, e) for m, e in pts if e == e]
        if pts:
            ax.semilogy(*zip(*pts), "o-", ms=4, lw=1.6, color=COLOURS[fmt], label=fmt)
    ax.set_xlabel("logit margin  m")
    ax.set_ylabel("relative error of the residual when  q  is what gets stored")
    ax.set_title("Control: store 1 − p instead of p and the cliff disappears for every format")
    ax.grid(alpha=0.25, which="both")
    ax.legend(frameon=False)
    out = FIGURES / "representation_control.png"
    fig.tight_layout()
    fig.savefig(out, dpi=160)
    plt.close(fig)
    return out


def main() -> int:
    FIGURES.mkdir(parents=True, exist_ok=True)
    for fn in (fig_residual_vs_margin, fig_gradient_collapse, fig_log_domain_fix,
               fig_distillation_resolution, fig_representation):
        print("wrote", fn())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
