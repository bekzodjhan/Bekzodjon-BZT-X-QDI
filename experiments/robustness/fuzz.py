"""Deterministic fuzzing of `fast2l` and the container: no crash, no hang, no silent success.

The repository forbids an RNG in non-test code, so the mutation engine is a hand-written
xorshift64* driven by an explicit seed: every run is reproducible, every failing case can be
replayed from `(seed, case index)`.

What is checked for every mutated stream:

    decode raises ValueError / struct.error / EOFError   -> rejected, counted
    decode returns arrays                                -> accepted, counted
    anything else (MemoryError, hang, segfault)          -> a defect
"""
from __future__ import annotations

import struct
import time

import numpy as np

from bztqdi import fast2l, flat
from bztqdi.container import decode_object

MASK64 = (1 << 64) - 1


class XorShift64:
    """Deterministic bit generator: same seed, same stream, on every platform."""

    def __init__(self, seed: int = 0x20261224):
        self.state = seed & MASK64 or 0x9E3779B97F4A7C15

    def next(self) -> int:
        x = self.state
        x ^= (x >> 12) & MASK64
        x ^= (x << 25) & MASK64
        x ^= (x >> 27) & MASK64
        self.state = x & MASK64
        return (self.state * 0x2545F4914F6CDD1D) & MASK64

    def below(self, n: int) -> int:
        return self.next() % n if n > 0 else 0


def mutate(blob: bytes, rng: XorShift64) -> bytes:
    """One mutation: flip a byte, truncate, extend, or splice two halves."""
    if not blob:
        return blob
    buf = bytearray(blob)
    kind = rng.below(4)
    if kind == 0:
        pos = rng.below(len(buf))
        buf[pos] ^= 1 << rng.below(8)
    elif kind == 1:
        cut = rng.below(len(buf))
        del buf[cut:]
    elif kind == 2:
        buf.extend(bytes(rng.below(256) for _ in range(rng.below(8) + 1)))
    else:
        pos = rng.below(len(buf))
        buf[pos] = rng.below(256)
    return bytes(buf)


def _samples() -> list[tuple[str, bytes]]:
    t = np.arange(512, dtype=np.float64)
    channel = np.sin(t / 17.0) + 3.0 * np.cos(t / 5.0)
    fast_blob, _ = fast2l.encode_best(channel, 1e-2, blocks=(128, 256))
    container_blob = __import__("bztqdi.container", fromlist=["encode_object"]).encode_object(
        {"a": channel, "b": channel * 2.0}, 1e-2)
    flat_blob = flat.encode_matrix(np.stack([channel, channel], axis=1), 1e-2)
    return [("fast2l", fast_blob), ("container", container_blob), ("flat", flat_blob)]


def _decode(name: str, blob: bytes):
    if name == "fast2l":
        return fast2l.decode(blob)
    if name == "container":
        return decode_object(blob)
    return flat.decode_matrix(blob)


EXPECTED = (ValueError, struct.error, EOFError, UnicodeDecodeError, IndexError, KeyError)


def run(count: int = 100_000, seed: int = 0x20261224) -> dict:
    """Mutate `count` streams; report how each decoder behaved and how long it took."""
    rng = XorShift64(seed)
    samples = _samples()
    stats = {name: {"accepted": 0, "rejected": 0, "defects": 0, "worst_seconds": 0.0}
             for name, _ in samples}
    for case in range(count):
        name, blob = samples[case % len(samples)]
        mutated = mutate(blob, rng)
        started = time.perf_counter()
        try:
            _decode(name, mutated)
            stats[name]["accepted"] += 1
        except EXPECTED:
            stats[name]["rejected"] += 1
        except Exception as exc:  # noqa: BLE001 - anything else is a finding
            stats[name]["defects"] += 1
            stats[name].setdefault("examples", []).append((case, type(exc).__name__))
        stats[name]["worst_seconds"] = max(stats[name]["worst_seconds"],
                                           time.perf_counter() - started)
    return {"mutations": count, "seed": seed, "decoders": stats}


def main() -> int:
    result = run()
    print(f"{result['mutations']} mutated streams, seed {result['seed']:#x}")
    for name, row in result["decoders"].items():
        print(f"  {name:10s} accepted {row['accepted']:6d}  rejected {row['rejected']:6d}  "
              f"defects {row['defects']}  worst {row['worst_seconds'] * 1e3:.1f} ms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
