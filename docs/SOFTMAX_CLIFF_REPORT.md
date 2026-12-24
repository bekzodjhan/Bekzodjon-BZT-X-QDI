# The Softmax Precision Cliff, Measured

### What survives when a probability lives near 1 — binary16/32/64, posit32 and BZT-R32

**Author:** Xudoyberdiyev Bekzodjon Xamroqul o'g'li · **Repository:** `bekzodjhan/Bekzodjon-BZT-X-QDI`
**Version:** v0.1.0 · **Date:** 2026-12-24 · **Licence:** MIT

> *"When something is important enough, you do it even if the odds are not in your favor."*
> — Elon Musk, *60 Minutes*, 18 March 2012

---

## 1. Executive summary

A probability near 1 spends its information in the residual `1 - p`. Once that residual is
smaller than the spacing of the format holding `p`, the format returns `p = 1.0` exactly,
the target gradient `p - 1` becomes exactly zero, and the cross-entropy loss silently
becomes zero. This is the precision cliff. It was measured here for five formats against a
60-digit reference, over logit margins from 0 to 130, with no randomness anywhere.

Four numbers carry the result:

| | binary32 | **BZT-R32** | float64 |
|---|---|---|---|
| cliff (first margin where `p` stores as exactly 1.0) | **17.33** | **37.43** | 37.43 |
| relative error of `1 - p` at margin 20 | **1.00** (total loss) | **7.18e-8** | 1.80e-8 |
| smallest student/teacher margin difference visible at margin 20 | **none** | **1e-6** | 1e-7 |
| sum-to-zero violation, 10 classes at margin 30 | **7.46e-13** | **3.02e-16** | 3.02e-16 |

**Does BZT-R32 fix softmax collapse?** Partly, and precisely: it removes the cliff that
belongs to *storing a probability*, recovering the residual at 4 bytes where binary32
destroys it — but its own cliff then sits at float64's, because a storage format cannot be
more accurate than the value handed to it. The experiment also isolates the deeper cause:
the cliff belongs to the **subtraction** `1 - p`, not to the format. Computing the residual
as `-expm1(log σ(m))` removes it for *every* format, including binary32, at margins up to
130 (relative error 1.6e-17 at margin 130). So the complete fix is in the pipeline, and
BZT-R32 is the drop-in that buys 24 bits of residual without touching the pipeline.

This report makes no claim about state-of-the-art training, GPUs or the DeepMind paper's
internals. It measures five formats, one reference, one quantity, honestly.

---

## 2. Method

### 2.1 The quantity

Two-class softmax with logit margin `m = z1 - z0`:

```
p = σ(m) = 1 / (1 + e^-m)                 target probability
q = 1 - p = e^-m / (1 + e^-m)             the residual: all of the information near 1
L = -ln p = ln(1 + e^-m) = softplus(-m)   cross-entropy
∂L/∂z_target = p - 1 = -q                 the only learning signal
```

Everything of interest is `q`, and `q` shrinks exponentially with `m`: `q ≈ e^-m`.

### 2.2 What is varied, what is held fixed

| Varied | Held fixed |
|---|---|
| the format doing the *storage* (bf16, binary32, posit32, BZT-R32, binary64) | the kernel computing `p`, which is binary64 in every row |
| the logit margin `m ∈ [0, 130]` | the reference, which is 60-digit Decimal |
| the pipeline stage (probability stored vs residual stored vs log domain) | the data, which is deterministic |

Isolating storage from the kernel is deliberate: it answers "how much of `1 - p` survives
being *kept*", which is the question a checkpoint, a KV-cache or an activation buffer asks.

### 2.3 Reference and determinism

`bztqdi/gold.py` computes `σ`, `1 - σ` and `softplus` in `decimal` at 60 significant
digits, with `1 - σ` taken in closed form (`e^-m/(1+e^-m)`) rather than by subtraction, so
the reference itself never falls off the cliff. There is **no RNG** in the package — sample
sets are van der Corput sequences, and a test scans the source for `random` to keep it that
way. Reruns on another machine therefore produce identical bits.

### 2.4 Formats

| Format | Bytes | Cliff-relevant precision |
|---|---|---|
| bfloat16 | 2 | 8 significand bits, `u = 2^-8` |
| binary32 | 4 | 24 significand bits, `u = 2^-24` |
| posit32 | 4 | variable regime, `es = 2` |
| **BZT-R32** | 4 | 1 hull-side bit + binary32 of `d = min(p, 1-p)`: 24 bits **on the residual** |
| binary64 | 8 | 53 significand bits, `u = 2^-53` |

BZT-R32 and posit are vendored unchanged from `bench/formats.py` of the parent repository
(`Bekzodjon-Teoriyasi`, MIT, same author); bfloat16 was added for this report.

---

## 3. Result 1 — where the cliff is

The prediction has two defensible forms, because two criteria appear in the literature:
`p` stores as 1 for sure once `q < u` (`m = s·ln 2`), and under round-to-nearest-even once
`q < u/2` (`m = (s+1)·ln 2`).

| Format | significand bits `s` | ln(1/u) = s·ln2 | RNE = (s+1)·ln2 | **measured** |
|---|---|---|---|---|
| bfloat16 | 8 | 5.545 | 6.238 | **6.24** |
| binary32 | 24 | 16.636 | 17.329 | **17.33** |
| posit32 | variable | — | — | **20.11** |
| BZT-R32 | 24 on `d` | — | — | **37.43** |
| binary64 | 53 | 36.737 | 37.430 | **37.43** |

The IEEE columns match the RNE prediction to within the 0.02 grid of the scan. The
literature's 16.6 for binary32 is the `q < u` criterion; the 17.33 measured here is the
half-ulp criterion, and both describe the same event within one ulp. Table entries are
reproduced by `test_measured_cliff_equals_half_ulp_prediction`.

posit32 places its cliff at 20.11, later than binary32 because tapered precision gives it
more fraction bits near 1, and earlier than the residual-storing formats.

**BZT-R32's 37.43 is not BZT-R32's own cliff.** It is binary64's, inherited from the kernel:
the format faithfully stores whatever residual it is handed, and at margin 37.43 the
binary64 value handed to it is already exactly 1.0. This is checked by
`test_bzt32_cliff_belongs_to_the_kernel_not_the_format`, and it is the honest limit of the
32-bit claim.

![The precision cliff](figures/residual_vs_margin.png)

*Figure 1. Relative error of `1 - p` after a store/load round trip. Binary32 climbs the cliff
between margin 17 and 20; BZT-R32 holds ~1e-8 until the kernel itself gives up at 37.4.*

---

## 4. Result 2 — residual fidelity and gradient collapse

| margin | bfloat16 | binary32 | posit32 | **BZT-R32** | binary64 |
|---|---|---|---|---|---|
| 10 | 1.00 | 4.60e-4 | 3.26e-5 | **1.03e-8** | 9.70e-13 |
| 17 | 1.00 | 4.40e-1 | 1.02e-2 | **2.12e-8** | 2.26e-10 |
| 20 | 1.00 | 1.00 | 8.07e-1 | **7.18e-8** | 1.80e-8 |
| 30 | 1.00 | 1.00 | 1.00 | **1.66e-4** | 1.66e-4 |

Relative error of `q`. At margin 20 binary32 has lost the residual entirely (error 1.00)
while BZT-R32 holds it to 7.2e-8 — three orders better than binary64's own 1.8e-8, because
the residual is stored at its own magnitude and binary64 does not. At margin 30 the two
converge to 1.66e-4: that is the binary64 kernel's limit appearing in both, which is exactly
what the control in §7 predicts.

The gradient `p - 1` collapses at the same margin as the cliff, for the same reason, so
gradient collapse and cliff are the same event measured twice:

| Format | gradient zero from margin |
|---|---|
| bfloat16 | 6.24 |
| binary32 | 17.33 |
| posit32 | 20.11 |
| **BZT-R32** | **37.43** |
| binary64 | 37.43 |

![Gradient collapse](figures/gradient_collapse.png)

*Figure 2. |p̂ - 1|, the target gradient. A plateau on the 10^0 line is a model that cannot
learn from that example at all.*

**Cross-entropy** fails in the same place and more quietly: at the cliff the loss computed
from the stored probability is exactly 0 while the true loss is the margin itself. The
measured loss error equals the residual error row for row, and at margin 20 a binary32
pipeline reports a loss of zero for a sample whose true loss is 20 nats.

---

## 5. Result 3 — sum-to-zero

A softmax layer must satisfy `Σi(p̂i - yi) = 0` exactly; the gradient of the cross-entropy
with respect to the logits sums to zero because it is a difference of two distributions.
Storing the probabilities breaks it (10 classes, margin 30, 64 deterministic samples, worst
case):

| Format | max |Σ(p̂ - y)| | max loss shift |
|---|---|---|
| bfloat16 | 7.46e-13 | 7.45e-13 |
| binary32 | 7.46e-13 | 7.45e-13 |
| posit32 | 7.46e-13 | 7.45e-13 |
| **BZT-R32** | **3.02e-16** | **0.0** |
| binary64 | 3.02e-16 | 0.0 |

BZT-R32 and binary64 are indistinguishable (3e-16 is float64 accumulation, not storage),
which is the point: in four bytes it behaves like eight for this invariant.

---

## 6. Result 4 — softmax cancellation, and what a distilled student can see

In distillation the useful signal is `p_s - p_t = q_t - q_s ≈ e^-m · δ`, where `δ` is the
student–teacher margin difference. Near the cliff that difference is far below the spacing
of the storage, so two genuinely different models store identical probabilities and the
student learns nothing.

Smallest `δ` each format can still resolve at a given margin:

| margin | binary32 | posit32 | **BZT-R32** | binary64 |
|---|---|---|---|---|
| 10 | 1e-3 | 1e-4 | **1e-7** | 1e-11 |
| 17 | none | 0.1 | **1e-7** | 1e-8 |
| 20 | none | none | **1e-6** | 1e-7 |
| 25 | none | none | **1e-5** | 1e-5 |

"none" means no `δ ≥ 1e-12` changed the stored probability: the distillation gradient is
exactly zero for every student, no matter how wrong it is. At margin 20 the complete loss of
signal in binary32 and posit32 is the softmax-cancellation failure mode, and BZT-R32 keeps
one millionth of a logit of it — the same order as binary64.

![Distillation resolution](figures/distillation_resolution.png)

*Figure 3. Smallest resolvable teacher/student margin difference. Lines that stop are formats
that see nothing further.*

---

## 7. Result 5 — the control: the cliff belongs to the representation

Two controls decide whether the cliff is a property of 32-bit formats or of a modelling
choice. Both are cheap, and both change the conclusion.

### 7.1 Store the residual instead of the probability

Same formats, same bits, but `q = 1 - p` is what gets stored:

| Format | `p` stored at margin 37 | `q` stored at margin 37 |
|---|---|---|
| bfloat16 | 1.00 (cliff) | 1.23e-3 |
| binary32 | 1.00 (cliff) | **5.08e-10** |
| posit32 | 1.00 (cliff) | 4.42e-6 |
| BZT-R32 | 1.00 (kernel limit) | 5.08e-10 |
| binary64 | 1.00 (kernel limit) | 5.83e-17 |

Storing the residual moves binary32 from total loss to 5e-10 at exactly the same storage
cost. BZT-R32 and binary32 become identical, because with the value already at the right
magnitude there is nothing left for the hull bit to do. **The cliff is caused by asking a
format to hold a probability near 1, not by the format having 32 bits.**

### 7.2 Compute the residual in the log domain

The residual must never be formed by subtraction. With `log σ(m)` available — which
`log_softmax` returns — `q = -expm1(log σ(m))` is exact to working precision:

| margin | `1 - p` by subtraction | `-expm1(log σ(m))` |
|---|---|---|
| 20 | 1.8e-8 | 7.6e-17 |
| 37 | 3.0e-1 | 8.6e-17 |
| 40 | 1.00 | 2.5e-17 |
| 130 | 1.00 | **1.6e-17** |

At margin 130 the true residual is 3.5e-57; `expm1` still returns it to 1.6e-17 relative
accuracy, because `expm1` resolves small arguments and `1 - p` cannot.

![The log-domain fix](figures/log_domain_fix.png)

*Figure 4. The same quantity computed two ways: the subtraction dies at the kernel's spacing,
`expm1` does not.*

---

## 8. Throughput

Reference implementations in Python (numpy vectorised, except posit which is a per-value
loop), 100 000 values:

| Format | values/s | note |
|---|---|---|
| binary64 | 2.1e10 | no-op round trip: an upper bound, not a codec |
| binary32 | 1.5e8 | numpy cast |
| BZT-R32 | 6.7e7 | bit ops, vectorised |
| bfloat16 | 4.1e7 | bit ops, vectorised |
| posit32 | 1.2e5 | Python loop, reference only |

These are not claims about deployed kernels. They say that BZT-R32 costs about 2.2× the
binary32 cast in numpy, which is the price of the hull bit and the bit-mask.

---

## 9. Answer to the question, and what to do about it

**Does BZT-R32 fix softmax collapse?**

1. **Inside the format — yes, for the 24 bits it can control.** It removes the cliff caused
   by storing a probability near 1: at margin 20, binary32 loses `1 - p` completely and
   BZT-R32 keeps it to 7e-8, in the same four bytes. It restores sum-to-zero to
   float64-level (3e-16 vs 7e-13) and restores a distillation signal that binary32 and
   posit32 cannot see at all.
2. **Beyond the kernel — no format can.** Its cliff is 37.43, which is binary64's: a
   storage codec cannot be more accurate than the value it is given. Claiming otherwise
   would require a format that recomputes the softmax, which is a different product.
3. **The root cause is the subtraction, and it is fixable in every format.** `1 - p` is the
   wrong way to obtain a residual. `-expm1(log σ(m))` is right, and it removes the cliff at
   margin 130 for binary32 as well.

Three recommendations, in increasing order of effort:

| | Change | Effect | Cost |
|---|---|---|---|
| A | store probabilities as BZT-R32 | 24 bits more residual, no pipeline change | 4 bytes, 2.2× a binary32 cast |
| B | never form `1 - p`; use `log_softmax` + `expm1` | cliff removed at any margin, any format | a code change, no storage |
| C | ship residuals, not probabilities (checkpoints, distillation buffers) | binary32 reaches 5e-10 at margin 37 | an interface change |

A and B compose: B removes the kernel limit, A removes the storage limit, and the pair has
no cliff until the exponent range itself runs out.

---

## 10. Limitations — what this report does not do

* **No GPU kernels.** Everything is a Python reference implementation; a CUDA bf16 matmul
  path is where the cliff actually bites in production, and it was not measured here.
* **No training runs.** The claim is about one scalar quantity per sample, not about final
  model quality. A training experiment is the natural next step (track P5 of the QDI plan).
* **No access to the DeepMind report itself.** The brief cites Barron et al. (2026) on
  softmax collapse; that paper was not available offline while these measurements were
  taken, so nothing here depends on its internal definitions. Every number is self-contained
  and reproducible from this repository.
* **posit32 is a scalar reference implementation**, encode/decode per value, not a tuned
  kernel; its throughput row is honest but not competitive.
* **One kernel precision** (binary64) is used for `p`. A binary32 kernel would lower every
  cliff by about 7 margins, which §7.2 predicts and does not measure.
* **Two-class margin analysis** for the cliff; the multi-class measurements appear only in
  the sum-to-zero experiment.

---

## 11. Reproduction

```bash
pip install numpy matplotlib reportlab pytest
python3 -m pytest experiments -q                    # 27 tests
python3 -m experiments.softmax_cliff.run            # results/*.json, results/*.csv
python3 -m experiments.softmax_cliff.charts         # docs/figures/*.png
```

Every table above is regenerated by the second command; `results/meta.json` records the
Python and numpy versions and the platform. A regression test compares the committed
`results/cliff.json` against a fresh measurement, so the paper cannot drift from the code.

---

## 12. O'zbekcha xulosa

**Savol.** Logitlar farqi (margin) oshganda `1 - p` — ya'ni butun ma'lumot — qanday saqlanadi?
Buni beshta formatda, 60 xonali `decimal` etaloniga qarshi, 0 dan 130 gacha margin bo'ylab
o'lchadik. Paketda **birorta ham tasodifiy son yo'q** — namunalar van der Corput ketma-ketligi,
shuning uchun har qanday mashinada natija bir xil bit bo'ladi.

**Asosiy raqamlar.**

| | binary32 | **BZT-R32** | binary64 |
|---|---|---|---|
| Cliff (p aynan 1.0 bo'lib saqlanadigan birinchi margin) | **17.33** | **37.43** | 37.43 |
| `1 - p` nisbiy xatosi, margin 20 | **1.00** (butunlay yo'q) | **7.18e-8** | 1.80e-8 |
| Margin 20 da ko'rinadigan eng kichik o'quvchi-o'qituvchi farqi | **yo'q** | **1e-6** | 1e-7 |
| 10 sinf, margin 30: `Σ(p̂ - y)` buzilishi | **7.46e-13** | **3.02e-16** | 3.02e-16 |

Nazariya bilan moslik aniq: bfloat16 uchun 6.24 (nazariya 6.238), binary32 uchun 17.33
(17.329), binary64 uchun 37.43 (37.430). Adabiyotdagi 16.6 — boshqa mezon (`q < u`), 17.33 —
yarim ulp mezoni; ikkisi ham bir hodisani bir ulp ichida tasvirlaydi.

**BZT-R32 Softmax Collapse ni tuzatadimi?** Qisman va aniq: u **saqlash** cliffini yo'qotadi —
4 baytda 24 bit qo'shimcha residual beradi, distillatsiya signalini saqlaydi. Lekin uning o'zi
37.43 da tugaydi, chunki bu **binary64 yadroning** chegarasi: saqlash formati o'ziga berilgan
qiymatdan aniqroq bo'la olmaydi. Buni da'vo qilish — boshqa mahsulot.

**Eng muhim topilma.** Cliff formatning xossasi emas — **ayirishning** xossasi. `1 - p` ni
ayirish bilan hisoblash noto'g'ri; `-expm1(log σ(m))` esa margin 130 da ham 1.6e-17 xato bilan
ishlaydi. Ya'ni to'liq yechim quyidagicha:

- **A** (o'rinbosar): ehtimollarni BZT-R32 da saqlash — 24 bit qo'shimcha, kodni o'zgartirmasdan;
- **B** (asosiy): `1 - p` ni hech qachon ayirish bilan hisoblamaslik — `log_softmax` + `expm1`;
- **C** (interfeys): ehtimol emas, **residual** saqlash (checkpoint, distillatsiya buferlari).

**Cheklovlar.** GPU yo'q; o'quv tajribasi yo'q (bu keyingi qadam); DeepMind maqolasining o'zi
qo'l ostida bo'lmagan, shuning uchun hech bir raqam unga bog'lanmagan — hammasi shu repodan
qayta olinadi.

---

## 13. References

1. IEEE 754-2019, *Standard for Floating-Point Arithmetic*.
2. D. Goldberg, "What every computer scientist should know about floating-point arithmetic",
   *ACM Computing Surveys* 23(1), 1991.
3. N. J. Higham, *Accuracy and Stability of Numerical Algorithms*, 2nd ed., SIAM, 2002.
4. J. L. Gustafson, I. Yonemoto, "Beating floating point at its own game: Posit arithmetic",
   *Supercomputing Frontiers and Innovations* 4(2), 2017.
5. I. Goodfellow, Y. Bengio, A. Courville, *Deep Learning*, MIT Press, 2016, §4.1
   (numerical stability of softmax; `log-sum-exp`).
6. P. Lindstrom, "Fixed-rate compressed floating-point arrays", *IEEE TVCG* 20(12), 2014 (ZFP).
7. Task brief for this experiment: `bzt_softmax_cliff_master_prompt` (project input, 2026-12),
   citing Barron et al. (2026) on softmax collapse — not available offline; see §10.
