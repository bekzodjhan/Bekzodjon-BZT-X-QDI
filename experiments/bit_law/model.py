"""The bit law: what a codec spends on a channel before it runs.

Both codecs answer the same question — "how many bits for this channel at this tolerance?" —
but with different units, and mixing them is how a model starts lying:

* **hull** (`bztqdi.twolayer`): `tau` is **relative to the channel span** `S = ptp(x)`. A value
  sits at `u` inside its block, `d = min(u, 1-u)` is its distance to the nearer block edge, and
  the taper stores `d` with a 5-bit exponent and `mbits` mantissa bits, so the error a decoder
  sees is at most `d * 2^-(mbits+1)` (round to nearest, hence the half step).
  The channel-wide requirement is `max_i d_i * rng_{b(i)} * 2^-(mbits+1) <= tau * S`, i.e.

      M(B) = max_i (d_i * rng_{b(i)})          # computed from the data, not fitted
      width(B, tau) = 1 + 5 + max(2, ceil(log2(M(B) / (tau * S))) - 2)

  and the stream costs `width + 128/B + 46*8/n` bits per value (16 bytes of lo/hi per block,
  46 bytes of fixed header).

* **flat** (`bztqdi.flat`): `tau` is **absolute**. Each block costs
  `min(16, max(1, ceil(log2(rng_b / tau))))` bits per value (0 for a constant block) plus
  8 bytes of header, so

      bits(B, tau) = mean_b [that] + 64/B

`M(B)` and `rng_b` are properties of the data; the only constants are the format's own fields
(1 side bit, 5 exponent bits, 16 or 8 header bytes) and the rounding half-step.
"""
from __future__ import annotations

import numpy as np

SIDE_BITS = 1
EXP_BITS = 5
MIN_MANTISSA = 2          # `encode` refuses bits < 8, so mbits >= 2
HULL_HEADER_BITS = 16 * 8
FLAT_HEADER_BITS = 10 * 8       # lo, hi (f4), bits (u1), count (u1)
FLAT_MAX_BITS = 16
FIXED_HEADER_BITS = 46 * 8


def blocks(x: np.ndarray, block: int) -> np.ndarray:
    """Blocks as the encoder cuts them: the last one is partial, never padded away."""
    return [x[start:start + block] for start in range(0, x.size, block)]


def edge_distance_max(x: np.ndarray, block: int) -> float:
    """`M(B) = max_i d_i * rng_{b(i)}`: the worst absolute distance to a block edge."""
    worst = 0.0
    for blk in blocks(x, block):
        rng = float(blk.max() - blk.min()) or 1.0
        u = (blk - blk.min()) / rng
        d = np.minimum(u, 1.0 - u)
        worst = max(worst, float(np.max(d)) * rng)
    return worst


def hull_width(x: np.ndarray, tol: float, block: int) -> int:
    """The width the search will pick for a residual-free stream."""
    span = float(np.ptp(x)) or 1.0
    need = np.log2(max(edge_distance_max(x, block), 1e-300) / (tol * span))
    return SIDE_BITS + EXP_BITS + max(MIN_MANTISSA, int(np.ceil(need)) - 2)


def hull_bits(x: np.ndarray, tol: float, block: int) -> float:
    width = hull_width(x, tol, block)
    nblocks = len(blocks(x, block))
    return (width * x.size + HULL_HEADER_BITS * nblocks + FIXED_HEADER_BITS) / x.size


def flat_bits(x: np.ndarray, tol: float, block: int) -> float:
    total = 0.0
    for blk in blocks(x, block):
        span = float(blk.max() - blk.min())
        bits = 0 if span <= 0 else int(np.clip(np.ceil(np.log2(span / tol)), 1, FLAT_MAX_BITS))
        # each block is packed on its own, so its codes round up to a whole byte
        total += FLAT_HEADER_BITS + 8 * ((bits * blk.size + 7) // 8)
    return total / x.size
