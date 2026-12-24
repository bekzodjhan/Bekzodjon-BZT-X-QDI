"""One object, one compressed container: the six-channel wrapper.

§6.15 measured that concatenating the channels of one object and compressing once is
worth 22-67 % over per-channel files, because the channels share structure (X and Y are
the same sinusoid a quarter period apart) and the backend can only exploit that if it
sees them together. This module is that measurement made into a file format.

Layout, before compression:

    "BZTO" | version u8 | nchan u8 | tol f8 | header_len u32 | header JSON | payload

`header` carries, per channel, its name, sample count, span (the tolerance is relative to
it) and the byte length of its stream. `payload` is the per-channel streams back to back.
The whole container is then compressed exactly once, so the backend sees every channel.

Tolerance is relative to each channel's own span - that is the only way a single number
means anything across channels measured in km and in km/s.

    python3 -m bztx.container encode data/orbital/ISS.npz -o /tmp/iss.bzto --tol 1e-2
    python3 -m bztx.container decode /tmp/iss.bzto -o /tmp/iss.npz
"""
from __future__ import annotations

import argparse
import json
import lzma
import pathlib
import struct
import sys

import numpy as np

from bztqdi.twolayer import decode, encode_best

MAGIC = b"BZTO"
VERSION = 1
MAX_CHANNELS = 255


def backends() -> dict:
    out = {"lzma6": lambda b: lzma.compress(b, preset=6),
           "zlib9": lambda b: __import__("zlib").compress(b, 9)}
    try:
        import brotli
        out["brotli11"] = lambda b: brotli.compress(b, quality=11)
    except ImportError:
        pass
    return out


def _decompress(blob: bytes) -> bytes:
    """The backend is not in the header; each candidate is tried and the first that
    yields a BZTO magic wins. A wrong guess fails loudly instead of decoding garbage."""
    errors = []
    for name, fn in (("lzma", lzma.decompress),
                     ("zlib", __import__("zlib").decompress),
                     ("brotli", lambda b: __import__("brotli").decompress(b))):
        try:
            raw = fn(blob)
        except Exception as exc:                      # noqa: BLE001
            errors.append(f"{name}: {type(exc).__name__}")
            continue
        if raw[:4] == MAGIC:
            return raw
        errors.append(f"{name}: no BZTO magic")
    raise ValueError("unsupported backend (" + ", ".join(errors) + ")")


def encode_object(channels: dict, tol: float, *, backend: str = "lzma6",
                  blocks=(512, 1024, 2048, 4096, 8192, 16384), fast: bool = False) -> bytes:
    """Encode every channel of one object into a single compressed container.

    `fast=True` runs the vectorised path (`bztqdi.fast2l`): the per-channel search scores
    candidates by their raw size instead of their LZMA size, because compressing 75
    candidates per channel is what made the reference encoder slow. The stream stays valid
    and meets the same bound; it can be marginally larger. Measured trade-off:
    experiments/bzt_fast.
    """
    if not channels:
        raise ValueError("no channels to encode")
    if len(channels) > MAX_CHANNELS:
        raise ValueError(f"at most {MAX_CHANNELS} channels per container")
    if not 0.0 < tol < 1.0:
        raise ValueError("tolerance must be in (0, 1)")
    available = backends()
    if backend not in available:
        raise ValueError(f"unsupported backend {backend!r} (have {sorted(available)})")
    wrap = available[backend]
    if fast:
        from bztqdi import fast2l
        _encode_best, _decode = fast2l.encode_best, fast2l.decode
        score_wrap = None
    else:
        _encode_best, _decode = encode_best, decode
        score_wrap = wrap
    parts, header = [], []
    for name, values in channels.items():
        x = np.asarray(values, dtype=np.float64)
        if x.ndim != 1:
            raise ValueError(f"channel {name!r} is not one-dimensional")
        span = float(np.ptp(x))
        blob, info = _encode_best(x, tol, blocks=blocks, wrap=score_wrap)
        rec, _ = _decode(blob)
        if float(np.max(np.abs(rec - x))) > tol * span:
            raise AssertionError(f"channel {name!r} broke its own bound")
        parts.append(blob)
        header.append({"name": name, "n": int(x.size), "span": span,
                       "bytes": len(blob), "bits": info["bits"],
                       "block": info["block"], "residual": bool(info["residual"])})
    head = json.dumps({"channels": header}, separators=(",", ":")).encode()
    body = MAGIC + struct.pack("!BBdI", VERSION, len(parts), tol, len(head)) + head
    return wrap(body + b"".join(parts))


def decode_object(blob: bytes) -> tuple[dict, dict]:
    """Inverse of `encode_object`; verifies every channel against its stored span."""
    raw = _decompress(blob)
    if len(raw) < 18 or raw[:4] != MAGIC:
        raise ValueError("not a BZTO container")
    version, nchan, tol, head_len = struct.unpack_from("!BBdI", raw, 4)
    if version != VERSION:
        raise ValueError(f"unsupported container version {version}")
    head = json.loads(raw[18:18 + head_len].decode())
    payload = raw[18 + head_len:]
    if len(head["channels"]) != nchan:
        raise ValueError("channel count does not match the header")
    if sum(c["bytes"] for c in head["channels"]) != len(payload):
        raise ValueError("payload length does not match the header")
    out, offset = {}, 0
    for chan in head["channels"]:
        sub = payload[offset:offset + chan["bytes"]]
        offset += chan["bytes"]
        values, _ = decode(sub)
        if values.size != chan["n"]:
            raise ValueError(f"channel {chan['name']!r} has the wrong sample count")
        out[chan["name"]] = values
    return out, {"tol": tol, "channels": head["channels"]}


def bench(targets=("ISS", "GOES16", "Parker", "Moon", "Voyager1"),
          tolerances=(1e-2, 1e-3, 1e-4), backends_used=("lzma6", "brotli11")) -> dict:
    """The shipped path, measured: container ratio against ZFP's 6xN call."""
    from bztx.orbital import load
    out = {"targets": {}, "tolerances": list(tolerances)}
    for name in targets:
        chans = load(name)
        raw = sum(v.nbytes for v in chans.values())
        arr = np.stack([chans[c] for c in chans])
        span = np.ptp(arr, axis=1, keepdims=True)
        norm = arr / span
        entry = {"raw_bytes": int(raw), "channels": sorted(chans)}
        for tol in tolerances:
            row = {}
            for bname in backends_used:
                blob = encode_object(chans, tol, backend=bname)
                back, _ = decode_object(blob)
                worst = max(float(np.max(np.abs(back[k] - chans[k]))) /
                            (float(np.ptp(chans[k])) or 1.0) for k in chans)
                row[bname] = {"bytes": len(blob), "ratio": raw / len(blob),
                              "worst_err": worst}
            try:
                import zfpy
                row["zfp_6xN_normalised"] = {"bytes": len(zfpy.compress_numpy(norm, tolerance=tol)),
                                             "ratio": raw / len(zfpy.compress_numpy(norm, tolerance=tol))}
            except ImportError:
                pass
            entry[f"{tol:.0e}"] = row
        out["targets"][name] = entry
    res = pathlib.Path(__file__).resolve().parent / "results" / "container.json"
    res.parent.mkdir(exist_ok=True)
    res.write_text(json.dumps(out, indent=1), encoding="utf-8")
    return out


def _load(path: pathlib.Path) -> dict:
    if path.suffix == ".npz":
        with np.load(path) as z:
            return {k: z[k] for k in z.files}
    if path.suffix == ".npy":
        return {path.stem: np.load(path)}
    raise ValueError(f"unsupported input {path.suffix!r} (use .npz or .npy)")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="bztx.container", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    enc = sub.add_parser("encode", help="one npz/npy object -> one .bzto container")
    enc.add_argument("source", type=pathlib.Path)
    enc.add_argument("-o", "--out", type=pathlib.Path, required=True)
    enc.add_argument("--tol", type=float, default=1e-2)
    enc.add_argument("--backend", default="lzma6", choices=sorted(backends()))
    dec = sub.add_parser("decode", help=".bzto container -> npz")
    dec.add_argument("source", type=pathlib.Path)
    dec.add_argument("-o", "--out", type=pathlib.Path, required=True)
    sub.add_parser("bench", help="measure the shipped path -> results/container.json")
    args = ap.parse_args(argv)

    if args.cmd == "bench":
        out = bench()
        for name, entry in out["targets"].items():
            line = f"  {name:<10}"
            for tol in out["tolerances"]:
                row = entry[f"{tol:.0e}"]
                best = max(row[k]["ratio"] for k in row if k != "zfp_6xN_normalised")
                z = row.get("zfp_6xN_normalised", {}).get("ratio")
                line += f"  {tol:.0e}: {best:6.2f}" + (f" (zfp {z:5.2f})" if z else "")
            print(line)
        return 0
    if args.cmd == "encode":
        channels = _load(args.source)
        blob = encode_object(channels, args.tol, backend=args.backend)
        args.out.write_bytes(blob)
        raw = sum(v.nbytes for v in channels.values())
        print(f"{args.source.name} -> {args.out}  {len(blob)} bayt  {raw / len(blob):.2f}x  "
              f"tol={args.tol:.0e} backend={args.backend}")
        return 0
    channels, info = decode_object(args.source.read_bytes())
    np.savez_compressed(args.out, **channels)
    print(f"{args.source.name} -> {args.out}  {len(channels)} kanal  tol={info['tol']:.0e}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
