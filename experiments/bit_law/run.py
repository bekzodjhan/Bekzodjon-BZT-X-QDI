"""WP-2: the bit law, measured on real channels.

Two codecs, one shape:

    hull:  bits(B, tau) = log2(rho(B) / tau) + 6 + 128 / B      (1 side bit + 5 exponent bits,
                                                                16 bytes of lo/hi per block)
    flat:  bits(B, tau) = log2(R(B) / tau) + 64 / B             (8 bytes per block header)

`rho(B)` is the geometric mean of the per-block *maximum* distance-to-the-nearest-edge
`d = min(u, 1-u)`; `R(B)` is the geometric mean of the per-block range. Both are **computed from
the data**, never fitted, so the law predicts a channel it has not seen. The header term is the
only constant: 16 bytes (hull) or 8 bytes (flat) per block, divided by B.

For every (channel, tau, block) the reference search picks the width it needs; the model has to
say that width before the search runs. The block that minimises the model is compared with the
block that minimises the measurement.
"""
from __future__ import annotations

import csv
import json
import pathlib

import numpy as np

from bztqdi import flat, twolayer as tl
from experiments.bzt_ledger.datasets import objects

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"

TARGETS = (1e-2, 1e-3, 1e-4)
BLOCKS = (32, 64, 128, 192, 256, 384, 512, 1024, 2048)
FLAT_BLOCKS = (32, 64, 96, 128, 192, 255)   # flat stores the count in a uint8
SIDE_BITS = 1
EXP_BITS = tl.EBITS
MIN_MANTISSA = 2
HULL_HEADER_BITS = 16 * 8
FLAT_HEADER_BITS = 8 * 8
CHANNELS = (("GOES16", "X"), ("ISS", "X"), ("Moon", "Y"), ("Parker", "VX"),
            ("Voyager1", "X"), ("OMNI2", "V_sw"))


from experiments.bit_law.model import flat_bits, hull_bits, hull_width  # noqa: E402


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    objs = objects()
    rows = []
    for name, channel in CHANNELS:
        values = objs[name][channel]
        x = values[np.isfinite(values)]
        for tol in TARGETS:
            for block in BLOCKS:
                if block > x.size:
                    continue                       # encode_best skips blocks larger than n
                blob, info = tl.encode_best(x, tol, blocks=(block,))
                measured = 8 * len(blob) / x.size
                rows.append({
                    "object": name, "channel": channel, "n": int(x.size), "codec": "hull",
                    "tol": tol, "block": block, "measured_bits": measured,
                    "measured_width": info["bits"], "residual": bool(info["residual"]),
                    "predicted_bits": hull_bits(x, tol, block),
                })
            for block in FLAT_BLOCKS:
                if block > x.size:
                    continue
                fblob = flat.encode_channel(x, tol, block=block)
                rows.append({
                    "object": name, "channel": channel, "n": int(x.size), "codec": "flat",
                    "tol": tol, "block": block, "measured_bits": 8 * len(fblob) / x.size,
                    "measured_width": None, "residual": False,
                    "predicted_bits": flat_bits(x, tol, block),
                })
        print(f"  {name:9s} {channel:4s} done", flush=True)

    with (RESULTS / "bit_law.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    summary = {"rows": len(rows), "by_codec": {}}
    for codec in ("hull", "flat"):
        sub = [r for r in rows if r["codec"] == codec]
        err = [abs(r["predicted_bits"] - r["measured_bits"]) for r in sub]
        summary["by_codec"][codec] = {
            "rows": len(sub),
            "median_abs_error_bits": float(np.median(err)),
            "p90_abs_error_bits": float(np.percentile(err, 90)),
            "max_abs_error_bits": float(np.max(err)),
            "median_measured": float(np.median([r["measured_bits"] for r in sub])),
            "median_predicted": float(np.median([r["predicted_bits"] for r in sub])),
        }

    optimal = []
    for name, channel in CHANNELS:
        values = objs[name][channel]
        x = values[np.isfinite(values)]
        for tol in TARGETS:
            for codec in ("hull", "flat"):
                sub = [r for r in rows if r["codec"] == codec and r["object"] == name
                       and r["channel"] == channel and r["tol"] == tol]
                best_measured = min(sub, key=lambda r: r["measured_bits"])["block"]
                best_predicted = min(sub, key=lambda r: r["predicted_bits"])["block"]
                optimal.append({"object": name, "channel": channel, "tol": tol, "codec": codec,
                                "best_measured_block": best_measured,
                                "best_predicted_block": best_predicted})
    with (RESULTS / "optimal_block.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(optimal[0]))
        writer.writeheader()
        writer.writerows(optimal)

    steps = {"hull": {b: i for i, b in enumerate(BLOCKS)},
             "flat": {b: i for i, b in enumerate(FLAT_BLOCKS)}}
    within = [abs(steps[o["codec"]][o["best_measured_block"]]
                  - steps[o["codec"]][o["best_predicted_block"]]) <= 1 for o in optimal]
    summary["optimal_block"] = {"rows": len(optimal), "within_one_step": int(sum(within)),
                                "share": float(np.mean(within))}

    floor_rows = []
    for name, channel in CHANNELS:
        values = objs[name][channel]
        x = values[np.isfinite(values)]
        for tol in (0.3, 0.06):
            blob, info = tl.encode_best(x, tol, blocks=(512,))
            floor_rows.append({"object": name, "channel": channel, "tol": tol,
                               "measured_bits": 8 * len(blob) / x.size,
                               "predicted_bits": hull_bits(x, tol, 512)})
    summary["floor"] = {"rows": len(floor_rows),
                        "median_measured": float(np.median([r["measured_bits"] for r in floor_rows])),
                        "median_predicted": float(np.median([r["predicted_bits"] for r in floor_rows]))}
    with (RESULTS / "floor.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(floor_rows[0]))
        writer.writeheader()
        writer.writerows(floor_rows)

    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
