"""WP-1: what random access costs, and what it buys, on six real objects.

For every channel and every error target the reference search picks (block, bits, residual).
The same configuration is then written twice: v1 (frozen format, one sorted residual list) and
v2 (residuals grouped per block behind a varint length index). Both are decoded in full and
block by block; a single disagreement aborts the run.

Cost: the v2 index and the grouped layout, in bytes and in bits/value.
Speed: one block read against a full decode, median over every block of every channel.
"""
from __future__ import annotations

import csv
import json
import pathlib
import time

import numpy as np

from bztqdi import blockindex as bi, flat, twolayer as tl
from experiments.bzt_ledger.datasets import objects

HERE = pathlib.Path(__file__).resolve().parent
RESULTS = HERE / "results"
TARGETS = ("0.01", "0.001", "0.0001")


def measure_channel(x: np.ndarray, tol: float) -> dict:
    _, info = tl.encode_best(x, tol)
    block, bits, residual = info["block"], info["bits"], info["residual"]
    v1 = tl.encode(x, bits=bits, block=block, residual=residual, rel_tol=tol)
    v2 = bi.encode_indexed(x, bits=bits, block=block, residual=residual, rel_tol=tol)

    t0 = time.perf_counter()
    full1, _ = tl.decode(v1)
    full_time = time.perf_counter() - t0
    full2 = bi.decode(v2)
    if not np.array_equal(full1, full2):
        raise AssertionError("v2 and v1 disagree on values")

    geo = bi.parse(v2)
    nblocks = geo["nblocks"]
    reader_v2, reader_v1 = bi.BlockReader(v2), bi.BlockReader(v1)
    reader_times, touched_ratio_v2, touched_ratio_v1 = [], [], []
    for i in range(nblocks):
        t0 = time.perf_counter()
        part = reader_v2.block(i)
        reader_times.append(time.perf_counter() - t0)
        start = i * block
        if not np.array_equal(part, full1[start:start + part.size]):
            raise AssertionError(f"reader block {i} disagrees with the full decode")
        touched_ratio_v2.append(reader_v2.bytes_touched(i) / len(v2))
        touched_ratio_v1.append(reader_v1.bytes_touched(i) / len(v1))
    block_times = []
    for i in range(nblocks):
        t0 = time.perf_counter()
        part = bi.decode_block(v2, i)
        block_times.append(time.perf_counter() - t0)
        start = i * block
        if not np.array_equal(part, full1[start:start + part.size]):
            raise AssertionError(f"v2 block {i} disagrees with the full decode")
    for i in range(nblocks):
        part = bi.decode_block(v1, i)
        start = i * block
        if not np.array_equal(part, full1[start:start + part.size]):
            raise AssertionError(f"v1 block {i} disagrees with the full decode")

    n = x.size
    return {
        "n": n, "block": block, "bits": bits, "residual": bool(residual), "nblocks": nblocks,
        "v1_bytes": len(v1), "v2_bytes": len(v2),
        "v1_bits_per_value": 8 * len(v1) / n, "v2_bits_per_value": 8 * len(v2) / n,
        "index_bytes_per_block": (len(v2) - len(v1)) / nblocks,
        "full_decode_s": full_time, "block_decode_median_s": float(np.median(block_times)),
        "block_read_ratio": float(np.median(block_times)) / full_time if full_time else float("nan"),
        "reader_median_s": float(np.median(reader_times)),
        "reader_ratio": float(np.median(reader_times)) / full_time if full_time else float("nan"),
        "touched_ratio_v1": float(np.median(touched_ratio_v1)),
        "touched_ratio_v2": float(np.median(touched_ratio_v2)),
    }


def main() -> int:
    RESULTS.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, obj in objects().items():
        for param in TARGETS:
            tol = float(param)
            for channel, values in obj.items():
                keep = np.isfinite(values)
                got = measure_channel(values[keep], tol)
                got.update({"object": name, "channel": channel, "target": param})
                rows.append(got)
                print(f"  {name:9s} {channel:4s} {param:>7s}: v1 {got['v1_bits_per_value']:6.3f} "
                      f"-> v2 {got['v2_bits_per_value']:6.3f} bit, "
                      f"index {got['index_bytes_per_block']:+.2f} B/block, "
                      f"reader {got['reader_ratio']*100:5.1f} % of full decode, "
                      f"read {got['touched_ratio_v2']*100:4.1f} % (v1 {got['touched_ratio_v1']*100:4.1f} %)", flush=True)

    flat_rows = []
    for name, obj in objects().items():
        for channel, values in obj.items():
            keep = np.isfinite(values)
            x = values[keep]
            for block in (64, 128):
                blob = flat.encode_channel(x, 1e-2, block=block)
                full = flat.decode_channel(blob)
                nblocks = (x.size + block - 1) // block
                times = []
                for i in range(nblocks):
                    t0 = time.perf_counter()
                    part = bi.flat_decode_block(blob, i)
                    times.append(time.perf_counter() - t0)
                    if not np.array_equal(part, full[i * block:i * block + part.size]):
                        raise AssertionError(f"flat block {i} disagrees")
                t0 = time.perf_counter()
                flat.decode_channel(blob)
                full_time = time.perf_counter() - t0
                flat_rows.append({"object": name, "channel": channel, "block": block,
                                  "bytes": len(blob), "nblocks": nblocks,
                                  "bits_per_value": 8 * len(blob) / x.size,
                                  "full_decode_s": full_time,
                                  "block_decode_median_s": float(np.median(times)),
                                  "block_read_ratio": float(np.median(times)) / full_time})

    with (RESULTS / "random_access.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    with (RESULTS / "flat_blocks.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(flat_rows[0]))
        writer.writeheader()
        writer.writerows(flat_rows)

    v1_bits = sum(r["v1_bits_per_value"] for r in rows)
    v2_bits = sum(r["v2_bits_per_value"] for r in rows)
    ratio = [r["block_read_ratio"] for r in rows]
    flat_ratio = [r["block_read_ratio"] for r in flat_rows]
    summary = {
        "rows": len(rows),
        "v1_total_bits_per_value": v1_bits,
        "v2_total_bits_per_value": v2_bits,
        "index_delta_percent": 100 * (v2_bits / v1_bits - 1),
        "index_bytes_per_block_median": float(np.median([r["index_bytes_per_block"] for r in rows])),
        "block_read_ratio_median": float(np.median(ratio)),
        "block_read_ratio_worst": float(np.max(ratio)),
        "reader_ratio_median": float(np.median([r["reader_ratio"] for r in rows])),
        "reader_ratio_worst": float(np.max([r["reader_ratio"] for r in rows])),
        "touched_ratio_v2_median": float(np.median([r["touched_ratio_v2"] for r in rows])),
        "touched_ratio_v2_worst": float(np.max([r["touched_ratio_v2"] for r in rows])),
        "touched_ratio_v1_median": float(np.median([r["touched_ratio_v1"] for r in rows])),
        "flat_rows": len(flat_rows),
        "flat_block_read_ratio_median": float(np.median(flat_ratio)),
        "flat_block_read_ratio_worst": float(np.max(flat_ratio)),
    }
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
