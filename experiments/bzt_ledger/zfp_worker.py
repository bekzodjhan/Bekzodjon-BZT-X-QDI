"""One ZFP measurement, in its own process.

zfpy 1.0.1 is not safe to drive in a loop here: fixed-rate mode segfaults the interpreter on
the second call in the same process (reproducible: rates 2..24 in one process -> SIGSEGV,
each rate alone -> fine, and any mode combination at exit -> SIGSEGV). That is a bug in the
binding, not in the measurement, but a benchmark that can take the runner down is useless,
so every ZFP call gets a fresh child that writes one JSON line and leaves through
`os._exit`, skipping the finalisers that crash.

    python3 -m experiments.bzt_ledger.zfp_worker ISS accuracy 0.001
    python3 -m experiments.bzt_ledger.zfp_worker ISS rate 4
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np
import zfpy

from experiments.bzt_ledger import datasets as D

HEADER_BYTES = 96


def main(argv: list[str]) -> int:
    name, mode, param = argv[1], argv[2], float(argv[3])
    obj, _ = D.clean(D.objects()[name])
    span = {k: float(np.ptp(v)) or 1.0 for k, v in obj.items()}
    n = sum(v.size for v in obj.values())

    t0 = time.perf_counter()
    if mode == "accuracy":
        blobs = {k: zfpy.compress_numpy(v, tolerance=param * span[k]) for k, v in obj.items()}
    elif mode == "rate":
        blobs = {k: zfpy.compress_numpy(v, rate=param) for k, v in obj.items()}
    else:
        raise SystemExit(f"unknown mode {mode!r}")
    enc = time.perf_counter() - t0

    t0 = time.perf_counter()
    rec = {k: zfpy.decompress_numpy(b) for k, b in blobs.items()}
    dec = time.perf_counter() - t0

    worst = max(float(np.max(np.abs(rec[k] - obj[k])) / span[k]) for k in obj)
    size = sum(len(b) + HEADER_BYTES for b in blobs.values())
    sys.stdout.write(json.dumps({"mode": mode, "param": param, "n": n, "bytes": size,
                                 "worst_err_rel_span": worst,
                                 "encode_s": enc, "decode_s": dec}))
    sys.stdout.flush()
    os._exit(0)                      # do not run zfpy's finalisers
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
