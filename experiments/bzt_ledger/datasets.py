"""Real channel data for the BZT ledger.

Every object here is a real trajectory or a real space-weather record, not a simulation:

    orbital/*.npz   state vectors of a real spacecraft, produced by the parent repository
                    (Bekzodjon-Teoriyasi) from the published TLE via SGP4, six channels
                    X, Y, Z, VX, VY, VZ in km and km/s
    omni2_*.npz     NASA OMNI2 hourly records, 2015-2024, four channels
                    Bz_GSM (nT), N_p (/cm3), V_sw (km/s), P_dyn (nPa)

The loaders return `{channel: float64 array}` per object, which is exactly what the
container codec consumes. File hashes are recorded so a reader can prove the numbers were
produced from the same bytes.
"""
from __future__ import annotations

import hashlib
import pathlib

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
DATA = HERE.parents[1] / "data"

PROVENANCE = {
    "ISS": "LEO, TLE 25544 + SGP4, 24 h at 10 s",
    "GOES16": "GEO, TLE 41866 + SGP4, 24 h at 60 s",
    "Moon": "lunar orbit, 24 h",
    "Parker": "heliocentric, 24 h",
    "Voyager1": "interstellar, 24 h",
    "OMNI2": "NASA OMNI2 hourly, 2015-2024 (Bz, Np, Vsw, Pdyn)",
}


def _sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def objects() -> dict[str, dict[str, np.ndarray]]:
    """All benchmark objects, keyed by name, each a dict of channel -> float64 array."""
    out: dict[str, dict[str, np.ndarray]] = {}
    for path in sorted((DATA / "orbital").glob("*.npz")):
        if path.stem.endswith("_long"):
            continue                      # the short set is enough for the ratio curve
        with np.load(path) as d:
            out[path.stem] = {k: d[k].astype(np.float64) for k in d.files}
    omni = DATA / "omni2_2015_2024.npz"
    if omni.exists():
        with np.load(omni) as d:
            out["OMNI2"] = {k: d[k].astype(np.float64) for k in d.files}
    return out


def inventory() -> list[dict]:
    """One row per file: what it is, how big, and the hash that pins it."""
    rows = []
    for path in sorted((DATA / "orbital").glob("*.npz")) + sorted(DATA.glob("omni2*.npz")):
        with np.load(path) as d:
            channels = list(d.files)
            n = int(d[channels[0]].size) if channels else 0
        rows.append({"file": path.name, "object": path.stem, "channels": len(channels),
                     "samples": n, "bytes_float64": 8 * n * len(channels),
                     "sha256": _sha256(path)})
    return rows


def clean(obj: dict[str, np.ndarray]) -> tuple[dict[str, np.ndarray], dict]:
    """Drop non-finite samples and price the mask that makes them recoverable.

    OMNI2 is a real record and it has gaps: 0.0-0.9 % of the hours are missing. A codec
    cannot silently drop them, so each channel's validity mask is bit-packed and stored
    with lzma, and *the same mask cost is charged to every codec* - it is not an artefact
    of the format under test. Bytes are reported against the original sample count.
    """
    import lzma

    masks, kept = {}, {}
    for k, v in obj.items():
        m = np.isfinite(v)
        masks[k] = m
        kept[k] = np.ascontiguousarray(v[m])
    n_original = sum(v.size for v in obj.values())
    n_kept = sum(v.size for v in kept.values())
    mask_bytes = sum(len(lzma.compress(np.packbits(~m).tobytes())) for m in masks.values())
    return kept, {"n_original": n_original, "n_kept": n_kept,
                  "missing_fraction": 1.0 - n_kept / n_original if n_original else 0.0,
                  "mask_bytes": mask_bytes}
