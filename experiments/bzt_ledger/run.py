"""Build the whole ledger: inventory, compression, speed, and the bill.

    python3 -m experiments.bzt_ledger.run

Writes results/*.json and results/*.csv. Takes a few minutes: the BZT encoder is a Python
reference implementation, and brotli-11 is brotli-11.
"""
from __future__ import annotations

import csv
import json
import pathlib
import platform
import sys
import time

import numpy as np

from experiments.bzt_ledger import cost, datasets, ledger

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
TARGETS = (1e-2, 1e-3, 1e-4)
METHODS = ("bzt2l", "zfp_fixed_accuracy", "zfp_fixed_rate", "uint16+lzma6", "float32+lzma6")


def _csv(path: pathlib.Path, rows: list[dict]) -> None:
    if not rows:
        return
    keys = list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)


def _json(path: pathlib.Path, payload) -> None:
    path.write_text(json.dumps(payload, indent=1), encoding="utf-8")


def main() -> int:
    RESULTS.mkdir(exist_ok=True)
    t_start = time.perf_counter()
    _json(RESULTS / "inventory.json", datasets.inventory())
    _json(RESULTS / "meta.json", {
        "python": sys.version.split()[0], "numpy": np.__version__,
        "platform": platform.platform(), "machine": platform.machine(),
        "prices": cost.PRICES, "workloads": cost.WORKLOADS,
        "tolerances": list(ledger.TOLERANCES), "rates": list(ledger.RATES),
        "randomness": "none - the corpus is fixed files, hashed in inventory.json",
    })

    objects = datasets.objects()
    all_rows, speed_rows, frontier = [], [], []
    for name, obj in objects.items():
        t0 = time.perf_counter()
        clean_obj, stats = datasets.clean(obj)
        zres = ledger.zfp(name)
        rows = ledger.object_rows(name, clean_obj, zres,
                                  n_original=stats["n_original"],
                                  mask_bytes=stats["mask_bytes"])
        for row in rows:
            row["missing_fraction"] = round(stats["missing_fraction"], 6)
            row["mask_bytes"] = stats["mask_bytes"]
        all_rows += rows
        for row in rows:
            row["audio"] = None
        for method in METHODS:
            for target in TARGETS:
                bits = ledger.bits_at_error(rows, method, target)
                if bits is not None:
                    frontier.append({"object": name, "method": method,
                                     "target_error": target, "bits_per_value": bits})
        for s in ledger.speed_table(clean_obj, zres):
            speed_rows.append({"object": name, **s})
        note = "" if zres.get("available", True) else "  (ZFP not available: skipped)"
        print(f"{name:<9} {sum(v.size for v in obj.values()):>7} samples  "
              f"{len(rows):>3} rows  {time.perf_counter() - t0:6.1f}s{note}")

    _csv(RESULTS / "ledger.csv", all_rows)
    _csv(RESULTS / "frontier.csv", frontier)
    _csv(RESULTS / "speed.csv", speed_rows)

    _json(RESULTS / "cost.json", _cost_block(frontier, speed_rows))
    print(f"\ntotal {time.perf_counter() - t_start:.1f}s -> {RESULTS}")
    return 0


def _pick(frontier, speed_rows, obj, method, target):
    bits = next((r["bits_per_value"] for r in frontier
                 if r["object"] == obj and r["method"] == method
                 and abs(r["target_error"] - target) < 1e-12), None)
    return bits


def _cost_block(frontier: list[dict], speed_rows: list[dict]) -> dict:
    """Cost of the three codecs a team actually chooses between, at 1e-3 relative error."""
    target = 1e-3
    per_object = {}
    for obj in sorted({r["object"] for r in frontier}):
        entry = {}
        for method in ("bzt2l", "zfp_fixed_accuracy", "uint16+lzma6"):
            entry[method] = _pick(frontier, speed_rows, obj, method, target)
        speeds = {r["codec"]: r for r in speed_rows if r["object"] == obj}
        entry["encode_mb_s"] = {k: v["encode_mb_s"] for k, v in speeds.items()}
        entry["decode_mb_s"] = {k: v["decode_mb_s"] for k, v in speeds.items()}
        per_object[obj] = entry

    # the cost block uses the median measured numbers so one odd object cannot drive it
    def med(method):
        vals = [e[method] for e in per_object.values() if e[method]]
        return float(np.median(vals)) if vals else None

    def med_speed(codec, key="encode_mb_s"):
        vals = [e[key][codec] for e in per_object.values() if codec in e[key]]
        return float(np.median(vals)) if vals else None

    codecs = {
        "float64_raw": {"bits": 64.0, "encode_mb_s": 1e6, "decode_mb_s": 1e6},
        "bzt2l": {"bits": med("bzt2l"), "encode_mb_s": med_speed("bzt2l"),
                  "decode_mb_s": med_speed("bzt2l", "decode_mb_s")},
        "zfp": {"bits": med("zfp_fixed_accuracy"), "encode_mb_s": med_speed("zfp"),
                "decode_mb_s": med_speed("zfp", "decode_mb_s")},
        "uint16+lzma6": {"bits": med("uint16+lzma6"), "encode_mb_s": med_speed("lzma6"),
                         "decode_mb_s": med_speed("lzma6", "decode_mb_s")},
        "float32+lzma6": {"bits": None, "encode_mb_s": med_speed("lzma6"),
                          "decode_mb_s": med_speed("lzma6", "decode_mb_s")},
    }
    fp32 = [r["bits_per_value"] for r in speed_rows if r["codec"] == "lzma6"]
    if fp32:
        codecs["float32+lzma6"]["bits"] = float(np.median(fp32))

    out = {"target_error": target, "per_object_bits": per_object, "codecs": codecs,
           "workloads": []}
    for workload in cost.WORKLOADS:
        row = {"workload": workload, "results": {}}
        base = None
        for label, spec in codecs.items():
            if spec["bits"] is None or not spec["encode_mb_s"]:
                continue
            c = cost.annual_cost(spec["bits"], spec["encode_mb_s"], spec["decode_mb_s"], workload)
            if label == "float64_raw":
                base = c["total_usd"]
            row["results"][label] = c
        for label, c in row["results"].items():
            c["saving_percent_vs_float64"] = 100.0 * (1.0 - c["total_usd"] / base) if base else None
        out["workloads"].append(row)

    bzt, zfp = codecs["bzt2l"], codecs["zfp"]
    if bzt["bits"] and zfp["bits"]:
        out["breakeven"] = {
            "storage_saving_bits": zfp["bits"] - bzt["bits"],
            "bzt_encode_mb_s_measured": bzt["encode_mb_s"],
            "bzt_decode_mb_s_measured": bzt["decode_mb_s"],
            "zfp_encode_mb_s_measured": zfp["encode_mb_s"],
            "zfp_decode_mb_s_measured": zfp["decode_mb_s"],
            "breakeven_encode_mb_s": cost.breakeven_encode_mb_s(
                bzt["bits"], zfp["bits"], zfp["encode_mb_s"], zfp["decode_mb_s"],
                bzt["decode_mb_s"]),
            "net_saving_curve": cost.net_saving_curve(
                bzt["bits"], zfp["bits"], zfp["encode_mb_s"], zfp["decode_mb_s"],
                bzt["decode_mb_s"]),
        }
    return out


if __name__ == "__main__":
    raise SystemExit(main())
