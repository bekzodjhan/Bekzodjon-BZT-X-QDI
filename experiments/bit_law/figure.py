"""The bit law as a picture: measured points, model curve, on real channels."""
from __future__ import annotations

import csv
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from experiments.bit_law import model  # noqa: E402
from experiments.bzt_ledger.datasets import objects  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FIGURES = ROOT / "docs" / "figures"
CHANNELS = (("ISS", "X"), ("GOES16", "X"), ("OMNI2", "V_sw"))
TOL = 1e-3


def main() -> int:
    FIGURES.mkdir(parents=True, exist_ok=True)
    rows = list(csv.DictReader((HERE / "results" / "bit_law.csv").open(encoding="utf-8")))
    objs = objects()
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    for ax, codec, title in ((axes[0], "hull", "BZT-2L hull code"),
                             (axes[1], "flat", "flat (uniform) code")):
        for name, channel in CHANNELS:
            values = objs[name][channel]
            x = values[np.isfinite(values)]
            grid = [b for b in (32, 64, 96, 128, 192, 256, 512, 1024, 2048) if b <= x.size]
            if codec == "flat":
                grid = [b for b in grid if b <= 255]
            measured = {(int(r["block"]), r["object"], r["channel"]): float(r["measured_bits"])
                        for r in rows if r["codec"] == codec and float(r["tol"]) == TOL}
            ys = [measured.get((b, name, channel)) for b in grid]
            keep = [(b, y) for b, y in zip(grid, ys) if y is not None]
            if not keep:
                continue
            bx = np.array([k[0] for k in keep], dtype=float)
            by = np.array([k[1] for k in keep])
            fine = np.exp(np.linspace(np.log(bx.min()), np.log(bx.max()), 120))
            model_fn = model.hull_bits if codec == "hull" else model.flat_bits
            curve = [model_fn(x, TOL, int(round(b))) for b in fine]
            ax.plot(fine, curve, lw=1.6, label=f"{name} {channel}: model")
            ax.plot(bx, by, "o", ms=5, mfc="none", label=f"{name} {channel}: measured")
        ax.set_xscale("log", base=2)
        ax.set_xlabel("block size B")
        ax.set_ylabel("bits per value")
        ax.set_title(f"{title}, tau = 1e-3")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=7, ncol=1)
    fig.suptitle("The bit law: bits(B) = width(B) + header/B, width from M(B) = max d*rng")
    fig.tight_layout()
    out = FIGURES / "bzt_bit_law.png"
    fig.savefig(out, dpi=150)
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
