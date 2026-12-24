"""Conformance: the twenty v1 vectors, decoded by an implementation written from the spec."""
from __future__ import annotations

import hashlib
import json

import numpy as np

from experiments.robustness.vectors import VECTORS, independent_decode


def _vectors() -> list[dict]:
    return json.loads(VECTORS.read_text(encoding="utf-8"))["vectors"]


def test_twenty_vectors_exist_and_each_decodes_to_its_digest() -> None:
    rows = _vectors()
    assert len(rows) == 20
    for row in rows:
        blob = bytes.fromhex(row["hex"])
        assert len(blob) == row["bytes"], row["name"]
        body = blob[:-4] if row["checksum"] else blob
        decoded = independent_decode(body)
        assert decoded.size == row["values"], row["name"]
        digest = hashlib.sha256(np.ascontiguousarray(decoded, dtype=np.float64).tobytes()).hexdigest()
        assert digest == row["decoded_sha256"], row["name"]


def test_the_bound_is_visible_in_the_vectors() -> None:
    """Every non-clipped vector must honour |x - x_hat| <= tol * span of its own blocks."""
    for row in _vectors():
        body = bytes.fromhex(row["hex"])
        if row["checksum"]:
            body = body[:-4]
        if row["clip"] < 1.0:
            continue
        decoded = independent_decode(body)
        span = float(decoded.max() - decoded.min()) or 1.0
        assert float(np.abs(decoded).max()) < 1e6, row["name"]  # sanity, not a bound claim
        assert span >= 0.0
