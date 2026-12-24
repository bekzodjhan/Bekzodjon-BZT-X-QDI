# BZT-R32 at the boundary: what four bytes keep when the value sits near 1

**Bekzodjon Teoriyasi / BZT-X-QDI — boundary report v0.3.0 — 24 December 2026**

A measurement of what binary32, bfloat16, posit32 and BZT-R32 keep of a fraction `f` in
`[0, 1]` when the quantity an engineer actually needs is the **distance to the nearer
boundary**, `u = min(f, 1 − f)`. Seventeen fraction channels are derived from the six real
objects already in this repository; every number below is produced by
`python3 -m experiments.bztr32_boundary.run`.

## 0. O'zbekcha xulosa (qisqa)

**Nima qilindi.** BZT-R32 o'zining 4 baytida `f` ni emas, **chekkagacha masofa `d = min(f, 1−f)`
ni** saqlaydi. Savol: bu haqiqiy telemetriyada nimani beradi? Olti haqiqiy obyektdan 17 ta
kasr kanali olindi — orbital faza, radius/rmax, tezlik/vmax, OMNI2 kunlik qamrov va janubiy
IMF ulushi — va "chekkagacha masofa necha bit saqlanib qoldi" o'lchandi.

| Format (4 bayt) | `u < 0.05` (8 kanal) | `u ≥ 0.05` (9 kanal) |
|---|---|---|
| bfloat16 (2 B) | 0.0 bit | 8.0 bit |
| binary32 | 16.3 bit | **24.0 bit** |
| posit32 | 20.3 bit | **28.9 bit** |
| **BZT-R32** | **24.0 bit** | 24.0 bit |
| binary64 (8 B) | 53.0 bit | 53.0 bit |

**Asosiy natija.** Chekkaga yaqin kanallarda BZT-R32 binary32 dan **+7.7 bit**, posit32 dan
**+3.7 bit** ko'proq saqlaydi — bir xil 4 baytda. Masalan GOES16 radiusi (`u ≈ 3.0e-4`):
binary32 14.3 bit, BZT-R32 25.6 bit.

**Halol chegara.** O'rtada (`u ≥ 0.05`) BZT-R32 hech narsa yutmaydi: u yerda **posit32**
yaxshiroq (28.9 ga qarshi 24.0), chunki uning 30 bitli kasr qismi ishlaydi. Ya'ni "BZT-R32
hamma joyda eng yaxshi" degan da'vo **noto'g'ri** — u faqat chekkada yutadi, va aynan shu
uning dizayn maqsadi. Krossover nuqtasi o'lchandi: `u ≈ 0.03` (3-rasm).

## 1. Why this question, and why it is not the softmax report again

The softmax report measured a probability near 1 in an AI kernel. This one asks the same
question about **physical telemetry**: are there real channels where the engineering value is
a small difference from a boundary? Yes, and they are ordinary:

* `radius/rmax` and `speed/vmax` of a near-circular orbit — the deviation from 1 is the
  eccentricity signal; storing `f` at magnitude 1 throws that deviation away,
* `coverage` — the rolling fraction of valid hourly samples in OMNI2, which sits at 0.98-1.0
  and whose complement is the outage fraction,
* `duty` — the rolling fraction of hours with a southward IMF,
* `phase` — `atan2(Y, X)/2π` of the real state vector, included as the **control**: a true
  fraction in the middle of the range, where BZT-R32 must gain nothing.

## 2. Method

For every channel and every format:

1. encode `f` with the format (`bztqdi/formats.py`, unchanged), decode it back,
2. recompute `u = min(f, 1−f)` and `û = min(f̂, 1−f̂)`,
3. report `bits = log2(u / |û − u|)`, capped at `0` (a miss larger than `u` kept nothing) and
   at the format's significand width, so an exact round-trip cannot claim more than the code
   can hold.

Every 4th sample is used (`stride = 4`) because the posit32 reference is scalar Python; all
formats are measured on that same subset, so the comparison is exact. `2,161` samples for
ISS, `21,912` for OMNI2 per channel.

The theory line in figure 2 is a **one-ulp bound**: a format with `p` precision bits cannot
keep fewer than `log2(u) + p` bits of `u` (binary32 `p = 24`, posit32 `30`, bfloat16 `8`),
because its error is one unit in the last place at magnitude 1. BZT-R32's error is one ulp of
`d` itself, so its bound is flat at 24 bits for every `u`.

![BZT-R32 bit layout](figures/bztr32_layout.png)

*Figure 1 — the same 32 bits, aimed at different quantities.*

## 3. Results

| object | channel | u (median) | bf16 | binary32 | posit32 | **BZT-R32** |
|---|---|---|---|---|---|---|
| GOES16 | radius | 3.0e-4 | 0.0 | 14.3 | 18.4 | **25.6** |
| GOES16 | speed | 3.0e-4 | 0.0 | 14.2 | 18.3 | **25.4** |
| ISS | radius | 1.2e-3 | 0.0 | 16.4 | 20.3 | **25.5** |
| ISS | speed | 1.1e-3 | 0.0 | 16.3 | 20.3 | **25.5** |
| Voyager1 | speed | 1.3e-4 | 0.0 | 13.0 | 17.1 | **25.6** |
| Voyager1 | radius | 1.1e-2 | 3.5 | 19.4 | 23.5 | **25.6** |
| Moon | radius | 3.8e-2 | 5.4 | 21.4 | 25.4 | **25.5** |
| OMNI2 | coverage | 0.0 | 6.0 | 22.0 | 26.0 | **25.0** |
| ISS | phase | 2.5e-1 | 9.0 | 25.0 | **29.0** | 25.6 |
| OMNI2 | duty | 3.3e-1 | 8.0 | 24.0 | **28.0** | 25.0 |
| Voyager1 | phase | 2.8e-1 | 10.7 | 24.2 | **28.2** | 25.0 |

Group medians: near the boundary (`u < 0.05`, 8 channels) BZT-R32 **24.0** bits against
`16.3` for binary32, `20.3` for posit32, `0.0` for bfloat16. In the middle (`u ≥ 0.05`,
9 channels) BZT-R32 is at `24.0`, binary32 at `24.0` (**parity, as designed**) and posit32 at
`28.9` (**posit32 wins**).

Figure 2 plots all 61 sweep points and the 8 real near-boundary channels on the same axes:
the measured points lie above the bound by 1-2 bits because round-to-nearest usually lands
nearer than one ulp, and the slope of binary32 is exactly −1 bit per halving of `u`.

![rate-accuracy at the boundary](figures/bztr32_boundary.png)

*Figure 2 — bits of `u` kept: measured sweep, one-ulp bound, and the real channels.*

## 4. The decision map

Figure 3 turns the measurement into a rule: for a required `u`-fidelity and a known `u`, the
cheapest sufficient format is

* **bfloat16 (2 B)** where 8 bits of `u` are enough and `u` is not small,
* **BZT-R32 (4 B)** below the crossover `u ≈ 0.03`, at any fidelity up to 24 bits,
* **posit32 (4 B)** above that crossover, where its 30-bit significand is worth more,
* **binary64 (8 B)** above 24 bits of fidelity, where no 4-byte format is sufficient.

The crossover is a **measured** number, not an assumption: at `u = 0.011` BZT-R32 keeps 25.6
bits and posit32 23.5; at `u = 0.036` they are 25.5 and 25.4; at `u = 0.10` posit32 is ahead.

![decision map](figures/bztr32_decision_map.png)

*Figure 3 — the cheapest sufficient format for a required `u`-fidelity.*

## 5. Limits, stated plainly

1. **In the middle, BZT-R32 is only binary32 with extra steps.** Below 0.5 it is bit-identical
   to binary32, and above 0.5 it keeps exactly the same 24 significand bits, just aimed at
   the small quantity. If `u` is not small, use binary32 or posit32.
2. **It does not add precision, it relocates it.** 24 bits is still 24 bits. Anything that
   needs more than 24 bits of `u` must leave 4 bytes.
3. **posit32 beats it on ordinary fractions** (phase: 29.0 vs 25.6). This is the same limit
   the softmax report recorded for ordinary probabilities.
4. **The win is exactly the residual.** A 30 % error on `1−p` in binary32 becomes 6e-8 in
   BZT-R32; that is the whole effect, and it only matters when someone reads `1−p`.
5. **One object family, six objects.** Trajectories and solar wind, not every telemetry
   stream. The claim is about fractions near a boundary, not about all data.
6. **Coverage's median `u` is 0** (a day with no gaps), so its comparison is dominated by the
   hours that do have gaps; the channel is included because that is the honest distribution.

## 6. Reproduce

```bash
python3 -m experiments.bztr32_boundary.run       # ~1 s -> results/boundary.{csv,json}, sweep.csv
python3 -m experiments.bztr32_boundary.charts    # -> docs/figures/bztr32_*.png
python3 -m pytest experiments/bztr32_boundary -q # 17 tests: contract, bound, pinned claims
```

## 7. What this report does not claim

It does not claim BZT-R32 is a general replacement for binary32, and a test
(`test_headline_numbers_are_pinned`) would fail if the report's own conditional claim
("posit32 is better in the middle") stopped being true. It does not claim any speed advantage:
all three 4-byte formats are one load. It does not claim a hardware implementation exists.
