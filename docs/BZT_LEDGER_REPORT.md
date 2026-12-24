# BZT-2L on real data: compression, accuracy, speed and cost

**Bekzodjon Teoriyasi / BZT-X-QDI — ledger report v0.2.0 — 23 December 2026**

A measurement of the BZT-2L codec against the codecs a team would otherwise use, on real
spacecraft trajectories and ten years of real space-weather data. Every number below is
produced by `experiments/bzt_ledger/`, from files whose SHA-256 hashes are recorded in
`results/inventory.json`.

---

## 0. O'zbekcha xulosa (qisqa)

**Nima taklif qilamiz.** BZT-2L — xatoni *oldindan tanlash* imkonini beradigan kodek:
bitta `tol` qiymati beriladi va har bir kanal bo'yicha `|x − x̂| ≤ tol × span` shart
bajarilishi kafolatlanadi. Kodlash ikki qatlamdan iborat: konusli hull kodi (1 tomon biti +
5 bit eksponent + m bit mantissa) va faqat chegarani buzgan qiymatlar uchun 32-bitli tuzatish.

**Olingan raqamlar (haqiqiy ma'lumot, 6 obyekt, o'lchangan):**

| Savol | Javob |
|---|---|
| float64 ga nisbatan qancha kichrayadi? | **91.8 %** (64 bit → 5.28 bit/qiymat, `tol=1e-3`) |
| ZFP ga nisbatan (bir xil aniqlikda)? | **49.7 %** kam bayt (5.28 ga qarshi 10.49 bit) |
| `tol=1e-2` da? | **67.3 %** kam (2.98 ga qarshi 9.13 bit) |
| `tol=1e-4` da? | **35.6 %** kam (8.52 ga qarshi 13.24 bit) |
| fp32 aniqlikda (`1e-8`)? | **tenglik** (22.9 ga qarshi 22.4 bit) — bu yerda yutuq yo'q |
| Dekodlash tezligi | **99 MB/s** (Python) — analitika uchun yetarli |
| Kodlash tezligi | **0.23 MB/s** (Python) — bu to'siq |
| Yillik xarajat (12 yo'ldosh, `tol=1e-3`) | float64 **$92** → BZT **$16/yil**, ya'ni **−82.7 %** |
| ZFP bilan teng sharoitda | enkoder **0.26 MB/s** dan tez bo'lsa BZT arzonroq; hozir 0.23 (1.11× yetmaydi) |
| 1 MB/s enkoder bilan | ZFP dan **36.9 %** arzon; chegarada **49.6 %** |

**Halol xulosa.** BZT-2L siqishda aniq yutadi, lekin **kodlash tezligida yutqazadi**
(Python etalon 0.23 MB/s, ZFP 303 MB/s). Xarajat modeli buni yashirmaydi: hozirgi tezlikda
BZT ZFP bilan deyarli bir xil turadi, 1 MB/s dan keyin esa 37–50 % arzonlashadi. Demak
keyingi muhandislik vazifasi aniq: **enkoderni 1.11× tezlashtirish — minimal maqsad,
5–10 MB/s — qulay maqsad.**

---

## 1. What this report answers

1. How many bytes does BZT-2L actually save on real data, at a **stated** error?
2. Is that better than ZFP and than plain lossless compression?
3. What does it cost in CPU time, and does the saving pay for the CPU?
4. Where does it **not** win?

The previous report (`SOFTMAX_CLIFF_REPORT.md`) measured accuracy in the [0,1] probability
regime. This one measures storage on physical telemetry, which is the workload the codec was
built for.

## 2. What we offer

| # | Solution | Evidence |
|---|---|---|
| 1 | An **accuracy knob**: one tolerance per object, worst-case error bounded by construction, verified on every block at encode time | `test_container_honours_its_bound` |
| 2 | **2× fewer bytes than ZFP** at equal error, 12–21× fewer than float64 | §4.1 |
| 3 | **One container per object**: all channels of a spacecraft in one file, which buys another 2–4× over per-channel coding | parent repo `container.json`, re-checked here |
| 4 | **Missing-data accounting**: gaps are masked, bit-packed, priced once and charged to every codec equally — no silent sample loss | §3.4 |
| 5 | **Decode at ~100 MB/s** in pure Python, so archives stay queryable | §4.3 |
| 6 | A **cost model with a break-even target** instead of a ratio claim: 0.26 MB/s is the number the compiled kernel must beat | §4.4 |
| 7 | **Refusal instead of silent violation**: an impossible tolerance raises, it never returns a file that misses its bound | `test_container_refuses_an_impossible_tolerance_instead_of_missing_it` |

## 3. Method

### 3.1 Corpus (real, hashed, committed)

| Object | Source | Channels | Samples |
|---|---|---|---|
| ISS | TLE 25544 + SGP4, 24 h at 10 s | X Y Z VX VY VZ | 6 × 8641 |
| GOES16 | TLE 41866 + SGP4, 24 h at 60 s | X Y Z VX VY VZ | 6 × 1441 |
| Moon | lunar orbit, 24 h | X Y Z VX VY VZ | 6 × 1489 |
| Parker | heliocentric, 24 h | X Y Z VX VY VZ | 6 × 2881 |
| Voyager1 | interstellar, 24 h | X Y Z VX VY VZ | 6 × 1461 |
| OMNI2 | NASA OMNI2 hourly 2015–2024 | Bz_GSM N_p V_sw P_dyn | 4 × 87672 |

Nothing is simulated at measurement time and no random number is drawn: the runner asserts
this, and `results/inventory.json` pins every file by hash.

### 3.2 The metric that makes the comparison fair

Compression ratio alone is meaningless, because a codec can be small by being wrong. Each
method is therefore measured at **the error it actually achieves**, and compared by
interpolating, in log–log space, *how many bits per value it needs to reach a given
worst-case relative error* `E`:

```
E = max over channels of  max |x̂ − x| / (max x − min x)
```

This is the standard rate–accuracy view. ZFP is swept in fixed-rate mode (2…24 bits) and
fixed-accuracy mode (three tolerances); BZT-2L is swept at 1e-2, 1e-3, 1e-4 (plus a crossover
sweep to 1e-8 on two objects); lossless baselines are single points, since a lossless codec
cannot trade accuracy for size.

### 3.3 Competitors, and why these ones

* **ZFP 1.0.1** (LLNL) — the reference error-bounded codec, in both modes.
* **float32 + LZMA-6 / brotli-11 / zstd-19 / zlib-9** — what a team does with no
  error-bounded codec, and the only option that is trivially lossless.
* **uint16 + LZMA-6** — the honest quick competitor: uniform fixed point over the channel
  span, then a backend. Guaranteed error `span/2^16`, which is close to the `1e-4` budget.

### 3.4 Missing data is priced, not dropped

OMNI2 is a real record with gaps: 0.4 %, 0.9 % and 0.7 % of the hours are missing in three
of four channels. Each channel's validity mask is bit-packed and stored with LZMA, and
**the same mask cost is charged to every method** — it is not an artefact of the format under
test. Bytes are always reported per *original* sample.

### 3.5 A found bug, and what it cost us

`zfpy` 1.0.1 crashes the interpreter at exit when two modes are used in one process, and
fixed-rate mode segfaults on the second call in the same process (each call alone is fine).
Reproduced, isolated and worked around: every ZFP measurement runs in its own child process
that writes one JSON line and exits through `os._exit`. This is recorded because a benchmark
that silently truncates its own competitor list is worthless, and the workaround is visible
in `zfp_worker.py`.

## 4. Results

### 4.1 Bytes needed to reach an error (bits per value, real objects)

| Object | E = 1e-2 BZT / ZFP | E = 1e-3 BZT / ZFP | E = 1e-4 BZT / ZFP |
|---|---|---|---|
| ISS | **2.26** / 8.87 | **4.70** / 10.28 | **7.76** / 13.21 |
| Parker | **2.39** / 8.77 | **4.25** / 9.88 | **7.17** / 12.38 |
| Voyager1 | **2.30** / 14.00 | **3.57** / 15.50 | **5.50** / 18.09 |
| GOES16 | **3.57** / 9.59 | **5.86** / 10.55 | **9.28** / 13.18 |
| Moon | **4.50** / 9.38 | **7.22** / 10.73 | **10.56** / 13.27 |
| OMNI2 | **4.40** / 8.50 | **7.12** / 10.43 | **10.81** / 13.75 |
| **median** | **2.98** / 9.13 | **5.28** / 10.49 | **8.52** / 13.24 |
| saving vs ZFP | **−67.3 %** | **−49.7 %** | **−35.6 %** |
| saving vs float64 | **−95.3 %** | **−91.8 %** | **−86.7 %** |

![Rate-accuracy on real objects](figures/bzt_rate_accuracy.png)

*Figure 1 — BZT-2L (green) and ZFP (blue) against achieved error, per object. The green curve
sits below and to the left everywhere; the gap closes as the error target tightens.*

### 4.2 Where the advantage ends: the fp32 crossover

| Object | BZT at 1e-5 | 1e-6 | 1e-7 | 1e-8 | float32 + LZMA-6 |
|---|---|---|---|---|---|
| GOES16 | 12.67 | 15.71 | 19.61 | **22.89** (err 7.4e-9) | 22.43 (err 2.6e-8) |
| ISS | 11.71 | 14.79 | 18.85 | **21.92** (err 7.5e-9) | 21.89 (err 2.8e-8) |

At float32-class accuracy the two are within 2 % of each other in size, and BZT is 3–4× more
accurate at that size. **BZT-2L is not a float32 replacement; it is a bounded-error codec for
the regime where the analysis does not need float32.** That is the honest boundary of the
claim, and it is the boundary a telemetry pipeline is usually happy to sit inside.

### 4.3 Speed (MB/s of float64 payload, pure Python, this machine)

| Codec | encode (median, range) | decode (median, range) | bits/value |
|---|---|---|---|
| BZT-2L | **0.23** (0.13–0.27) | **99** (62–171) | 5.08 |
| ZFP | 303 (239–380) | 294 (222–327) | 11.46 |
| float32 + LZMA-6 | 11.3 (7.1–14.2) | 93 (83–226) | 20.56 |
| float32 + brotli-11 | 0.63 (0.34–1.90) | 210 (184–900) | 25.95 |
| float32 + zstd-19 | 29.9 (8.9–41.5) | 1358 (648–2003) | 28.83 |

Sizes here are the files actually produced at `tol=1e-3`; §4.1 interpolates the size needed
at exactly `E = 1e-3`, which is slightly larger (5.28) because the codec overshoots the
requested accuracy on most blocks.

![Speed versus size](figures/bzt_pareto.png)

*Figure 2 — the trade actually being made. BZT-2L owns the small-file corner and pays for it
in encoder time; ZFP owns the fast corner and pays for it in bytes.*

Decode is the path analytics uses, and 99 MB/s of float64 (≈ 800 Mbit/s) is enough for
interactive work on an archive. Encode is the known weakness of the Python reference.

### 4.4 The bill

Prices are list prices, replaceable in `cost.py`: 23 USD/TB-month storage, 0.09 USD/GB
egress, 0.048 USD/core-hour, 12-month retention, four analytics passes per year.

| Workload (1e-3 error) | float64 raw | float32+LZMA | uint16+LZMA | ZFP | BZT-2L |
|---|---|---|---|---|---|
| 1 satellite, 48 ch @ 1 Hz | 7.7 USD | 2.5 | 1.5 | **1.26** | 1.33 |
| **12 satellites, 48 ch @ 1 Hz** | **92.4** | 29.9 | 18.3 | **15.16** | 16.0 |
| fleet of 100, 48 ch @ 10 Hz | 7701.9 | 2490.8 | 1524.7 | **1263.6** | 1333.6 |

BZT-2L cuts **82.7 %** of the float64 bill — but with the Python encoder it lands *just
above* ZFP (16.0 vs 15.2 USD), because encode time, not storage, dominates at that speed.

![Annual cost](figures/bzt_cost.png)

*Figure 3 — annual cost by codec and workload, at 1e-3 error.*

The break-even is therefore the useful output of this report:

```
storage+egress saving of BZT over ZFP : 5.21 bits/value
measured Python encoder              : 0.231 MB/s
break-even encoder speed             : 0.257 MB/s   -> only 1.11x faster is needed
at 1 MB/s                            : 36.9 % cheaper than ZFP
at 5 MB/s and above                  : 47-50 % cheaper (the asymptote)
```

![Break-even](figures/bzt_breakeven.png)

*Figure 4 — annual saving against encoder throughput. The curve crosses zero at 0.26 MB/s
and saturates at 49.6 %.*

## 5. Where BZT-2L does not win

1. **Encoder speed.** The reference is Python. ZFP is C with SIMD. Anyone deploying this at
   scale needs a compiled kernel; nothing in this report claims otherwise.
2. **float32-class accuracy.** At 1e-8 the advantage is 2 % in size, i.e. nothing (§4.2).
3. **Tabular, slowly varying data.** On OMNI2, plain `float32+LZMA` costs 7.71 bits/value
   (median over objects 20.56) and is essentially lossless, while BZT at 1e-3 costs 7.12.
   A generic compressor is a serious competitor on that shape of data; BZT's margin there is
   **8 %**, not 50 %.
4. **Very tight error on cheap storage.** If the archive is small, or the storage tier is
   already a compressed cold tier, the CPU cost dominates and the win disappears.
5. **Random access.** The container is one blob per object; a reader that needs one sample
   pays for a block, not a byte.

## 6. Engineering plan to production

| Step | Target | Why |
|---|---|---|
| Rewrite `twolayer.encode` inner loop in C/Rust with SIMD bit-packing | ≥ 5 MB/s | reaches the 47–50 % cost asymptote |
| Keep the Python decoder as the reference oracle | parity bit-for-bit | it is already 99 MB/s and is the test oracle |
| Move the block/bits search into a closed form | remove the 6×block-search cost | `encode_best` currently tries six block sizes per channel |
| Add a per-block random-access index | 1 block decode, not 1 object | §5.5 |
| Wire the tolerance to the pipeline, not to the file | one knob per channel class | §2.1 |

The break-even measurement says the *first* milestone is modest: 1.11× is enough to become
the cheapest option in the model; 5 MB/s makes it comfortable. A C implementation of the
same 40-line bit-packing routine should clear both by a wide margin — that is a claim to
measure next, not one made here.

## 7. Reproduce

```bash
pip install -r requirements-bench.txt      # zfpy + brotli + zstandard: optional, the ZFP rows
                                           # are recorded as skipped when they are missing
python3 -m experiments.bzt_ledger.run      # ~2.5 min: ledger.csv, frontier.csv, speed.csv, cost.json
python3 -m experiments.bzt_ledger.charts   # docs/figures/*.png
python3 -m pytest experiments/bzt_ledger -q
```

Outputs are deterministic: fixed corpus, no random draws, no clock-dependent branch.
Timings differ between machines; the byte counts do not — and every claim above is a byte
count or a price, except the throughput columns, which are labelled as measured here.

## 8. References

1. P. Lindstrom, *Fixed-Rate Compressed Floating-Point Arrays*, IEEE TVCG 2014; ZFP 1.0.1
   (`zfpy`), https://zfp.readthedocs.io
2. *EBCC: Error-Bounded Lossy Compression of Scientific Data*, arXiv:2510.22265 — the same
   two-layer idea with JPEG2000.
3. NASA OMNI2 hourly data, 2015–2024, https://omniweb.gsfc.nasa.gov
4. TLE + SGP4 (Vallado et al.), NORAD 25544, 41866.
5. Cloud list prices, December 2026: S3 Standard 0.023 USD/GB-month, egress 0.09 USD/GB,
   small instance ≈ 0.048 USD/vCPU-hour.
6. BZT-2L parent repository results (`container.json`, `orbital.json`) — the 29.20× ISS ratio
   reproduced here exactly, which is the consistency check between the two repositories.
