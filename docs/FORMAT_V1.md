# `bzt-flat-v1` — a bounded channel stream (specification + test vectors)

**Status: frozen v1 · 24 December 2026 · Bekzodjon Teoriyasi / BZT-X-QDI**

This document is enough to write a decoder without reading the reference code. Two independent
decoders must agree bit-for-bit on the twenty vectors in
`experiments/robustness/vectors_v1.json`; the test `experiments/robustness/tests/test_vectors.py`
holds the reference to that promise.

## 1. What the format promises

A channel (one 1-D sequence of float64 values) is cut into **blocks**. Each block carries its own
range and its own integer bit width, so the stream adapts to local structure without any
calibration step:

    for every value x in a block with stated span s:   |x - x_hat| <= tol * s

`tol` is chosen **before** the data is seen; `s` is stored in the block header. When `clip < 1`
the range is that central quantile instead of min/max, and values outside it are clamped: the
bound then holds for the `clip` fraction of values that fall inside.

## 2. Stream layout

Everything is little-endian. A stream is a concatenation of blocks; there is no global header.

| offset | size | type | field |
|---|---|---|---|
| 0 | 4 | float32 | `lo` — the low end of the block range |
| 4 | 4 | float32 | `hi` — the high end (for a constant block, `hi == lo`) |
| 8 | 1 | uint8 | `bits` — payload width per value, 0 or 1..16 |
| 9 | 1 | uint8 | `count` — values in this block, 1..255 |
| 10 | ceil(`count` * `bits` / 8) | bytes | payload, MSB-first, zero-padded at the end |

Block boundaries are implicit: a decoder reads the header, computes the payload length from
`count * bits`, skips it, and repeats until the bytes run out. Values are produced in stream
order; concatenating the blocks reconstructs the channel.

## 3. Decoding a block

    span = float64(hi) - float64(lo)
    if bits == 0:   all `count` values are `lo`          (constant block, no payload)
    else:           value[k] = lo + code[k] / (2^bits - 1) * span

`code[k]` is the k-th integer read from the payload, MSB-first: the first `bits` bits of the
payload are the first code, the next `bits` bits the second, and so on. Padding bits at the end
of the payload must be zero.

Encoding is the inverse: with `L = 2^bits - 1`,
`code[k] = round((x[k] - lo) / span * L)`, clamped to `[0, L]`, and
`bits = clamp(ceil(log2(span / tol)), 1, 16)` for a non-constant block (`bits = 0` when
`span == 0`).

## 4. Channels in a matrix

`encode_matrix` wraps several channels of one tensor:

| offset | size | type | field |
|---|---|---|---|
| 0 | 4 | uint32 | `rows` — values per channel |
| 4 | 4 | uint32 | `cols` — number of channels |
| 8 | 4 * `cols` | uint32[] | byte length of each channel stream |
| 8 + 4 * `cols` | sum | — | the channel streams, in order |

## 5. Checksum (optional, recommended across a boundary)

When `checksum` is on, a **CRC32** (zlib polynomial, i.e. `zlib.crc32`) of the whole stream is
appended as a little-endian uint32. A decoder must verify it and reject the stream on mismatch.
Without it a corrupted stream decodes silently — measured at 74 % of mutated streams in
`docs/ROADMAP_CLOSURE.pdf`, which is why this exists.

## 6. Cost

Per block: 10 header bytes. Per value: `bits` bits. For 512-value channels at 64-value blocks
that is 0.156 bit/value of header; at 192-value blocks, 0.052. The sweep in
`docs/SIX_BIT_REPORT.pdf` used 192 because the header stops paying for itself below that.

## 7. Test vectors

`experiments/robustness/vectors_v1.json` holds twenty cases: sine and step signals, a channel
with a single outlier, offset values around 1000, block sizes 1, 32, 64, 96, 128, 192 and 255,
tolerances from 1e-5 to 0.5, a constant channel, sealed streams, and lengths from 3 to 5000.

Each entry records `hex` (the stream), `values`, `bytes`, `bits_per_value` and
`decoded_sha256` (SHA-256 of the decoded float64 array in C order). An implementation is
conformant when all twenty decode to the recorded digest.
