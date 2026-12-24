"""What each codec costs, in bytes and in seconds, on the real objects.

The comparison is built around the question a storage engineer actually asks: *for a given
worst-case error, how many bits per value do I have to keep, and how fast can I make them?*
Every method is measured in the same units:

    bits per value      stored size x 8 / samples, headers included
    worst error         max |decoded - original| as a fraction of that channel's span
    encode/decode       MB/s of raw float64 payload

Competitors are the ones that matter in practice: ZFP 1.0.1 (LLNL), in both fixed-accuracy
and fixed-rate mode, and the lossless backends (LZMA-6, brotli-11, zstd-19, zlib-9) applied
to a float32 or a uniform-int16 payload - which is what a team does when it has no
error-bounded codec.
"""
from __future__ import annotations

import json
import lzma
import pathlib
import subprocess
import sys
import time
import zlib

import numpy as np

from bztqdi import container

try:
    import brotli
except ImportError:                       # pragma: no cover
    brotli = None
try:
    import zstandard
except ImportError:                       # pragma: no cover
    zstandard = None

TOLERANCES = (1e-2, 1e-3, 1e-4)
RATES = (2, 3, 4, 5, 6, 8, 10, 12, 16, 20, 24)
ROOT = pathlib.Path(__file__).resolve().parents[2]


def _span(obj) -> dict:
    return {k: float(np.ptp(v)) or 1.0 for k, v in obj.items()}


def _worst(rec, obj) -> float:
    span = _span(obj)
    return max(float(np.max(np.abs(rec[k] - obj[k])) / span[k]) for k in obj)


# ------------------------------------------------------------------- BZT-2L

def bzt(obj, tol: float) -> dict:
    t0 = time.perf_counter()
    blob = container.encode_object(obj, tol)
    enc = time.perf_counter() - t0
    t0 = time.perf_counter()
    rec, meta = container.decode_object(blob)
    dec = time.perf_counter() - t0
    n = sum(v.size for v in obj.values())
    return {"method": "bzt2l", "bytes": len(blob), "bits_per_value": 8 * len(blob) / n,
            "worst_err_rel_span": _worst(rec, obj), "encode_s": enc, "decode_s": dec,
            "residuals": sum(bool(c["residual"]) for c in meta["channels"])}


# ----------------------------------------------------------------------- ZFP

def zfp(name: str, tolerances=TOLERANCES, rates=RATES) -> dict:
    """Run ZFP one measurement per child process; see zfp_worker for why.

    If the binding is not installed the result carries `available: False` and empty lists,
    and every caller degrades to "ZFP not measured" instead of inventing a row.
    """
    out = {"accuracy": [], "rate": [], "failures": []}
    for mode, params, key in (("accuracy", tolerances, "accuracy"), ("rate", rates, "rate")):
        for param in params:
            proc = subprocess.run(
                [sys.executable, "-m", "experiments.bzt_ledger.zfp_worker", name, mode, str(param)],
                cwd=ROOT, capture_output=True, text=True, timeout=900)
            if proc.returncode != 0 or not proc.stdout.strip():
                out["failures"].append({"mode": mode, "param": param,
                                        "returncode": proc.returncode})
                continue
            item = json.loads(proc.stdout)
            item.pop("mode", None)
            if mode == "accuracy":
                item = {"tolerance": item.pop("param"), **item}
                item.pop("n", None)
            else:
                item = {"rate": item.pop("param"), **item}
                item.pop("n", None)
            out[key].append(item)
    out["available"] = bool(out["accuracy"] or out["rate"])
    return out


# ----------------------------------------------------------------- lossless

def _codecs() -> dict:
    out = {"lzma6": lambda b: lzma.compress(b, preset=6),
           "zlib9": lambda b: zlib.compress(b, 9)}
    if brotli is not None:
        out["brotli11"] = lambda b: brotli.compress(b, quality=11)
    if zstandard is not None:
        out["zstd19"] = lambda b: zstandard.ZstdCompressor(level=19).compress(b)
    return out


def lossless(obj, codec: str, dtype=np.float32) -> dict:
    """Float payload -> bytes -> backend, measured end to end."""
    payload = b"".join(np.asarray(v, dtype=dtype).tobytes() for v in obj.values())
    fn = _codecs()[codec]
    t0 = time.perf_counter()
    blob = fn(payload)
    enc = time.perf_counter() - t0
    t0 = time.perf_counter()
    raw = _decode(codec, blob)
    dec = time.perf_counter() - t0
    rec, off = {}, 0
    width = np.dtype(dtype).itemsize
    for k, v in obj.items():
        nb = v.size * width
        rec[k] = np.frombuffer(raw[off:off + nb], dtype=dtype).astype(np.float64)
        off += nb
    n = sum(v.size for v in obj.values())
    return {"method": f"float{width * 8}+{codec}", "bytes": len(blob),
            "bits_per_value": 8 * len(blob) / n,
            "worst_err_rel_span": _worst(rec, obj), "encode_s": enc, "decode_s": dec}


def quantised(obj, codec: str, bits: int = 16) -> dict:
    """The simplest error-bounded baseline: uniform fixed point, then a backend.

    Each channel is scaled to b-bit unsigned integers over its own span, so the guaranteed
    error is span/2^b. This is the competitor any engineer writes in an afternoon, and the
    one BZT-2L has to beat to be worth its complexity.
    """
    span = _span(obj)
    payload, rec = bytearray(), {}
    dtype = np.uint8 if bits <= 8 else (np.uint16 if bits <= 16 else np.uint32)
    top = (1 << bits) - 1
    for k, v in obj.items():
        lo = float(np.min(v))
        step = span[k] / top
        q = np.clip(np.round((v - lo) / step), 0, top).astype(dtype)
        payload += q.tobytes()
        rec[k] = q.astype(np.float64) * step + lo
    fn = _codecs()[codec]
    t0 = time.perf_counter()
    blob = fn(bytes(payload))
    enc = time.perf_counter() - t0
    t0 = time.perf_counter()
    _decode(codec, blob)
    dec = time.perf_counter() - t0
    n = sum(v.size for v in obj.values())
    return {"method": f"uint{bits}+{codec}", "bytes": len(blob),
            "bits_per_value": 8 * len(blob) / n,
            "worst_err_rel_span": _worst(rec, obj), "encode_s": enc, "decode_s": dec}


def _decode(codec: str, blob: bytes) -> bytes:
    if codec == "lzma6":
        return lzma.decompress(blob)
    if codec == "zlib9":
        return zlib.decompress(blob)
    if codec == "brotli11":
        return brotli.decompress(blob)
    return zstandard.ZstdDecompressor().decompress(blob)


# ------------------------------------------------------------------ ledger

def object_rows(name: str, obj, zfp_result: dict, tolerances=TOLERANCES,
                n_original: int | None = None, mask_bytes: int = 0) -> list[dict]:
    """Rows for one object. `n_original` and `mask_bytes` keep missing-data handling fair:
    every method is charged the same mask, and bytes are per original sample."""
    n = n_original or sum(v.size for v in obj.values())
    rows = []
    for tol in tolerances:
        rows.append({"object": name, "kind": "fixed-accuracy", "param": tol,
                     **_row(bzt(obj, tol), n, mask_bytes)})
    for item in zfp_result["accuracy"]:
        rows.append({"object": name, "kind": "fixed-accuracy", "param": item["tolerance"],
                     **_row({"method": "zfp_fixed_accuracy", **item}, n, mask_bytes)})
    for item in zfp_result["rate"]:
        rows.append({"object": name, "kind": "fixed-rate", "param": item["rate"],
                     **_row({"method": "zfp_fixed_rate", **item,
                             "encode_s": None, "decode_s": None}, n, mask_bytes)})
    for codec in _codecs():
        for dtype in (np.float32, np.float64):
            rows.append({"object": name, "kind": "lossless", "param": str(np.dtype(dtype)),
                         **_row(lossless(obj, codec, dtype), n, mask_bytes)})
        rows.append({"object": name, "kind": "fixed-point", "param": 16,
                     **_row(quantised(obj, codec, 16), n, mask_bytes)})
    return rows


def _row(r: dict, n: int, mask_bytes: int = 0) -> dict:
    total = r["bytes"] + mask_bytes
    b = 8.0 * total / n
    return {"method": r["method"], "bytes": total, "payload_bytes": r["bytes"], "bits_per_value": b,
            "worst_err_rel_span": r.get("worst_err_rel_span"),
            "encode_s": r.get("encode_s"), "decode_s": r.get("decode_s"),
            "ratio_vs_float64": 64.0 / b,
            "reduction_percent": 100.0 * (1.0 - b / 64.0)}


def curve(rows: list[dict], method: str) -> list[tuple[float, float]]:
    """(error, bits/value) points for one method, sorted by error."""
    pts = [(r["worst_err_rel_span"], r["bits_per_value"]) for r in rows
           if r["method"] == method and r["worst_err_rel_span"] not in (None, 0.0)]
    return sorted(pts)


def bits_at_error(rows: list[dict], method: str, target: float) -> float | None:
    """Log-log interpolation: how many bits/value does `method` need to reach `target`?

    None means the method never reaches that error on its curve, which is itself a result:
    a lossless codec cannot buy accuracy with bytes, it either has it or it does not.
    """
    pts = curve(rows, method)
    if not pts:
        return None
    if target >= pts[-1][0]:
        return pts[-1][1]
    if target < pts[0][0]:
        return None
    for (e0, b0), (e1, b1) in zip(pts, pts[1:]):
        if e0 <= target <= e1:
            t = (np.log(target) - np.log(e0)) / (np.log(e1) - np.log(e0))
            return float(np.exp(np.log(b0) + t * (np.log(b1) - np.log(b0))))
    return None


def speed_table(obj, zfp_result: dict, tol: float = 1e-3) -> list[dict]:
    mb = sum(v.nbytes for v in obj.values()) / 1e6
    n = sum(v.size for v in obj.values())
    r = bzt(obj, tol)
    rows = [{"codec": "bzt2l", "payload_mb": mb,
             "encode_mb_s": mb / r["encode_s"], "decode_mb_s": mb / r["decode_s"],
             "bits_per_value": r["bits_per_value"]}]
    fa = next((a for a in zfp_result["accuracy"] if abs(a["tolerance"] - tol) < 1e-12), None)
    if fa:
        rows.append({"codec": "zfp", "payload_mb": mb,
                     "encode_mb_s": mb / fa["encode_s"], "decode_mb_s": mb / fa["decode_s"],
                     "bits_per_value": 8 * fa["bytes"] / n})
    for codec in ("lzma6", "brotli11", "zstd19"):
        if codec not in _codecs():
            continue
        q = lossless(obj, codec, np.float32)
        rows.append({"codec": codec, "payload_mb": mb,
                     "encode_mb_s": mb / q["encode_s"], "decode_mb_s": mb / q["decode_s"],
                     "bits_per_value": q["bits_per_value"]})
    return rows
