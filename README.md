# BZT-X QDI

> ⚖️ [Research law](https://github.com/bekzodjhan/Bekzodjon-Teoriyasi/blob/main/docs/QONUN.md) · [Archive of lessons](https://github.com/bekzodjhan/Bekzodjon-Teoriyasi/blob/main/docs/arxiv-saboqlar/ARXIV.md) · MIT

> 📌 **Status, proofs and strategy (2026-12-27):** [English](https://github.com/bekzodjhan/Bekzodjon-Teoriyasi/blob/main/docs/STATUS_EN.md) · [O'zbekcha](https://github.com/bekzodjhan/Bekzodjon-Teoriyasi/blob/main/docs/HOLAT_UZ.md). Experiment 2 (KV cache) is planned, not yet run.

**Quantum · Deterministic · Intelligence** — a measurement-first engineering programme for
numerical formats, compression, AI memory and verification.

**Xudoyberdiyev Bekzodjon Xamroqul o'g'li** · MIT · **v0.30.0** · [o'zbekcha](README.uz.md)

> *"When something is important enough, you do it even if the odds are not in your favor."*
> — Elon Musk, *60 Minutes*, 18 March 2012

This repository exists because of that sentence. A direction I had left half-finished —
what actually happens to a probability when it is stored near 1 — is now finished, measured
and testable. The rule here is simple: **a claim without a measurement is a hypothesis, and
is labelled as one.**

---

## Measured advantages

[`docs/ADVANTAGES.en.md`](docs/ADVANTAGES.en.md) ([o'zbekcha](docs/ADVANTAGES.uz.md)) sets out every
direction with its formula and source file.

The strongest result here is not a speed or accuracy number. It is that **ten claims carry a status
and two of them are withdrawn in place** (`CLAIMS.md`), enforced by `scripts/check_retired_claims.py`.
`C-Q03` and `C-Q04` claimed a 5.25-bit win that does not exist; they are marked withdrawn and cannot
be quoted. That discipline is what the other three repositories had to be corrected into.

| direction | ours | verdict |
|---|---|---|
| claims with an explicit status | 10 / 10 | win |
| claims withdrawn in place | 2 | win — the retraction is the evidence |
| int8 at ~8.02 bits vs micro-float at ~8.1 | `0.9834` vs `0.9849` | tie (parity, not a win) |
| perplexity as an instrument below ~6 bits | blind: ppl ~x1.0, top-1 `0.0468` | win — a methodological result |

## The real file: the accounting win does not survive the implementation (v0.30)

The byte table of WP-24 was accounting: it assumed every element's exponent comes free. In a fixed-width format the exponent is stored, and paid for.

| format | real bits/element | file | perplexity | top-1 |
|---|---|---|---|---|
| int8 (`amax`, 8.02 bits) | 8.02 | — | ×1.001 | **0.9849** |
| BFP b=7, block 16 | 8.50 | 6,492,096 B | ×0.999 | 0.9879 |
| BFP b=4, block 16 | 5.50 | 6,492,096 B | **×313** | **0.0468** |
| micro e=3 m=4 | 8.125 | 6,205,680 B | ×0.997 | **0.9834** |
| micro e=2 m=3 | 6.125 | 4,678,128 B | ×1.263 | **0.7089** |
| micro e=4 m=5 | 10.125 | 7,733,232 B | ×1.001 | 0.9894 |

1. Block floating point dies at low bits: one shared exponent per 16 elements cannot cover a key vector, and at 5.5 bits perplexity goes ×313. At 8.5 bits it is fine, but it is dearer than int8.
2. Micro-float at 8.125 bits is *at parity* with int8 (0.9834 against 0.9849) at the same memory. No win.
3. Below 8 bits the micro-float collapses faster than int8 (0.7089 against 0.9453 at 6 bits), and a quality win costs 10.125 bits — more than int8.

**WP-24's headline is withdrawn.** "Token at 5.25 bits (0.656 B, 33 % of fp16) beats int8" counted the mantissa and gave the exponent away. Once the exponent is stored, the best case is parity with int8 at ~8.1 bits, and below that it is worse. The currency wins in the KL, not in the file: the exponent is information too.

What survives: the bound itself, amax dying below 4 bits, perplexity being blind, and the metrics not measuring the same object. Full account: [docs/PACKED_FORMAT.md](docs/PACKED_FORMAT.md).

## The byte table, and a correction (v0.29) — **superseded by v0.30**

> **⚠️ This section is kept as the record of a correction that was itself incomplete.**
> It fixed the *sign* (b bits → b + 1) but still let the **exponent** come free, which is why the
> ≤5.25-bit rows below are **withdrawn**: once the per-element exponent is stored, the best case is
> *parity* with int8 at ~8.1 bits (`docs/PACKED_FORMAT.md`, v0.30). Claim register:
> [`CLAIMS.md`](CLAIMS.md). Nothing below is deleted; the withdrawn sentences are struck in place.

First the correction, because it changes how every earlier number should be read: `store_relative_signed(x, b)` gives `2^b` levels per octave **plus a sign**, so it costs `b + 1` bits, not `b`. Every "b bits" in WP-13…WP-23 is a *mantissa* budget. This strike re-measures at true total widths, including the amortised scale.

| format | bits/element | bytes | vs fp16 | perplexity | top-1 |
|---|---|---|---|---|---|
| `amax 8 total` | 8.02 | 1.003 | 50.2 % | 23.105 | ×1.001 | 0.9849 |
| `rel 8 total` | 8.25 | 1.031 | 51.6 % | 23.077 | ×1.000 | 0.9940 |
| `rel 5 total` | 5.25 | 0.656 | 32.8 % | 23.066 | ×1.000 | 0.9744 |
| `token 5 total` | 5.25 | 0.656 | 32.8 % | 23.068 | ×1.000 | 0.9894 |
| `rel 4 total` | 4.25 | 0.531 | 26.6 % | 23.193 | ×1.005 | 0.9653 |
| `token 4 total` | 4.25 | 0.531 | 26.6 % | 23.162 | ×1.004 | 0.9578 |

Three results:

1. ~~**The currency wins at equal total bits.** 8.25 bits of relative storage against 8.02 bits of int8: top-1 0.9940 against 0.9849, +0.9 points at the same memory.~~
   **superseded by v0.30 (C-Q02):** with the exponent stored, the same width is *parity* with int8, not a 0.9-point win (`docs/PACKED_FORMAT.md`: micro e=3 m=4 at 8.125 bits → 0.9834 vs int8 0.9849).
2. ~~**The product number.** `token` at 5.25 bits (0.656 B, 32.8 % of fp16) reaches top-1 0.9894 — above int8's 8.02-bit 0.9849, with 35 % less memory.~~
   **withdrawn (C-Q03):** 5.25 bits counts the mantissa only. Storing the exponent puts the same quality at ≥8.1 bits; below 8 bits the micro-float is *worse* than int8 (0.7089 at 6.125 bits).
3. ~~**The 4-bit win was a 5.25-bit win.** At 4.25 bits the allocation loses to uniform (0.9578 against 0.9653). The window sits at 5.25 bits, not 4.25.~~
   **withdrawn (C-Q04):** the "window" was a window in mantissa bits. There is no ≤5.25-bit stored format that beats int8 in this measurement.

    fp16     -> 2.00 B, top-1 1.0000
    rel 8    -> 1.03 B (52 %), top-1 0.9940      # survives: parity with int8, not a win
    token 5  -> 0.66 B (33 %), top-1 0.9894      # withdrawn: the exponent was not stored
    rel 4    -> 0.53 B (27 %), top-1 0.9653      # withdrawn: same reason

Byte counts are computed, not written: a packed file format is the next step. Perplexity never moves more than 0.5 %. Full account: [docs/BYTE_TABLE.md](docs/BYTE_TABLE.md).

## The allocation window: a point, not a range (v0.27)

The 4-bit win of WP-20 was tested from both sides. Floor at 2 bits (ALICE, probe-then-store):

| bits | `rel` top-1 | `token` top-1 | difference |
|---|---|---|---|
| 6 | 0.9955 | 0.9925 | −0.30 |
| **4** | 0.9744 | **0.9894** | **+1.51** |
| 3 | 0.9653 | 0.9578 | −0.75 |

Capping the spread (`b_t = clip(budget ± cap)`) keeps the 4-bit win — cap 2 gives
0.9894, the same as unbounded — but does **not** save 6 bits: cap 1
(0.9894) and cap 2 (0.9925) both stay
below uniform's 0.9955.

Three edges, three reasons. At 6 bits uniform relative storage is already at 0.45 % flips, so there
is nothing to allocate and any spread costs. At 4 bits the budget is tight enough to matter and wide
enough to move, which is the only place the allocation pays. At 3 bits and below the floor binds and
the spread collapses.

The honest product rule that comes out of it:

```
if budget == 4:  token allocation (b_t = clip(½ log2 w_t + c, 2, 6))
else:            uniform relative storage
```

The algorithm is not universal; it is a 4-bit regime. Perplexity never moves (×0.999…×1.006).
Full account: [docs/ALLOC_WINDOW.md](docs/ALLOC_WINDOW.md).

**Span gate (wp-23).** The natural repair was to allocate only in layers whose weights span more than
a bit. It cannot fire: the narrowest layer spans 3.8 bits, so a 1- or 2-bit
gate allocates in all 12 layers and the result is identical to ungated. The 6-bit loss survives with
room to spare everywhere, which is the third independent confirmation that the span gates *movement*
and not the direction of the effect. The gate is a recorded dead end.

## Token allocation: the first winning algorithm (v0.26)

Three channel-level weights failed. The bound says why: a channel is not the object the KL is paid
on — mass is. In a cache the mass of a key is the attention it receives, so the allocation belongs
on the token:

```
w_t = sum_rows p(1-p) * s^2        (s = q.k_t / sqrt(d))
b_t = ½ log2(w_t) + const
```

Per-token bits cannot be carried across texts (the indices do not correspond), so the protocol is
the one a real system would use: one probe pass over the sequence (prefill), then store.

| sequence | bits | `rel` top-1 | **`token` top-1** | flips | perplexity |
|---|---|---|---|---|---|
| ALICE (663) | 4 | 0.9744 | **0.9894** | 2.56 % → **1.06 %** | ×1.000 |
| ALICE_LONG (512) | 4 | 0.9785 | **0.9805** | 2.15 % → **1.95 %** | ×0.997 |
| ALICE (663) | 2 | 0.9276 | 0.9110 | — | ×1.010 |

At 4 bits it wins on **both** sequences — 2.4x fewer top-1 flips on ALICE and 1.1x on ALICE_LONG —
with perplexity untouched. At 2 bits it loses: the budget is too thin and the 1-bit floor starves
tokens. That is the working range of the idea.

The mechanism story I predicted was wrong and is recorded: the attention sink gets the *most* bits
(7.6), not the fewest, so the win comes from feeding the sink, not from
starving it. The algorithm stands; the explanation needs revising. The plausible reading is that the
sink's score is huge, so its *relative* error reshapes the whole row, while the low-weight tokens
never win an argmax anyway.
Full account: [docs/TOKEN_ALLOC.md](docs/TOKEN_ALLOC.md).

## The margin weight: derived, moves, loses — thread closed (v0.25)

Top-1 is decided by the margin `m = s_(1) - s_(2) = log(p_(1)/p_(2))`, not by the KL. A channel
error shifts the margin by `dq_c delta_c / sqrt(d)`, so the flip scale is `(dq_c/m)^2` and the
derived weight is

```
w_c = sum_rows (q_(1),c - q_(2),c)^2 / m_i^2
```

At 4 bits, calibrated on `ALICE_LONG`, measured on `ALICE`:

| store | perplexity | vs baseline | top-1 |
|---|---|---|---|
| `rel` (uniform) | 23.066 | ×1.000 | **0.9744** |
| `var` (KL sensitivity) | 23.062 | ×1.000 | 0.9759 |
| `margin` | 23.243 | ×1.007 | **0.9442** |

The margin weight has 23.8 bits of span, so it certainly moves — in the wrong
direction: top-1 falls 3.0 points below
uniform, and perplexity rises. The variance weight is neutral.

Three weights have now been tried at the channel level: the Fisher guess (lost), the derived KL
sensitivity (neutral to marginal), and the derived argmax margin (lost by 3 points). **Channel-level
allocation is not the lever.** The levers are the currency (relative storage: 33x on row KL,
perplexity ×1.00 at 2 bits) and the row-level allocation (99x, WP-13). The refusal is the useful
part: there are now three measured attempts and a reason before anyone spends a quarter on the same
idea.
Full account: [docs/MARGIN_WEIGHT.md](docs/MARGIN_WEIGHT.md).

## The floor: perplexity is blind, top-1 is not (v0.24)

The sweep goes below 4 bits, and adds perplexity as the end metric.

| bits | store | perplexity | vs baseline | top-1 agree |
|---|---|---|---|---|
| 3 | amax | 144.87 | **×6.16** | 0.2461 |
| 3 | rel | 23.53 | **×1.00** | 0.9727 |
| 3 | alloc | 23.60 | **×1.00** | 0.9707 |
| 2 | amax | 2518.37 | **×107.06** | 0.0684 |
| 2 | rel | 23.47 | **×1.00** | 0.9355 |
| 2 | alloc | 23.53 | **×1.00** | 0.9434 |

Baseline perplexity 23.524.

`amax` collapses completely: ×6.16 at 3 bits and
**×107** at 2 bits (2518 against 23.5), with top-1 at
0.0684 — the model stops working. Relative storage at 2 bits keeps
perplexity at **×1.00**, i.e. inside the noise, while its top-1
falls to 0.9355. The allocation still pays there:
0.9434 against 0.9355 — 6.5 % flips
against 5.7 %, 12 % fewer.

The lesson is that the metrics are not the same object. Perplexity watches the distribution and
barely moves; top-1 watches the argmax and moves a lot; `amax` breaks both because it makes the
relative error huge for small elements, where `delta^2/(2p)` explodes. Saying "2 bits is free at
these perplexities" would be half the truth: the distribution survives, the decision does not.
Full account: [docs/THREE_BITS.md](docs/THREE_BITS.md).

**Second text (wp-18b).** The 2-bit perplexity invariance replicates on ALICE (663 tokens, allocation
calibrated on the *other* text): ppl ×1.006, and `amax` is even worse
there (×221). The allocation's top-1 edge does **not** replicate at 2
bits (0.9231 against 0.9276, slightly worse, though its
perplexity is marginally better). At 4 bits it transferred (WP-17); at 2 bits it does not — the
boundary of the claim, recorded and pinned by a test.

**Boundary map (wp-18c).** On `ALICE`, cross-text: at 2 bits the allocation is worse by −0.0045, at
3 bits worse by −0.0075, at 4 bits better by +0.0015. So the cross-text edge of WP-17 is **downgraded
to marginal at 4 bits**: it does not reproduce below that. The self-calibrated win (0.9961 against
0.9766 on a held-out half) stands, and the 2-bit perplexity invariance of relative storage holds
everywhere (×1.003…×1.009). The result forced its own revision.

## Calibration robustness: it transfers (v0.23)

At 4 bits the allocation halved the top-1 flips (WP-16) — on the rows it was calibrated on. A gain
that lives only on its own data is a fit. This is the test that decides it, at 4 bits, against
uniform relative storage at the same budget:

| case | `rel` top-1 | **`alloc` top-1** | `rel` 2nd half | **`alloc` 2nd half** |
|---|---|---|---|---|
| self: 1-yarim → 2-yarim | 0.9785 | 0.9883 | 0.9766 | **0.9961** |
| cross: ALICE_LONG → ALICE | 0.9744 | 0.9759 | 0.9699 | **0.9759** |
| cross: ALICE → ALICE_LONG | 0.9785 | 0.9863 | 0.9766 | **0.9922** |

Calibration is the first half of `ALICE_LONG`; the second half is held out, and it gains
0.9961 against
0.9766 — more than the full sequence,
so it is not a fit. Cross-text it also holds: weights calibrated on `ALICE_LONG` still help on
`ALICE` (0.9759 vs
0.9744), and the reverse direction gains 1.5 points
on the held-out half (0.9922 vs
0.9766).

Said plainly: the loss is a wash in every case (all deltas under 0.005). The allocation buys
**stability** — fewer top-1 flips — not loss. Both texts are from the same book and the budget is a
single point (4 bits); the cross-direction gain on `ALICE` is at the edge of significance.
Full account: [docs/CALIB_ROBUST.md](docs/CALIB_ROBUST.md).

**Headline:** 4 bits with the bound beats 8 bits with `amax` — half the memory and a better
output (top-1 0.9883 against 0.9844, loss 3.1570 against 3.1588). The row-KL of the 4-bit store is
*worse* (1.218e-3 against 6.446e-4): the proxy and the end metric disagree here, and both are
printed.

## Low budget: where the currency splits (v0.22)

At 8 bits the model is lossless, so the allocation had nothing to show. Sweeping the budget down:

| bits | store | loss | Δloss | top-1 agree | row-KL |
|---|---|---|---|---|---|
| 8 | amax | 3.1588 | +0.0008 | 0.9844 | 6.45e-04 |
| 8 | rel | 3.1579 | -0.0001 | 1.0000 | 5.05e-06 |
| 8 | alloc | 3.1581 | +0.0001 | 1.0000 | 4.71e-06 |
| 6 | amax | 3.1717 | +0.0137 | 0.9453 | 1.12e-02 |
| 6 | rel | 3.1590 | +0.0010 | 0.9961 | 8.07e-05 |
| 6 | alloc | 3.1584 | +0.0004 | 0.9961 | 7.62e-05 |
| 4 | amax | 3.4312 | +0.2732 | 0.7402 | 2.45e-01 |
| 4 | rel | 3.1558 | -0.0022 | 0.9785 | 1.28e-03 |
| 4 | alloc | 3.1570 | -0.0011 | 0.9883 | 1.22e-03 |

`amax` (the int8 family) collapses: at 4 bits it adds **+0.2732** to the loss and flips **26 %** of
top-1 tokens, with a row-KL of 2.45e-1. Relative storage degrades gracefully: at the same 4 bits its
loss delta is −0.0022 (noise), top-1 0.9785, and its row-KL is **190x** lower than amax's.

The allocation finally pays at the low end: at 4 bits, same average budget, top-1 flips fall from
**2.15 % to 1.17 %** (1.8x fewer), and at 6 bits the loss delta halves (+0.0004 against +0.0010).
At 8 bits it lands on top of `rel`, exactly as the 3.96-bit span predicted (WP-15).

Worth recording: at 4 bits `alloc` and `rel` have nearly the same row-KL (1.218e-3 vs 1.281e-3, 5 %)
while the top-1 flips halve — **KL understates the gain**, and the end metric is what counts.
Full account: [docs/LOW_BUDGET.md](docs/LOW_BUDGET.md).

## The span rule: necessary, not sufficient (v0.21)

The rule from WP-14b — an integer-bit allocation can only move if the log2 span of its weights
exceeds ~1 bit — was tested as a predictor on four targets of the same model.

| target | weight | span (bits) | bit counts | loss: uniform -> allocated | gain | top-1 |
|---|---|---|---|---|---|---|
| **row** (WP-13) | `d^2/(2p)` | **13.16** | many | — | **KL 99x** | — |
| keys | `sum Var_p(q_.c)` | 3.96 | 3 | 3.157929 -> 3.158071 | **-0.000142** | 1.0000 -> 1.0000 |
| values | `(sum p v)^2` | 7.65 | 5 | 3.158077 -> 3.158003 | +0.000074 | 1.0000 -> 0.9980 |
| `c_fc` | `||column||` | 2.38 | 3 | 3.157986 -> 3.157985 | +0.000002 | 1.0000 -> 1.0000 |

Span is **necessary**: the channel weights of WP-14b span 0.68 bits and the allocation is provably a
no-op; here every target spans more than a bit and every allocation moves. Span is **not
sufficient**: the key allocation has 3.96 bits of room and still loses, because `Var_p(q)` is the
KL sensitivity, not the loss sensitivity — the loss goes through the whole downstream Jacobian. The
value allocation gains +0.000074 on the loss and loses
0.0020 on top-1; both numbers are
reported. At 8-bit relative storage the model is already lossless to five digits, so there is almost
no room left at this budget — the row-level KL of WP-13 is where the difference actually lives.
Full account: [docs/SPAN_RULE.md](docs/SPAN_RULE.md).

## The span rule: where an allocation can help at all (v0.20.1)

The closed loop is now corrected. One measurement bug was found and fixed: the first Fisher weight
sliced the *key* axis (`q[:CALIB]`) when only the *rows* may be calibrated, which made the weights
look wide, gave a random allocation, and lost. With the slice fixed the weights are flat.

| level | weight | log2 span | one unique bit count? | outcome |
|---|---|---|---|---|
| channel | `sum_rows Var_p(q_.c)` | **0.68 bits** | yes (1) | allocation == uniform |
| row | `d^2/(2p)` | **13.2 bits** (p10 6.9) | no | 99x (WP-13) |

An allocation that rounds to integer bits can only move anything if the log2 span of its weights
exceeds about one bit. The attention row gives 13 bits of room; the channel gives 0.7 and the
allocation is provably a no-op (bit-identical to uniform relative 8). That is the structural reason
the bound pays at the row level and not at the channel level.

Still standing from the closed loop: at the same 8 bits, relative storage has **33x** lower row-KL
than `amax`/int8 and flips **no** top-1 token (int8: 0.59 %, loss +0.0010). Full account:
[docs/CLOSED_LOOP.md](docs/CLOSED_LOOP.md).

## Closed loop: the currency survives the model (v0.20)

The rows were measured; a cache stores keys and values. Does the bound's currency reach the logits?

**Yes where it counts.** At the same 8 bits per element, *relative* storage (`rel 8`) gives **33x
lower row-KL** than the `amax` int8 scale (5.05e-06 vs
1.70e-04) and **zero** top-1 flips against int8's 0.59 %.

| store | mean bits | loss | Δloss | top-1 agree | row-KL |
|---|---|---|---|---|---|
| `int8` (amax/254) | 8.00 | 3.1590 | +0.0010 | 0.9941 | 1.70e-04 |
| **`rel 8`** | 8.00 | 3.1579 | -0.0001 | **1.0000** | **5.05e-06** |
| `bound @ 8` (Fisher) | 8.00 | 3.1580 | -0.0000 | 0.9961 | 1.08e-05 |
| `bound @ 12` (Fisher) | 12.00 | 3.1580 | +0.0000 | **1.0000** | **4.11e-08** |

**No at the channel level, and that is recorded as a refusal.** The Fisher-weighted channel
allocation at 8 bits (`bound @ 8`) loses to uniform relative 8: row-KL 1.08e-05
vs 5.05e-06, top-1 0.9961 vs
1.0000. The row-level allocation of WP-13 wins by 99x because it acts on the
very object whose KL is measured; a channel-level weight is a different object and this one is not
the right sensitivity. Calibration is the first 256 tokens, the measurement the whole sequence.
Full account: [docs/CLOSED_LOOP.md](docs/CLOSED_LOOP.md).

## Bits by the bound: the tail earns them (v0.19)

The Bekzodjon bound also says how to *spend* a bit budget. Storing the distance at `b_i` bits of
relative precision gives `delta_i <= d_i 2^-b_i`, so the cost is `sum c_i 2^(-2b_i)` with
`c_i = d^2/(2p)`. Minimising under `sum b_i = B` is water filling, with a closed form:

```
b_i = ½ log2(c_i) + const,   const = B/n - mean(½ log2 c_i)
```

Bits go with `log(d^2/p)`: the head of the row (`p -> 1`) needs few, the tail (`p -> 0`) needs many.
That is the opposite of what an `amax` scale does.

| allocation | mean bits | KL (mean) | p99 | bits@head | bits@tail |
|---|---|---|---|---|---|
| uniform 8 | 8.00 | 5.459e-01 | 2.46e+00 | 8.0 | 8.0 |
| uniform 16 | 16.00 | 3.629e-04 | 2.54e-03 | 16.0 | 16.0 |
| head protect (top 1 % -> 16) | 8.08 | 5.455e-01 | 2.46e+00 | 16.0 | 8.1 |
| **bound @ 8** | 8.00 | **5.522e-03** | 3.33e-02 | **5.5** | **13.1** |
| **bound @ 12** | 12.00 | **5.370e-06** | 3.97e-05 | 15.3 | 20.2 |

At the same 8 bits the bound allocation is **99x better** than uniform, and the `amax` heuristic
(16 bits on the top 1 %) buys **nothing** — it lands exactly on uniform 8. Twelve bits of the bound
beat sixteen bits uniform by 68x. 9 216 real attention rows, GPT-2, identical conditions.

Honest: mixed-precision KV is prior art (KIVI, KVQuant); the claim is the rule and its measurement.
The bound's absolute value is vacuous on a 1e-30 tail — it is used for *ordering*, and the top three
orders agree exactly. Full account: [docs/BOUND_ALLOC.md](docs/BOUND_ALLOC.md).

## The Bekzodjon bound: what a quantised row really costs (v0.18)

The old per-value bound ordered KV stores backwards and the repo said so without an explanation.
Here is the explanation, the corrected bound, and its measurement on 73 728 real attention rows.

**Theorem.** For a row `p` and its stored copy `q`, with `delta_i = p_i - q_i`,

```
KL(p‖q) = Σ_i delta_i^2/(2 p_i) + O(delta^3)        (the linear term cancels: Σ delta_i = 0)
KL(p‖q) ≤ Σ_i delta_i^2/p_i                         whenever |delta_i| ≤ p_i/2
```

The linear term vanishes because both rows are normalised. What remains is **mass-weighted**: an
error `delta` on an element of mass `p_i` costs `delta^2/(2 p_i)`. So the currency of a guarantee is
`delta^2/p`, not `delta`.

**Why the absolute bound lied.** An absolute promise `|p_i - q_i| ≤ u` promises
`KL ≤ u^2 Σ 1/(2p_i)`, which is unbounded as `p_i -> 0` — it promises nothing at all. That is why
`int8` states a bound 22x tighter than `flat 8` and delivers a KL 1.5x worse.

| store | measured KL | bound (predicted) | ratio | rank-corr | stated absolute bound |
|---|---|---|---|---|---|
| `bztd16` rows (16-bit distance store) | 1.40e-07 | 1.52e-07 | 1.08 | 0.964 | relative, data-free |
| `flat 8` keys | 3.15e-05 | 3.15e-05 | 0.999 | 1.0000 | 1.178 |
| `int8` keys | 4.79e-05 | 4.79e-05 | 1.000 | 1.0000 | 0.052 |
| `flat 7` keys | 1.27e-04 | 1.27e-04 | 1.001 | 0.9999 | 2.355 |
| `bztd8` rows (too coarse) | 4.31e-03 | 9.38e-03 | 2.18 | 0.435 | — |

The bound predicts the measured KL to 0.1 % on the three key stores, ranks rows at 1.0000, and
orders all five stores exactly as measured. The 16-bit distance store is 226x better than the best
8-bit key store.

**Honest limits.** The leading term is the classical `KL = ½chi² + O(delta³)` and is not claimed as
new. An 8-bit posit of `d` is far too coarse (its bound is 2.2x loose); 16 bits are needed. The bits
are counted per element, and a row store spends them per probability, not per key value. Full
account: [docs/BEKZODJON_BOUND.md](docs/BEKZODJON_BOUND.md).

## BZT-D: store the distance, then compute in it (v0.17)

A probability near 1 carries its information in `1 - p`. Every value-first format throws that away
at the storage step, and no formula can bring it back. BZT-D stores the distance; the arithmetic
below is the half that makes the storage usable.

**Representation.** For `f ∈ [0,1]`: `d = min(f, 1-f)`, `side = [f > 1/2]`, `f = side ? 1-d : d`
(exact: `1 - d` is a flag flip). The sign bit of the posit carries `side`, so no bit is spent on it.

**The formulas** (`side = 1` means `f = 1 - d`):

```
1 - f        = d                              flag flip, exact
-log f       = -log1p(-d)                     (f = d: -log d)
logit f      = log((1-d)/d)                   one logarithm, not two
f/(1-f)      = (1-d)/d
f ∪ g        = 1 - d_f·d_g                    both near 1
H(f,g)       = -[(1-d_f)·log1p(-d_g) + d_f·log(d_g)]
KL(f‖g)      = d_f·log(d_f/d_g) + (1-d_f)·[log1p(-d_f) - log1p(-d_g)]
JS(f,g)      = ½KL(f‖m) + ½KL(g‖m),   d_m = (d_f + d_g)/2   (no subtraction at all)
```

The KL line is a theorem: the right-hand side contains neither `p` nor `q`, so
`KL(p‖q) = KL(1-p‖1-q)` and the evaluation needs `log1p(-d)`, never `log(1-d)`.

**Measured: 32-bit storage and 32-bit arithmetic, exact 60-digit reference.** Each cell is the
median relative error, and in brackets the share of rows wrong by more than 10 %:

| task | float32 + value form | posit32 + value form | **BZT-D32 + distance form** |
|---|---|---|---|
| KL, `p,q → 1` | 1.0e+00 (68%) | 1.0e+00 (68%) | **2.5e-06 (0%)** |
| KL, `p,q → 0` | 2.6e+00 (68%) | 2.6e+00 (68%) | **2.5e-06 (0%)** |
| cross-entropy, `p,q → 1` | 1.0e+00 (68%) | 1.0e+00 (68%) | **2.1e-08 (0%)** |
| Jensen-Shannon, `p,q → 1` | 1.0e+00 (72%) | 1.0e+00 (72%) | **1.2e-05 (0%)** |
| `-log p`, `p → 1` | 1.0e+00 (64%) | 1.0e+00 (64%) | **2.9e-11 (0%)** |
| `logit p`, `p → 1` | inf (64%) | inf (64%) | **1.9e-08 (0%)** |
| `p/(1-p)`, `p → 1` | inf (64%) | inf (64%) | **7.3e-12 (0%)** |
| softmax loss, margin 0..120 | 0 (19%) | 0 (19%) | **0 (0%)** |
| softmax row / 8×64 KV / 4096 sequence | 1.5e-6 / 1.1e-6 / 1.3e-7 (0 %) | 1.7e-6 / 8.1e-7 / 1.3e-7 (0 %) | 1.7e-6 / 8.1e-7 / 3.3e-8 (0 %) |
| mid-range KL (control) | 8.7e-05 (0%) | 9.5e-05 (0%) | 6.1e-05 (0%) |

**64 bit:** `float64` stores `1 - 2**-k` exactly only up to `k = 53`. Past that the value is gone
and only the distance survives: `f64+f` fails on 20% of the
`k = 20..60` rows, **`bztd64+d` on 0 %**.

**The honest part.** `bztd32` storage with the *value-first* formula measures exactly like float32
(`1.0e+00 (68%)`) — the storage alone buys nothing, because `1-d` still has to be
materialised as a value. The pair is the contribution. Full account:
[docs/BZTD_ARITHMETIC.md](docs/BZTD_ARITHMETIC.md).

---

## Where the theory stands (v0.13, WP-1 … WP-7)

Eleven claims now carry a measurement or a proof, five were refused or corrected, and every
citation is checked. The full account is [docs/SYNTHESIS.md](docs/SYNTHESIS.md) (PDF beside it);
each work package has its own report in `docs/`.

| claim | evidence | status |
|---|---|---|
| bit law: `bits = 6 + max(2, ⌈log₂(M/(τ·S))⌉ − 2) + 128/B` | 261 rows, median error **0.0007 bit** | measured |
| index-free base layer | +0.134 % bits, 36/36 optimal blocks | measured |
| the stated per-value bound orders KV stores **backwards** | 73 728 rows: int8 states 0.052 (22x tighter than flat's 1.178) and delivers a 1.5x worse KL | measured, and now explained: KL = Σδ²/(2p), the Bekzodjon bound |
| KL is convex in bits: removing one costs 4.41× what adding one gains | 24/24 groups | measured |
| break-even encoder speed **0.256651 MB/s**, scale-free | reproduces `cost_fast.json` | reproduced |
| rounding bound `|x−x̂| ≤ span/(2n)` | Z3, `PROOF OK`, CI | proved |
| `flat`'s promise is `tol·span + header_slack`, not `tol·span` | real block: promised 5.4e-9, delivered 2.7e-5 | corrected |
| two-sided bit allocation: the plan is flat (5 %), the budget is not | 132 bits, 3 plans measured; uniform 120 bits costs 3.5× | measured |
| the float32 header bound was not a theorem (`max(|dlo|,|dhi|)` understates 3x) | 10 377 of 20 859 blocks, up to 2.72x | corrected, and it never failed on the corpus |
| BZT-D: the sign bit carries the hull side, the posit carries the distance | 32 bit: 29.1 bits of u vs posit32 26.6, f32 22.6; value error 8.6e-11 vs 8.7e-10 | measured (6 objects) |
| distance arithmetic: `KL(p‖q) = d_p log(d_p/d_q) + (1-d_p) log1p(-d_p) - ...` | cliff: 1.0e+00 (68%) → 2.5e-06 (0%); cross-entropy, JS, logit, softmax loss, 64-bit | measured (14 tasks) |

**Refused, in writing:** the exact allocator beat the heuristics on the model and lost to them in
measurement (4.4 %), because the plan differences are smaller than the model's own error; a closed-form law for `flat` (it is a definition, not a law); the naive
bound (false on Voyager-1 data); "layers do not add up, so the allocator failed" (convexity is the
cause, non-additivity is 19 % of it); and eight novelty claims that belong to zfp, SZ3, posit,
KIVI, KVQuant, LLM.int8(), Pinsker and Gappa — see [docs/PRIOR_ART.md](docs/PRIOR_ART.md).

**Quality:** 324 tests (320 pass, 4 skip), 86 % line coverage of `bztqdi/`, no randomness in the
package, `python3 -m proofs.round_bound` prints `PROOF OK`, and the synthesis is checked against
the JSON it quotes (`experiments/synthesis/tests/test_consistency.py`).

---

## The first result: the softmax precision cliff

**What we did:** measured what each number format does to a softmax probability once the logit margin grows past the format's spacing
**What happened:** below the cliff the format returns p = 1.0 and the gradient is exactly zero; the residual 1 - p is the only thing that carries the information, and formats that store it survive

With logit margin `m = z₁ − z₀`, a probability is `p = σ(m)` and all of its information
sits in the residual `1 − p ≈ e^−m`. Once that residual is smaller than the spacing of the
format holding `p`, the format returns `p = 1.0`, the gradient `p − 1` becomes exactly
zero, and the loss silently becomes zero. Measured against a 60-digit Decimal reference,
margins 0 → 130, no randomness anywhere:

| | bfloat16 | binary32 | posit32 | **BZT-R32** | binary64 |
|---|---|---|---|---|---|
| cliff: first `m` where `p` stores as exactly 1.0 | 6.24 | 17.33 | 20.11 | **37.43** | 37.43 |
| relative error of `1 − p` at `m = 20` | 1.00 | 1.00 | 8.07e-1 | **7.18e-8** | 1.80e-8 |
| smallest student/teacher `δ` visible at `m = 20` | none | none | none | **1e-6** | 1e-7 |
| `Σ(p̂ − y)` violation, 10 classes at `m = 30` | 7.46e-13 | 7.46e-13 | 7.46e-13 | **3.02e-16** | 3.02e-16 |

The theory is matched, not approximated: `ln(2^9) = 6.238` measured 6.24 for bfloat16,
`ln(2^25) = 17.329` measured 17.33 for binary32, `ln(2^54) = 37.430` measured 37.43 for
binary64.

### Does BZT-R32 fix softmax collapse?

**Inside the format, yes** — for the 24 bits it controls. Storing the hull-side distance
`d = min(p, 1−p)` instead of `p` keeps the residual that binary32 destroys, in the same
four bytes, and restores sum-to-zero to binary64 level.

**Beyond the kernel, no format can.** BZT-R32's own cliff is 37.43, which is *binary64's*
cliff inherited from the kernel: a storage codec cannot be more accurate than the value it
is handed. The report states this as a limit, and a test enforces it.

**The root cause is the subtraction.** `1 − p` computed by subtraction is the wrong way to
obtain a residual. `−expm1(log σ(m))` is right, and it removes the cliff at margin **130**
(relative error 1.6e-17) for every format, binary32 included.

| | Change | Effect | Cost |
|---|---|---|---|
| **A** | store probabilities as BZT-R32 | 24 bits more residual, no pipeline change | 4 bytes, 2.2× a binary32 cast |
| **B** | never form `1 − p`; use `log_softmax` + `expm1` | cliff removed at any margin, any format | a code change, no storage |
| **C** | ship residuals, not probabilities (checkpoints, distillation buffers) | binary32 reaches 5.08e-10 at `m = 37` | an interface change |

A and B compose: B removes the kernel limit, A removes the storage limit.

*Read the full report: [`docs/SOFTMAX_CLIFF_REPORT.pdf`](docs/SOFTMAX_CLIFF_REPORT.pdf)
(English, with a two-page Uzbek summary) · audit and P0 ledger:
[`docs/00_AUDIT_P0.md`](docs/00_AUDIT_P0.md).*

---

## The second result: what the codec costs on real data

**What we did:** ran BZT-2L against zfp on six real objects — five SGP4 trajectories and ten years of OMNI2 — at three error targets
**What happened:** the hull code needs 45.9 % fewer bits than zfp at zfp's own measured worst error, and wins on all six objects

BZT-2L is the telemetry codec of the parent repository, vendored here unchanged
(`bztqdi/twolayer.py`, `bztqdi/container.py`) and measured on six real objects: five SGP4
trajectories (ISS, GOES16, Moon, Parker, Voyager1) and ten years of NASA OMNI2, against
ZFP 1.0.1 and against the lossless backends a team would otherwise use.

The question is not "what ratio does it reach" but "how many bits does it need to reach a
**stated** error, and what does that cost in money":

| worst-case error | **BZT-2L** | ZFP 1.0.1 | float32+LZMA-6 | saving vs ZFP | saving vs float64 |
|---|---|---|---|---|---|
| 1e-2 of span | **2.98** bits | 9.13 | 20.56 | **−67.3 %** | −95.3 % |
| 1e-3 of span | **5.28** bits | 10.49 | 20.56 | **−49.7 %** | −91.8 % |
| 1e-4 of span | **8.52** bits | 13.24 | 20.56 | **−35.6 %** | −86.7 % |
| 1e-8 (float32 class) | 22.9 bits | — | 22.4 bits | parity | −64 % |

Median over the six objects, interpolated at equal achieved error (`results/frontier.csv`).

| What it costs (12 satellites, 48 channels, 1 Hz, `1e-3`) | USD/year |
|---|---|
| float64 raw | 92.42 |
| float32 + LZMA-6 | 29.89 |
| uint16 + LZMA-6 | 18.30 |
| ZFP 1.0.1 | **15.16** |
| BZT-2L, Python encoder (0.23 MB/s) | 16.00 |
| BZT-2L at ≥ 5 MB/s | **7.6** (−49.6 % vs ZFP) |

That last row is the honest part. The Python reference encoder is too slow for its own
storage saving to pay off: **break-even is 0.257 MB/s, and the reference measures 0.231** —
1.11× short. At 1 MB/s BZT-2L is 36.9 % cheaper than ZFP end to end; at 5 MB/s and above,
49.6 %. The engineering target is therefore small and specific, and it is stated as a target,
not as a delivered number.

What the ledger offers, concretely:

* an **accuracy knob** — one tolerance per object, the bound verified block by block at
  encode time, and a refusal (not a silent violation) when a tolerance is unreachable;
* **2× fewer bytes than ZFP** at equal error, **12–21× fewer than float64**;
* **decode at 99 MB/s** in pure Python, so the archive stays queryable;
* **missing data priced, not dropped** — OMNI2's gaps are masked and the mask is charged to
  every codec equally;
* a **cost model with a break-even**, so "how much cheaper" is answered in dollars and in
  required throughput, not only in a ratio.

Limits, published with the wins: at float32-class accuracy the advantage is 2 % (nothing);
on slowly varying tabular data such as OMNI2, `float32+LZMA` is within 8 % of BZT-2L and
lossless; and the encoder is the bottleneck until a compiled kernel exists. One competitor
had to be isolated to be measured at all: `zfpy` 1.0.1 segfaults on repeated fixed-rate calls
and at exit, so every ZFP measurement runs in its own child process (`zfp_worker.py`).

*Read the ledger: [`docs/BZT_LEDGER_REPORT.pdf`](docs/BZT_LEDGER_REPORT.pdf) · data flow:
[`docs/figures/bzt_pipeline.png`](docs/figures/bzt_pipeline.png) · rate-accuracy:
[`docs/figures/bzt_rate_accuracy.png`](docs/figures/bzt_rate_accuracy.png) · break-even:
[`docs/figures/bzt_breakeven.png`](docs/figures/bzt_breakeven.png).*

---

---

## The third result: BZT-R32 where the value sits near a boundary

**What we did:** took seventeen fraction channels and asked how many bits of the distance to the nearer boundary each 32-bit format keeps
**What happened:** the formats differ most exactly where a value sits on a boundary: a format that keeps the residual keeps the distance, a format that clips loses it

Take seventeen fraction channels from the same six real objects — orbital phase,
`radius/rmax`, `speed/vmax`, OMNI2 daily coverage and southward-IMF duty — and ask how many
bits of the **distance to the nearer boundary** `u = min(f, 1−f)` each 32-bit format keeps:

| format | `u < 0.05` (8 channels) | `u ≥ 0.05` (9 channels) |
|---|---|---|
| bfloat16 (2 B) | 0.0 bits | 8.0 bits |
| binary32 (4 B) | 16.3 bits | **24.0 bits** |
| posit32 (4 B) | 20.3 bits | **28.9 bits** |
| **BZT-R32 (4 B)** | **24.0 bits** | 24.0 bits |
| binary64 (8 B) | 53.0 bits | 53.0 bits |

Near the boundary BZT-R32 keeps **+7.7 bits over binary32** and **+3.7 over posit32** in the
same four bytes (GOES16 radius: 14.3 → 25.6 bits). In the middle it gains nothing and
**posit32 wins** — measured crossover at `u ≈ 0.03`, which is what the decision map in the
report encodes. Limits are in §5 of the report: it relocates precision, it does not add it.

*Report: [`docs/BZTR32_BOUNDARY_REPORT.pdf`](docs/BZTR32_BOUNDARY_REPORT.pdf) · bit layout:
[`docs/figures/bztr32_layout.png`](docs/figures/bztr32_layout.png) · measurement:
[`docs/figures/bztr32_boundary.png`](docs/figures/bztr32_boundary.png) · decision map:
[`docs/figures/bztr32_decision_map.png`](docs/figures/bztr32_decision_map.png).*


---

## The fourth result: the encoder now pays for itself

**What we did:** wrote `bztqdi/fast2l.py`, a vectorised path that keeps the reference's decisions and drops its per-candidate re-decoding
**What happened:** the encoder passed its break-even: 0.231 MB/s against 0.257 MB/s became faster than break-even, so storing fewer bytes also costs less

v0.2 ended with an honest limit: the Python encoder ran at 0.231 MB/s against a break-even of
0.257 MB/s, so BZT-2L stored fewer bytes but cost more money. That limit is now closed by
`bztqdi/fast2l.py`, a vectorised path that keeps the reference's **decisions** and drops the
work that does not change them (analytic candidate scoring, a sound size prune, numpy varints,
one pack for the winner):

| object | reference | vectorised | speed-up | bytes |
|---|---|---|---|---|
| GOES16 | 0.23 MB/s | **3.12 MB/s** | 13.4× | +0.00 % |
| ISS | 0.13 MB/s | **3.44 MB/s** | 26.5× | +7.85 % |
| Moon | 0.26 MB/s | **3.13 MB/s** | 12.1× | +0.00 % |
| Parker | 0.19 MB/s | **3.46 MB/s** | 18.0× | +2.68 % |
| Voyager1 | 0.24 MB/s | **3.04 MB/s** | 12.5× | +0.00 % |
| OMNI2 | 0.12 MB/s | **3.89 MB/s** | 32.7× | +0.00 % |

**102/102 streams are byte-identical to the reference** (every channel of every object at
1e-2/1e-3/1e-4; decoded gap 0.0), enforced by a test and a CI step. Decode is 119 MB/s.

The ledger's cost model, re-run with the measured speed: a 12-satellite constellation at 1e-3
costs **8.20 USD/year instead of 15.16 for ZFP (−45.9 %)** and 92.42 for float64 (−91.1 %).
The trade-off is published too: raw-size candidate ranking makes the stream **+3.7 % larger**
in the median case and +7.85 % on ISS (four of six objects are unchanged).

*Report: [`docs/STAGE_REPORT_v0.4.pdf`](docs/STAGE_REPORT_v0.4.pdf) · speed:
[`docs/figures/bzt_fast_speed.png`](docs/figures/bzt_fast_speed.png) · cost:
[`docs/figures/bzt_fast_cost.png`](docs/figures/bzt_fast_cost.png).*

---

## The fifth result: measured inside GPT-2 124M — one win, one honest defeat

**What we did:** applied storage formats inside a real GPT-2 forward pass and compared the logits
**What happened:** one format wins on logits, one loses; both are reported, and the loss is kept in the README

Everything below runs inside the published `gpt2` checkpoint with a real byte-level BPE
tokenizer and 256 tokens of public-domain prose; the forward pass is numpy code in this repo,
so a storage format can be applied **inside** the model and the logits compared afterwards.

**The win — KV cache.** Keys and values encoded with BZT-2L at a 1e-2 channel tolerance:
**11.93 bits/value, 2.68× smaller than float32**, and the model does not notice: mean NLL
3.1815 → 3.1817 (**+0.00026 nats/token**), top-1 answer unchanged. At 1e-3: 14.94 bits/value,
ΔNLL +0.00124. That is 4,718,592 cached values at 256 tokens.

**The defeat — attention maps.** BZT-R32 does **not** win here: across 36 (layer, head) maps it
is *exactly* binary32 on 13 of them, up to 47 % better on concentrated heads, 6 % worse at
worst — while **posit32 is 7–20× better than binary32 at the same four bytes**. The hypothesis
that concentrated attention is BZT-R32's home is therefore rejected, in writing, with data.
For attention, use posit32; for the KV cache, use BZT-2L; BZT-R32 stays where the residual *is*
the quantity.

**The kernel (A1).** 10 M values: encode **57.7 ms** (1.39 GB/s), decode **38.9 ms**, bit-exact
against the reference. Roadmap target was <50 ms; encode misses it and the report says so.

*Report: [`docs/AI_ATTENTION_REPORT.pdf`](docs/AI_ATTENTION_REPORT.pdf) · KV cache:
[`docs/figures/ai_kv_cache.png`](docs/figures/ai_kv_cache.png) · attention maps:
[`docs/figures/ai_attention_maps.png`](docs/figures/ai_attention_maps.png).*

---

---

## The sixth result: we corrected our own KV-cache claim, and shipped the mode that fixes it

**What we did:** re-ran the KV-cache claim against int8 per-channel packing instead of float32
**What happened:** the claim was true against the wrong opponent: against int8 the hull codec loses on both axes, and the mode that fixes it was shipped with a correction banner

v0.5 reported "2.68× smaller than float32" for the KV cache. True — and measured against the
wrong opponent. Against **int8 per-channel packing** the hull codec loses on both axes:

| store | bits/value | mean per-token KL |
|---|---|---|
| int8 (per-channel) | **8.06** | **3.8e-5** |
| hull (BZT-2L) 1e-2 | 10.96 | 1.87e-3 |
| **flat 1e-1** (new) | **6.80** | 1.84e-3 |
| **flat 3e-2** (new) | 8.53 | 2.34e-4 |
| **flat 1e-2** (new) | 10.09 | **2.11e-5** |

The reason is structural: the hull code spends one side bit, five exponent bits and at least
three mantissa bits per value, so it **cannot go below ~9 bits** however coarse the tolerance
gets (measured plateau: 8.97 bits from tol 0.3 down to 0.06). A KV cache is not the question
that format was built for.

**What we shipped instead:** `bztqdi/flat.py`, the complementary configuration of the same
codec — block-uniform min/max, bit width from the tolerance, real packed bitstream, bound
honoured per block. It reaches the same KL as the hull codec **four bits cheaper**, and unlike
int8 it makes a promise before it sees the data: `|x − x̂| ≤ tolerance`.

**Where we still lose, in writing:** at a fixed 8 bits int8 is better (3.8e-5 against 2.3e-4).
Our case is the guaranteed bound and the continuous 4–12 bit knob, not raw bits at 8.

**A hypothesis that failed:** weighting key dimensions by the model's own query statistics
(`qalloc`) changed the size by 0.03 bits and the KL by nothing. Recorded, not hidden.

*Report: [`docs/KV_SQUEEZE_REPORT.pdf`](docs/KV_SQUEEZE_REPORT.pdf) · figure:
[`docs/figures/kv_quality_per_bit.png`](docs/figures/kv_quality_per_bit.png).*

---

## The seventh result: a six-bit target, set in advance, missed — with three measured reasons

**What we did:** promised to beat int6 (6.06 bits, per-token KL 6.2e-4) at six bits, in advance
**What happened:** the target was missed, and three measured reasons are recorded instead of a reinterpretation

v0.6 promised to beat **int6 (6.06 bits, per-token KL 6.2e-4)** at six bits using clipping,
bigger blocks and per-tensor precision. Result, every row a full forward pass at 6.0 ± 0.2 bits:

| configuration | bits/value | per-token KL |
|---|---|---|
| flat, block 64 | 6.11 | 6.22e-3 |
| flat, block 64, clip 0.995 | 6.07 | 7.18e-3 |
| flat, block 128 | 6.14 | 3.92e-3 |
| **flat, block 192** | **6.08** | **2.96e-3** |
| flat, block 192, clip 0.995 | 6.01 | 1.93e-2 |
| flat, per-tensor allocation | 5.99 | 2.85 |
| **int6** | **6.06** | **6.20e-4** |

**int6 still wins by 4.8×.** What the stage did produce:

1. **Block size works**: 64 → 192 is a **2.1×** quality gain at the same bit count (header cost
   falls from 1.0 to 0.33 bit/value).
2. **Clipping hurts**, at every block tested, worst at the best block. Recorded, and
   `flat.outlier_fraction()` now reports how many values lose the bound instead of assuming.
3. **A local derivative is not an allocator.** Per-tensor tolerances from measured sensitivity
   (55× spread) produced KL 2.85 unbounded and 2.54e-2 even bounded to ±1 bit — because the
   sensitivity is measured at 1e-2 and then extrapolated over a 4× range, where the softmax
   response is no longer linear. The failure mode is diagnosed in the report; end-to-end
   sensitivity (288 forward passes per map) is the roadmap item it creates.

*Report: [`docs/SIX_BIT_REPORT.pdf`](docs/SIX_BIT_REPORT.pdf).*

---

## The eighth result: the roadmap closed — 6 done, 2 partial, 1 missed, 6 open, 9 blocked

**What we did:** gave all 24 roadmap items a status and the evidence behind it
**What happened:** 6 done, 2 partial, 1 missed, 6 open, 9 blocked — including the ones that failed

`docs/ROADMAP_0.3.md` listed 24 items with acceptance tests. All 24 now have a status and the
evidence behind it (`docs/ROADMAP_CLOSURE.pdf`), including the ones that failed. Two things came
out of the closure itself:

**A defect found and fixed (B3, fuzzing).** 100 000 deterministically mutated streams through
`fast2l`, the container and the new flat mode: **0 crashes, worst case 0.6 ms**, reproducible
from a seed. But the counts were ugly where it matters: **flat silently accepted 74 % of
corrupted streams** (no integrity check), the container 21 %, `fast2l` 3 %. Flat now carries an
optional **CRC32** — 4 bytes per channel, 0.06 bit per value — and a test pins that the sealed
stream rejects what the bare stream would have accepted.

**The softmax recipe shipped (C1).** `bztqdi/stable.py`: at margin 130 a float32 store of
`log q` keeps the residual to **<1e-4 relative** while `1 - p` in float32 returns exactly zero.
Seven tests, including the one that shows the gradient surviving where `p - 1` collapses.

**Status in one line each:** A1 partial (bit-exact ✓, 57.7 ms vs <50 ms ✗) · A2 open ·
A3 done-and-corrected · A4 open · A5 blocked (no GPU) · A6 done (100 k values, 6 batch shapes,
0 mismatches) · B1 partial (byte-exact ✓, 3.28 vs ≥5 MB/s ✗) · B2 negative in the KV setting ·
B3 done + fix · B4 open · C1 done · C2 done · C3 missed (and corrected) · C4 done · D1/D2/E/F
blocked · D3/D4 open.

*Report: [`docs/ROADMAP_CLOSURE.pdf`](docs/ROADMAP_CLOSURE.pdf).*

---

## The ninth result: our own harness was wrong — the keys were paid for and never used

**What we did:** audited the KV-cache harness after an end-to-end anomaly
**What happened:** `kv_store` ran after the attention scores were formed, so quantised keys were encoded, counted, and ignored; every quality number from v0.5 to v0.8 was optimistic, and the tables were reissued

For four releases the KV-cache harness called `kv_store` **after** the attention scores were
formed. Quantised keys were encoded, counted in the bytes, and then ignored: every quality number
from v0.5 to v0.8 was measured on values only. It was found by an anomaly — an end-to-end
allocator returned **exactly zero** gain for all twelve key groups — not by reading the code.

Corrected (512 tokens, 4,718,592 values):

| store | bits/value | per-token KL (published → corrected) |
|---|---|---|
| int8 | 8.06 | 3.8e-5 → **7.68e-5** |
| int6 | 6.06 | 6.2e-4 → **1.27e-3** |
| hull 1e-2 | 10.96 | 1.87e-3 → **3.00e-3** |
| flat 1e-1 | 6.80 | 1.84e-3 → **2.24e-3** |
| flat 3e-2 | 8.53 | 2.34e-4 → **2.55e-4** |
| flat 1e-2 | 10.09 | 2.11e-5 → **2.08e-5** |
| flat 3e-2 + qalloc | 8.50 | 2.34e-4 → **2.11e-4** |

Three verdicts moved: int6's six-bit lead is **3.5×** (not 4.8×), the best block is **128** (not
192, and 1.8× not 2.1×), and query-weighted allocation is a **small win** (17 %) rather than a
no-op — it was invisible because it only reallocates keys. Four regression tests make the bug
unrepeatable.

**The three strikes, on top of the fix:**

1. **End-to-end allocator → still a loss.** 26 forward passes measuring every group's true value:
   allocated 6.06 bits gives KL **4.42e-3**, worse than uniform (3.23e-3) and 3.5× behind int6.
   The probes explain it: summing the twelve best gains predicts −5.39e-3, the measurement gave
   +1.19e-3. **Per-layer KL is not additive**, and a bit removed costs more than a bit added
   gains. Allocation is exhausted.
2. **Selling the bound → the claim died.** int8's stated bound (5.24e-2) is *tighter* than flat's
   median per-value bound (1.5e-1), so "tighter worst case" is false. But the audit produced
   something better: int8 has the tighter bound and a **3.2× worse worst-case score error** and
   **1.8× worse attention-row drift**. Value bounds do not predict attention damage.
3. **Format v1 frozen → a real artifact.** `docs/FORMAT_V1.md` + **20 test vectors** + an
   **independent decoder written from the spec** that reproduces every `decoded_sha256` exactly.

*Report: [`docs/HARNESS_FIX_REPORT.pdf`](docs/HARNESS_FIX_REPORT.pdf).*

---

## The tenth result: the KV cache is closed, and so is flat's product claim

**What we did:** measured six quantiser families at six bits on the corrected harness, and put flat v1 against zfp on real telemetry
**What happened:** int6 wins and it is not ours; flat wins 5 of 18 rows while the hull code wins 18 of 18 — both claims closed with the numbers attached

Six quantiser families, two context lengths, one corrected harness, and one winner that is not
ours. At six bits, every row spends 6.06 bits per cached value:

| family | per-token KL (512 / 1024 tokens) |
|---|---|
| **int6, per-channel (63 levels, no header)** | **1.27e-3 / 1.65e-3** |
| k5 / v7 split | 2.50e-3 / 4.72e-3 |
| flat, block 128 | 3.57e-3 / — |
| flat + 24-probe allocation | 4.42e-3 / — |
| k8 / v4 split | 7.09e-3 / 8.70e-3 |
| k4 / v8 split | 1.02e-2 / 2.18e-2 |
| flat, block 128, clip 0.995 | 7.03e-2 / — |
| k3 / v9 split | 5.71e-2 / 1.27e-1 |

Three reasons, all measured: a block header costs 0.31 bit/value (5 % of a six-bit budget);
per-channel granularity is enough; and **asymmetric precision does not transfer** — values gain
3× more per bit at the margin, but taking a bit *away* from keys costs far more than that gain,
the same non-additivity that killed the layer allocator.

**Then the format was tested where the programme wins.** Flat v1 against zfp at zfp's own
measured worst error, six real ledger objects: flat wins **5 of 18** rows (all on the smooth
orbital object, up to 1.63×), loses badly on the jumpy ones, and the hull code wins **18 of 18**
by 1.4–4.3×. One exception is recorded rather than hidden: at the tightest target on GOES16 flat
needs **8.71 bits** where the hull code needs **9.45** — its 9-bit floor, seen from below.

**A defect found on the way:** `flat.encode_channel` accepted NaN and inf and encoded them as
garbage. It now refuses them, with a test.

*Report: [`docs/KV_BOUNDARY.pdf`](docs/KV_BOUNDARY.pdf).*

---

## The measured win: 57.1 % fewer bits than zfp on every row, and tuning buys 4.6 % more

**What we did:** searched block sets and container backends per object and target, keeping only configurations whose decoded worst error is within the target
**What happened:** 95.93 bits against zfp's 223.84 over 18 rows: 57.1 % fewer, 18 of 18 rows won by 1.38x to 7.35x, and tuning itself bought 4.6 % (max 28.3 %)

Six real telemetry objects, three error targets, eighteen rows. Every row is encoded, decoded,
and kept only if the **decoded** worst error is within the target — no analytic bound is trusted.

| | total bits (18 rows) | against zfp |
|---|---|---|
| zfp | 223.84 | — |
| hull code, ledger default | 100.55 | 2.23x fewer |
| **hull code, tuned** | **95.93** | **2.33x fewer, 57.1 % saving** |

**18 of 18 rows win**, by **1.38x to 7.35x**. The best row is Voyager1 at the loosest target:
**1.91 bits against zfp's 14.00** — 86.4 % fewer bits at the same worst error.

**The tuning is an algorithm, not a knob-fiddle:** for each object and target, three block sets
(512…16384, 64…4096, 64…16384) × container backends, feasibility by decoded error, objective =
smallest stream. It picks the **small** block set in **8 of 18** rows — always on the channels
that jump, where a 512-value block straddles the jump and pays for it in every value. Gain:
**4.6 %** overall, **5.7 %** mean, **28.3 %** at best (Voyager1 3.31 → 2.58 bits). The backend is
`lzma6` in all 18 rows.

**Speed, stated as precisely as the win:** encode median **0.924 s against zfp's 0.0003 s** — we
are **2749x slower**, pure Python against compiled C. Decode is **1.0 ms against 0.3 ms**, 3.1x.
Zichlik bizniki, tezlik zfp niki — and both numbers are in the same table so nobody has to guess.

*Report: [`docs/TUNING_REPORT.pdf`](docs/TUNING_REPORT.pdf).*

## Run it

---

## The speed strike: 26.7x faster at +6.9 % bits, and still 54.2 % denser than zfp

**What we did:** vectorised the residual-index LEB128 (one Python call per value, twice per
candidate, was the hot path), memoised repeated candidates, hot-started the width bisection and
pruned the residual scan — then measured the `fast=True` container path, which scores candidates
by raw size instead of lzma6 size.

**What happened:** the search is **6.8x faster and ships byte-identical streams** (60 sha256
hashes pinned by a test). End to end the fast path is **26.7x faster** for **+6.9 % bits**
(median +4.1 %), so the total is **102.54 bits against zfp's 223.84 — 54.2 % fewer, on the fast
path**, still **18/18 rows won** by 1.35x–7.49x. Five rows lose no bits at all. zfp is still
100x faster to encode; that remains published.

*Report: [`docs/SPEED_REPORT.pdf`](docs/SPEED_REPORT.pdf).*


```bash
pip install -r requirements.txt
pip install -r requirements-bench.txt            # ZFP + backends; best-effort, optional

python3 -m pytest experiments -q                 # 118 tests, ~5 min (the ledger spawns ZFP)
python3 -m experiments.softmax_cliff.run         # results/*.json + results/*.csv
python3 -m experiments.softmax_cliff.charts      # docs/figures/*.png
python3 -m experiments.bzt_ledger.run            # ledger: 6 real objects, ~2.5 min
python3 -m experiments.bzt_ledger.charts         # five ledger figures
python3 -m experiments.bztr32_boundary.run       # boundary experiment, ~1 s
python3 -m experiments.bztr32_boundary.charts    # bit layout, measurement, decision map
python3 -m experiments.bzt_fast.run              # byte identity + speed + cost, ~1 min
python3 -m experiments.bzt_fast.charts           # speed vs break-even, cost
python3 -m experiments.ai_attention.run          # GPT-2 KV cache + attention maps, ~3 min
python3 -m experiments.ai_attention.charts       # KV cache, attention maps
python3 -m experiments.kv_squeeze.run            # quality per bit: codec vs int8/int4/bf16
python3 -m experiments.kv_squeeze.charts         # the quality-per-bit figure
python3 -m experiments.kv_squeeze.sweep          # the six-bit grid: blocks, clipping, allocation
python3 -m experiments.robustness.fuzz          # 100 k mutated streams, deterministic seed
python3 -m experiments.kv_squeeze.bound          # stated bounds vs measured worst cases
python3 -m experiments.kv_squeeze.alloc_e2e      # 26 forwards: is allocation worth anything?
python3 -m experiments.robustness.vectors        # 20 spec vectors + independent decoder
python3 -m experiments.kv_squeeze.mixed          # the K/V split table, both contexts
python3 -m experiments.kv_squeeze.telemetry_flat # flat v1 against zfp on real telemetry
python3 -m experiments.bzt_ledger.tune           # block/backend search, 18 rows, resumable
```

Every table above is regenerated by the second command. `results/meta.json` records the
Python and numpy versions and the platform; `results/cliff.json` is compared against a
fresh measurement by a regression test, so the paper cannot drift away from the code.

---

## What is inside

```
bztqdi/
  formats.py       bfloat16, binary32/64, posit16/32, BZT-R32 (encode/decode, self-contained)
  gold.py          60-digit Decimal reference: sigma, 1-sigma in closed form, softplus
  twolayer.py      BZT-2L codec, vendored unchanged from the parent repository
  container.py     one object = one container (all channels, then LZMA-6)
experiments/softmax_cliff/
  softmax.py       cliff location, residual fidelity, gradient collapse, sum-to-zero,
                   distillation resolution, log-domain control, throughput
  run.py           -> results/*.json, results/*.csv
  charts.py        -> docs/figures/*.png
  results/         every number in the report, as raw JSON and CSV
  tests/           27 tests: theory, format contract, gold values, controls, regression
experiments/bzt_ledger/
  datasets.py      the six real objects + SHA-256 inventory + missing-value masking
  ledger.py        rate-accuracy, speed, lossless and uint16 baselines
  zfp_worker.py    ZFP in its own process (zfpy 1.0.1 crashes otherwise)
  cost.py          storage + egress + measured CPU -> USD/year, and the break-even speed
  run.py           -> results/{ledger,frontier,speed,cost,inventory}.{csv,json}
  charts.py        -> pipeline schematic, rate-accuracy, Pareto, cost, break-even
  tests/           21 tests: codec bound, interpolation, cost algebra, isolation, hashes
experiments/bztr32_boundary/
  fractions.py     real fractions + u = min(f, 1-f) + bits-of-u metric
  boundary.py      per-channel measurement, one-ulp bound, decision map
  run.py           -> results/{boundary,sweep}.{csv,json}
  charts.py        -> bit layout, boundary curve, decision map
  tests/           17 tests: codec contract, one-ulp floor, pinned claims
experiments/bzt_fast/
  run.py           identity (102 configs) + speed + cost with the measured encoder
  charts.py        -> speed vs break-even, annual cost
  tests/           7 tests: byte identity, varints, corrupt stream, pinned cost
experiments/robustness/
  fuzz.py          deterministic xorshift mutation engine (no RNG in the package)
  tests/           6 tests: no defects, reproducible, checksum, batching bit-exactness
experiments/kv_squeeze/
  variants.py      hadamard, delta, per-channel and query-weighted allocations
  stores.py        the codec vs int8/int6/int4/bfloat16, bytes counted as paid
  flat.py          block-uniform mode -> promoted to bztqdi/flat.py
  run.py           14 full forward passes -> results/quality.csv
  sweep.py         six bits: block size, clipping, per-tensor allocation
  bound.py         stated per-value bounds vs measured worst-case attention damage
  alloc_e2e.py     end-to-end allocator: 24 measured probes, one fixed budget
  mixed.py         keys and values with different bit widths, both contexts
  telemetry_flat.py  flat v1 against zfp at zfp's own measured worst error
  tests/           10 tests: bound, stream, floor, clipping, pinned verdicts
experiments/ai_attention/
  model.py         GPT-2 124M in numpy (safetensors reader, BPE tokenizer, forward)
  kv.py            KV cache quantised per channel with the shipped codec
  run.py           kernel + KV cache + attention maps -> results/*.csv|json
  charts.py        -> KV cache (bits vs NLL), attention maps (error + head concentration)
  tests/           9 tests: tokenizer, model sanity, KV bound, pinned verdicts
data/              6 real npz objects (2.1 MB) + provenance, pinned by hash
docs/
  00_AUDIT_P0.md            inventory, claim/evidence ledger, risk register, task board
  SOFTMAX_CLIFF_REPORT.md   the report (source)
  SOFTMAX_CLIFF_REPORT.pdf  the report (8 pages, EN + UZ summary)
  BZT_LEDGER_REPORT.md      compression/accuracy/speed/cost ledger (source)
  BZT_LEDGER_REPORT.pdf     the ledger (EN, with an Uzbek summary)
  BZTR32_BOUNDARY_REPORT.md/.pdf   where BZT-R32 earns its four bytes
  STAGE_REPORT_v0.4.md/.pdf what we built, what changed, which checks prove it
  AI_ATTENTION_REPORT.md/.pdf  KV cache 2.68x, and an honest defeat on attention maps
  KV_SQUEEZE_REPORT.md/.pdf    the correction: int8 beats the hull codec, flat mode fixes it
  SIX_BIT_REPORT.md/.pdf       the missed six-bit target and the diagnosis
  ROADMAP_CLOSURE.md/.pdf      all 24 roadmap items with a status and the evidence
  HARNESS_FIX_REPORT.md/.pdf   the harness bug, corrected tables, three strikes
  FORMAT_V1.md                 bzt-flat-v1 spec (20 vectors, independent decoder)
  KV_BOUNDARY.md/.pdf          six families at six bits, and flat against zfp on telemetry
  TUNING_REPORT.md/.pdf        the win: 57.1 % fewer bits than zfp, row by row
  SPEED_REPORT.md/.pdf         the speed strike: 26.7x faster, byte-identical search
  ROADMAP_0.3.md            what is left, with acceptance tests
  figures/                  ten measured figures (five per experiment)
  plan/                     programme charter: master plan, task register, this brief
scripts/md2pdf.py           Markdown -> PDF
```

---

## Programme status

| Stage | What | State |
|---|---|---|
| P0 | repository audit, claim/evidence ledger, risk register | **done** — `docs/00_AUDIT_P0.md` |
| P1 | formal numerical specification, reference codec | **partial** — formats specified and tested for this use case |
| P2 | benchmark harness with baselines, seeds, versions | **done** for both experiments |
| P3 | property/fuzz/differential tests, invariants | **partial** — 27 tests, fuzz and SMT pending |
| P4 | adaptive coefficient optimiser | partially measured — the rate-accuracy frontier is the input it needs |
| P4b | compiled BZT-2L encoder (break-even is 0.26 MB/s) | not started — the named next step |
| P5 | one AI memory / KV-cache use case | not started — the natural next step |
| P6 | one forecasting use case | not started |
| P7 | quantum feasibility case | not started |
| P8 | GPU/HPC profiling and kernels | not started — needs a CUDA machine |
| P9 | independent reproduction and publication | not started |

---

## Rules this repository does not break

1. **No unmeasured claim.** Every number points to a file in `results/` and a command that
   regenerates it. Hypotheses are labelled `H`, facts `C` (see the P0 ledger).
2. **No randomness.** Sample sets are van der Corput sequences, the reference is Decimal,
   and a test scans the source for `random` to keep it that way.
3. **Lossless and lossy never mixed.** This experiment is about error-bounded storage.
4. **Limits are published with the wins.** BZT-R32 is bit-identical to binary32 below 0.5;
   it does not reduce accumulation drift; posit32 beats it on ordinary probabilities; ZFP
   is faster than the BZT-2L codec. Each of those sentences is a measurement, not a
   concession.
5. **No synthetic data, ever.** If a dataset could not be obtained, the item stays open
   instead of being replaced with something convenient.

---

## Related work in the same programme

The compression side of BZT lives in the parent repository,
[`bekzodjhan/Bekzodjon-Teoriyasi`](https://github.com/bekzodjhan/Bekzodjon-Teoriyasi):
`bztx/` (BZT-2L spacecraft-telemetry codec, v2.0, verified against ZFP on 30 real channels
and ten years of OMNI2) and `bench/` (BZT-R32 against binary32/64 and posit), from which the
formats used here are vendored unchanged.

## Cite

```bibtex
@misc{bztqdi2026,
  author = {Xudoyberdiyev, Bekzodjon Xamroqul o'g'li},
  title  = {BZT-X QDI: the softmax precision cliff, measured},
  year   = {2026},
  note   = {v0.1.0. Five formats against a 60-digit reference, margins 0-130,
            deterministic and reproducible},
  url    = {https://github.com/bekzodjhan/Bekzodjon-BZT-X-QDI}
}
```

MIT licensed. A counter-example is more useful than a confirmation — open an issue with the
data and the command that produced it.
