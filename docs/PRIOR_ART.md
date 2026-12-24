# WP-7 — Prior art: what is already known, and what (little) is ours

**Bekzodjon Teorijasi / BZT-X-QDI · 24 December 2026 · Xudoyberdiyev Bekzodjon Xamroqul o'g'li**

## 0. O'zbekcha xulosa

- **16 manba**, hammasi **tekshirilgan**: har bir URL `HTTP 200` (yoki DOI ochiladi),
  sana va usul `sources.json` da yozilgan. Tekshirish: `python3 -m experiments.prior_art.check_sources`.
- **Halol hisob:** 10 ta da'vo **allaqachon ma'lum** (KNOWN), 6 ta **qisman yangi**
  (PARTLY NEW), 0 ta **butunlay yangi** (NEW). Ya'ni ishning ko'p qismi — ma'lum usullarning
  **o'lchangan** qo'llanishi, yangi ixtiro emas.
- **To'xtatilishi kerak bo'lgan da'volar:** blokli suzuvchi nuqta (zfp), taperli eksponent (posit),
  xato-chegarali siqish (SZ3), 6-bitli KV (KIVI/KVQuant), Pinsker tengsizligi (darslik).
- **Bizniki bo'lib qoladigan narsa:** bit qonuni (WP-2), indekssiz random access (WP-1), metrika
  teskariligi (WP-3), ikki tomonlama narx o'lchovi (WP-4), masshtabsiz break-even soni (WP-5),
  Z3 bilan tekshirilgan chegara va float32 sarlavha topilmasi (WP-6).

## 1. Muammo va ko'lam

Yangi nazariya da'vo qilishdan oldin: **kim nimani allaqachon qilgan?** Ko'lam: ushbu repodagi
oltita ish paketining har bir texnik da'vosi.

## 2. Usul (manbalar qanday tekshirildi)

1. arXiv maqolalari **arXiv API** orqali sarlavha bo'yicha qidirildi va ID olindi
   (`export.arxiv.org/api/query?search_query=ti:"..."`).
2. Jurnal maqolalari **DOI** orqali (`doi.org`) tekshirildi; sahifa sarlavhasi mos kelishi shart.
3. Loyiha hujjatlari (`readthedocs`, llnl.gov, blosc.org) to'g'ridan-to'g'ri `HTTP 200` bilan.
4. **Hech bir URL taxmin qilinmagan**: `sources.json` dagi `verified` maydoni sana va usulni saqlaydi,
   `check_sources.py` ularni qayta tekshiradi.

## 3. Jadval

| # | Manba | URL | Nimani qamraydi | Bizda qoladigan farq | Holat |
|---|---|---|---|---|---|
| 1 | zfp: compressed floating-point arrays (project page) | <https://computing.llnl.gov/projects/zfp> | block-floating-point coding of float arrays with a fixed rate or a fixed absolute accuracy; per-block exponent plus bit planes | nothing on the mechanism; our flat code is a simpler cousin of zfp's fixed-accuracy mode | **KNOWN** |
| 2 | zfp FAQ: can I access compressed data randomly? | <https://zfp.readthedocs.io/en/release1.0.1/faq.html> | random access requires a block index or a fixed-rate layout; zfp documents the cost | a layout where the base layer needs no index at all (planes=True gives block i at [p*n + i*block, ...)) and only the residual layer pays ~2 B/block | **PARTLY NEW** |
| 3 | Lindstrom, Fixed-Rate Compressed Floating-Point Arrays, IEEE TVCG 20(8), 2014 | <https://doi.org/10.1109/TVCG.2014.2346458> | the fixed-rate transform that made zfp's rate controllable before the data is seen | a per-codec *law* that predicts the rate before encoding (WP-2), which the paper does not attempt | **PARTLY NEW** |
| 4 | SZ3: A Modular Framework for Composing Prediction-Based Error-Bounded Lossy Compressors (arXiv:2111.02925) | <https://arxiv.org/abs/2111.02925> | error-bounded lossy compression with a user-set absolute bound; the state of the art on scientific data | a 6-bit floor with a per-block bound and a measured bit law; SZ3 is better on smooth scientific fields and we do not claim otherwise | **KNOWN** |
| 5 | fpzip: lossless and lossy compression for floating-point arrays (project page) | <https://computing.llnl.gov/projects/fpzip> | predictive coding of float arrays, lossless by default | the lossless comparison in the ledger uses this family; no novelty claimed | **KNOWN** |
| 6 | Gustafson & Yonemoto, Beating Floating Point at its Own Game: Posit Arithmetic, Supercomputing Frontiers and Innovations 4(2), 2017 | <https://doi.org/10.14529/jsfi170206> | tapered precision: a regime field plus variable exponent, which is the closest prior art to the hull code's 5-bit exponent taper | the taper here is applied to the *distance to the block edge*, not to the value, and the error bound is proved (Lemma 1, Z3) | **PARTLY NEW** |
| 7 | KIVI: A Tuning-Free Asymmetric 2bit Quantization for KV Cache (arXiv:2402.02750) | <https://arxiv.org/abs/2402.02750> | per-channel key quantisation, per-token value quantisation, 2-bit KV with a residual window | a per-block *bound* (what the cache may lose) and the measured failure of a local allocator; KIVI is a better 2-bit codec | **KNOWN** |
| 8 | KVQuant: Towards 10 Million Context Length LLM Inference with KV Cache Quantization (arXiv:2401.18079) | <https://arxiv.org/abs/2401.18079> | outlier isolation, per-channel/per-token treatment, 3-4 bit KV | the same outliers are what our hull floor pays for; we quantify it rather than remove it | **KNOWN** |
| 9 | Dettmers et al., LLM.int8(): 8-bit Matrix Multiplication for Transformers at Scale (arXiv:2208.07339) | <https://arxiv.org/abs/2208.07339> | emergent outlier channels make per-tensor int8 lossy; the fix is to keep outliers in higher precision | the *metric*: we show the row damage is set by the coherent score error E, and that a stated per-value bound orders stores backwards (WP-3) | **PARTLY NEW** |
| 10 | Vaswani et al., Attention Is All You Need (arXiv:1706.03762) | <https://arxiv.org/abs/1706.03762> | the softmax attention row our metrics are computed on | nothing; this is the object, not a claim | **KNOWN** |
| 11 | OpenAI, Better language models and their implications (GPT-2) | <https://openai.com/research/better-language-models> | the model whose KV cache every AI measurement in this repo uses | nothing | **KNOWN** |
| 12 | Zarr core specification v3 | <https://zarr-specs.readthedocs.io/en/latest/v3/core/index.html> | chunked array storage: the industry answer to random access is a chunk grid, i.e. an index by another name | a block layout that needs no index in the base layer; the trade-off is measured in WP-1 | **PARTLY NEW** |
| 13 | Blosc: a blocking, shuffling and lossless compression library | <https://www.blosc.org/> | byte/bit shuffling before a general-purpose codec, block-wise | the shuffle idea is theirs; our planes=True is a shuffle whose bit layout makes block addressing arithmetic | **KNOWN** |
| 14 | Polyanskiy & Wu, Information Theory: From Coding to Learning (book draft) | <https://people.lids.mit.edu/yp/homepage/data/itbook-export.pdf> | Pinsker's inequality KL >= ||p-q||_1^2 / 2 and the rate-distortion framing used in WP-3 | the application to attention rows and the measured tightness (median slack 1.65x) | **KNOWN** |
| 15 | Tishby, Pereira & Bialek, The Information Bottleneck Method (arXiv:physics/0004057) | <https://arxiv.org/abs/physics/0004057> | trading relevance against rate: the same trade our allocator attempts, with a principled objective | a measured statement that a local one-sided derivative is the wrong instrument for it | **PARTLY NEW** |
| 16 | Gappa: a tool for verified floating-point and fixed-point computations | <https://gappa.gitlabpages.inria.fr/> | machine-checked error bounds for floating-point programs (with Flocq underneath) | the same technique applied to the two codecs here; the float32 header gap in WP-6 is exactly the kind of thing Gappa would close | **KNOWN** |

## 4. To'xtatilishi kerak bo'lgan da'volar

| da'vo | kim allaqachon qilgan |
|---|---|
| "blokli suzuvchi nuqta bilan xato-chegarali siqish" | zfp (Lindstrom 2014), SZ3 |
| "taperli / o'zgaruvchan eksponent bilan aniqlik" | posit (Gustafson 2017) |
| "xato chegarasini oldindan aytish" | zfp ning fixed-accuracy rejimi, SZ3 |
| "KV keshni 6 bitga tushirish" | KIVI (2 bit), KVQuant (3–4 bit), LLM.int8() |
| "`KL ≥ ‖p−q‖₁²/2`" | Pinsker; darslik (Polyanskiy–Wu) |
| "siqish — rate–distortion masalasi" | Shannon; Tishby (information bottleneck) |
| "blokli indeks bilan random access" | zfp FAQ, Zarr chunking, Blosc |
| "float dasturlar uchun mashinada tekshirilgan chegara" | Gappa / Flocq |

## 5. Bizda qoladigan narsa (o'lchov bilan)

| da'vo | qayerda | nima uchun yangi |
|---|---|---|
| **bit qonuni**: `bits = 6 + ⌈log₂(M(B)/(τ·S))⌉ − 2 + 128/B` | WP-2 | zfp *rejimni* beradi, *qonunni* emas; 261 qatorda median xato 0.0007 bit |
| **indekssiz baza qatlami** | WP-1 | `planes=True` da blok manzili arifmetik; qo'shimcha xarajat faqat rezidualda (~2 B/blok) |
| **metrika teskariligi** | WP-3 | e'lon qilingan chegara tartibi KL tartibiga **teskari** (int8 22× xavfsizroq ko'rinadi, 3.03× yomonroq) |
| **ikki tomonlama narx** | WP-4 | bir tomonlama hosila bilan allokatsiya yutqazishi **oldindan** bashorat qilindi (1.48e-3 vs 1.19e-3) |
| **masshtabsiz break-even** | WP-5 | 0.256651 MB/s, uch mijoz uchun bir xil; elastikliklar aniq |
| **float32 sarlavha chegarasi** | WP-6 | Z3 + haqiqiy ma'lumotda buzilgan va'da (Voyager-1, 5000×) |

## 6. Cheklovlar

1. **Adabiyot to'liq ko'rilmagan**: 16 manba — asosiy oqim; ixtisoslashgan ishlar (masalan,
   telemetriya uchun maxsus kodeklar) qamralmagan.
2. **"PARTLY NEW" — sub'ektiv baho**, o'lchov emas. Har bir satrda *nima* farq qilishi yozilgan,
   shuning uchun o'quvchi o'zi baholay oladi.
3. **URL tekshiruvi — mavjudlik**, mazmun emas: sahifa ochilishi uning da'voni qamrashini
   isbotlamaydi. Iqtiboslar sarlavha bo'yicha moslashtirilgan.
4. **Sanalar 2026-12-24**; saytlar o'zgaradi, `check_sources.py` qayta tekshiradi.

## 7. Qayta chiqarish

```bash
python3 -m experiments.prior_art.check_sources && python3 -m experiments.prior_art.run
```

## 8. Qabul qarori

**ACCEPT.** 16 manba tekshirildi, har bir da'vo uchun "kim allaqachon qilgan" yozildi,
va sakkizta da'vo **to'xtatildi**. Qolgan olti da'vo o'lchov bilan asoslangan. Bu — nazariyani
himoya qilishning eng qisqa yo'li: **da'vo qilmaslik kerak bo'lgan narsani da'vo qilmaslik**.
