"""Twenty test vectors for the flat v1 stream, plus an independent decoder (roadmap D3).

The spec lives in `docs/FORMAT_V1.md`. The decoder below is written from that document and does
not call `bztqdi.flat` at all: if the two disagree, one of them is wrong, and the test says so.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import struct
import zlib

import numpy as np

from bztqdi import flat

HERE = pathlib.Path(__file__).resolve().parent
VECTORS = HERE / "vectors_v1.json"


def _signal(kind: int, n: int) -> np.ndarray:
    t = np.arange(n, dtype=np.float64)
    if kind == 0:
        return np.sin(t / 7.0)
    if kind == 1:
        return 1000.0 + 3.0 * np.sin(t / 11.0)
    if kind == 2:
        return np.concatenate([np.zeros(n - 1), [1e4]])
    if kind == 3:
        return np.round(np.sin(t / 3.0) * 2.0) / 2.0
    return np.linspace(-1.0, 1.0, n)


CASES = [
    ("sine_tol1e-2", 0, 512, 1e-2, 64, 1.0, False),
    ("sine_tol1e-3", 0, 512, 1e-3, 64, 1.0, False),
    ("offset_kilo", 1, 300, 1e-2, 64, 1.0, False),
    ("outlier_tail", 2, 256, 1e-2, 64, 1.0, False),
    ("outlier_clipped", 2, 256, 1e-2, 64, 0.99, False),
    ("steps_block32", 3, 512, 1e-2, 32, 1.0, False),
    ("steps_block128", 3, 512, 1e-2, 128, 1.0, False),
    ("steps_block192", 3, 512, 1e-2, 192, 1.0, False),
    ("ramp_block255", 4, 510, 1e-2, 255, 1.0, False),
    ("short_channel", 0, 3, 1e-2, 64, 1.0, False),
    ("single_block", 0, 64, 1e-2, 64, 1.0, False),
    ("two_blocks", 0, 65, 1e-2, 64, 1.0, False),
    ("constant", 3, 128, 1e-2, 64, 1.0, False),
    ("sealed_sine", 0, 512, 1e-2, 64, 1.0, True),
    ("sealed_steps", 3, 512, 1e-2, 128, 1.0, True),
    ("tight_tol", 0, 256, 1e-5, 64, 1.0, False),
    ("loose_tol", 0, 256, 0.5, 64, 1.0, False),
    ("block_one", 3, 32, 1e-2, 1, 1.0, False),
    ("long_channel", 0, 5000, 1e-2, 64, 1.0, False),
    ("mixed_span", 2, 400, 3e-2, 96, 1.0, False),
]


def independent_decode(blob: bytes) -> np.ndarray:
    """A decoder written from docs/FORMAT_V1.md alone."""
    out = []
    off = 0
    while off < len(blob):
        lo, hi, bits, count = struct.unpack_from("<ffBB", blob, off)
        off += 10
        if bits == 0:
            out.append(np.full(count, np.float64(lo)))
            continue
        nbytes = (count * bits + 7) // 8
        payload = blob[off:off + nbytes]
        off += nbytes
        codes = 0
        acc = 0
        produced = 0
        values = []
        total_bits = count * bits
        for i in range(total_bits):
            byte = payload[i >> 3]
            bit = (byte >> (7 - (i & 7))) & 1
            acc = (acc << 1) | bit
            codes += 1
            if codes == bits:
                values.append(acc)
                acc = 0
                codes = 0
                produced += 1
        vm = float(2 ** bits - 1)
        span = float(hi) - float(lo)
        out.append(lo + np.array(values, dtype=np.float64) / vm * span)
    return np.concatenate(out) if out else np.zeros(0)


def build() -> dict:
    rows = []
    for name, kind, n, tol, block, clip, checksum in CASES:
        x = _signal(kind, n)
        blob = flat.encode_channel(x, tol, block=block, clip=clip, checksum=checksum)
        decoded = flat.decode_channel(blob, checksum=checksum)
        independent = independent_decode(blob[:-4] if checksum else blob)
        if not np.array_equal(decoded, independent):
            raise SystemExit(f"decoders disagree on {name}: the spec or the code is wrong")
        rows.append({
            "name": name, "tolerance": tol, "block": block, "clip": clip,
            "checksum": checksum, "values": n, "bytes": len(blob),
            "bits_per_value": round(8 * len(blob) / n, 3),
            "hex": blob.hex(),
            "decoded_sha256": hashlib.sha256(decoded.tobytes()).hexdigest(),
        })
    return {"format": "bzt-flat-v1", "vectors": rows}


def main() -> int:
    payload = build()
    VECTORS.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    print(f"{len(payload['vectors'])} vectors -> {VECTORS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
