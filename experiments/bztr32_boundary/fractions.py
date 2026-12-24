"""Real telemetry reduced to fractions in [0, 1], plus the distance-to-boundary u.

Two kinds of channel are measured:

    orbital   phase = atan2(Y, X)/2pi of the real state vector, radius/rmax and speed/vmax
              of the same object. For a near-circular orbit these hover at 1, which is
              exactly the regime BZT-R32 was designed for: the *deviation* from the
              boundary is the engineering quantity (eccentricity, radial oscillation).
    OMNI2     two fractions that are real and genuinely near 1: `coverage`, the rolling
              fraction of hours with a valid sample, and `duty`, the rolling fraction of
              hours with a southward IMF (Bz_GSM < 0). Min-max normalising the raw channels
              was rejected: it pushes almost every sample onto a boundary for reasons that
              have nothing to do with resolution.

u = min(f, 1 - f) is the distance to the nearer boundary. A storage format that keeps f
keeps u only as well as it keeps the *small* quantity, not as well as it keeps f.
"""
from __future__ import annotations

import numpy as np

F32_EPS = 2.0 ** -24      # spacing of binary32 at magnitude 1


def _norm(x: np.ndarray) -> np.ndarray:
    lo, hi = float(np.min(x)), float(np.max(x))
    return (x - lo) / (hi - lo) if hi > lo else np.zeros_like(x)


def fraction_channels(objects: dict[str, dict[str, np.ndarray]]) -> dict[str, dict[str, np.ndarray]]:
    """object -> channel -> fractions in [0, 1]."""
    out: dict[str, dict[str, np.ndarray]] = {}
    for name, chans in objects.items():
        got: dict[str, np.ndarray] = {}
        if {"X", "Y", "Z", "VX", "VY", "VZ"} <= set(chans):
            x, y, z = chans["X"], chans["Y"], chans["Z"]
            vx, vy, vz = chans["VX"], chans["VY"], chans["VZ"]
            r = np.sqrt(x * x + y * y + z * z)
            v = np.sqrt(vx * vx + vy * vy + vz * vz)
            got["phase"] = (np.arctan2(y, x) / (2.0 * np.pi)) % 1.0
            got["radius"] = r / float(np.max(r))
            got["speed"] = v / float(np.max(v))
        else:
            window = 24                                   # one day of hourly records
            kernel = np.ones(window)

            def rolling_ratio(num: np.ndarray, den: np.ndarray) -> np.ndarray:
                with np.errstate(invalid="ignore", divide="ignore"):
                    return np.convolve(num, kernel, mode="valid") / np.convolve(den, kernel, mode="valid")

            bz = chans.get("Bz_GSM")
            if bz is not None:
                valid = np.isfinite(bz)
                got["duty"] = rolling_ratio(((bz < 0.0) & valid).astype(np.float64), valid.astype(np.float64))
                got["coverage"] = rolling_ratio(valid.astype(np.float64), np.ones_like(bz))
        out[name] = got
    return out


def boundary_distance(f: np.ndarray) -> np.ndarray:
    """u = min(f, 1 - f), the distance to the nearer boundary of the unit interval."""
    f = np.asarray(f, dtype=np.float64)
    return np.minimum(f, 1.0 - f)


def effective_bits(u: np.ndarray, u_hat: np.ndarray, cap: float = 24.0) -> np.ndarray:
    """log2(u / |u_hat - u|): how many bits of u the format actually kept.

    Capped at 0 (a miss larger than u kept nothing) and at `cap`, the code width of the
    format under test, so an exact round-trip cannot claim more than the format can hold.
    """
    u = np.asarray(u, dtype=np.float64)
    err = np.abs(np.asarray(u_hat, dtype=np.float64) - u)
    bits = np.zeros_like(u)
    ok = u > 0.0
    exact = ok & (err == 0.0)
    approx = ok & (err > 0.0)
    bits[approx] = np.log2(u[approx] / err[approx])
    bits[exact] = cap
    return np.clip(bits, 0.0, cap)
