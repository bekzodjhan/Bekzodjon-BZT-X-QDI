# BZT-X QDI — P0 audit va inventar

**Sana:** 2026-12-24 · **Versiya:** 1.0 · **Holat:** P0 bajarildi, P1–P3 boshlang'ich darajada
**Manba repo:** `bekzodjhan/Bekzodjon-Teoriyasi` (52 MB, MIT) · **Bu repo:** `bekzodjhan/Bekzodjon-BZT-X-QDI`

Bu hujjat master rejadagi `BZT-000` (inventar va da'volar auditi) va `BZT-001` (risk registri)
vazifalarining natijasi. Har bir da'vo fayl, dalil va holat bilan bog'langan. **Hech bir raqam
taxmin qilinmagan** — manba ko'rsatilmagan joyda "isbotlanmagan" deb yozilgan.

---

## 1. Inventar: manba repodan nima olindi

| Yo'nalish | Manba fayl | Bu repoda | Holat |
|---|---|---|---|
| BZT-R32 / posit / float32 / float64 kodeklari | `bench/formats.py` (409 satr) | `bztqdi/formats.py` (+ bfloat16) | ko'chirildi, o'zgartirilmagan |
| Decimal etalon | yangi | `bztqdi/gold.py` | yozildi |
| Softmax cliff tajribasi | yangi (`experiments/softmax_cliff/`) | shu yerda | bajarildi, 27 test |
| PDF generator | `tools/md2pdf.py` | `scripts/md2pdf.py` | ko'chirildi |
| Litsenziya | `LICENSE` (MIT) | `LICENSE` | ko'chirildi |

**Olinmagan (ataylab):** `bztx/` (BZT-2L kodeki — o'z vazifasi bilan alohida bo'lim bo'lib
qoladi), `glyph/`, `gns/`, `hpc/`, `v6-kitob/` — ular bu yo'nalishning predmeti emas.

---

## 2. Da'volar va dalillar registri

> **Dalil qaysi obyektda olingan.** C1–C10 raqamlari `experiments/softmax_cliff` dagi
> **sintetik ikki sinfli softmax** ustida olingan (`probability(margin)`), model ustida emas.
> Cliff — bu *formatning* xossasi, shuning uchun sintetik zond to'g'ri asbob; lekin registr buni
> aytmasa, o'quvchi C1–C10 ni model natijalari deb o'qishi mumkin. Model ustidagi o'lchovlar
> alohida: `experiments/bound_alloc`, `experiments/low_budget`, `experiments/closed_loop` —
> uchalasi ham **haqiqiy GPT-2 124M** og'irliklari bilan (`data/gpt2/`, 548 MB, commit qilinmagan).

| ID | Da'vo | Dalil | Holat |
|---|---|---|---|
| C1 | Cliff binary32 uchun margin 17.33 da | `results/cliff.json`, `test_measured_cliff_equals_half_ulp_prediction` | **tasdiqlangan** |
| C2 | Cliff bfloat16 uchun 6.24, binary64 uchun 37.43 | o'sha fayl, 0.02 qadamli skan | **tasdiqlangan** |
| C3 | BZT-R32 cliffi = binary64 cliffi (o'z chegarasi emas) | `test_bzt32_cliff_belongs_to_the_kernel_not_the_format` | **tasdiqlangan, cheklov sifatida e'lon qilindi** |
| C4 | BZT-R32 0.5 dan pastda binary32 bilan bit-bayt bir xil | `test_bzt32_is_bit_identical_to_binary32_below_half` — endi **ekshaustiv**: `[0, 0.5)` dagi barcha 2^30 float32 naqshi, `results/bit_identity_sweep.json` | **isbotlangan (ekshaustiv)** |
| C5 | Margin 20 da binary32 `1−p` ni butunlay yo'qotadi, BZT-R32 7.18e-8 saqlaydi | `results/residual.csv` | **tasdiqlangan** |
| C6 | `Σ(p̂−y)` buzilishi: 3.02e-16 (BZT-R32) vs 7.46e-13 (binary32) | `results/sum_to_zero.json` | **tasdiqlangan** |
| C7 | Distillatsiya signali margin 20 da binary32/posit32 uchun **1e-1…1e-12 to'rining hech bir nuqtasida** topilmadi; BZT-R32 uchun **1e-7 va 1e-6 orasida** | `experiments/softmax_cliff/results/distillation_resolution.csv`, `bracket_lo`/`bracket_hi` ustunlari | **o'lchangan, oraliq sifatida** — «1e-6» to'r nuqtasi edi, o'lchov emas |
| C8 | Cliff — ayirishning xossasi: `expm1` margin 130 da 1.6e-17 xato beradi | `results/log_domain.csv` | **tasdiqlangan** |
| C9 | Residualni saqlash binary32 ni 5.08e-10 ga chiqaradi (m=37) | `results/residual_representation.csv` | **tasdiqlangan** |
| C10 | posit32 cliffi 20.11 da | `results/cliff.json` | **o'lchangan**, nazariy bashorat yo'q (o'zgaruvchan aniqlik) |
| H1 | Cliff GPU bf16 matmulda ham shunday bo'ladi | — | **isbotlanmagan** (GPU o'lchovi yo'q) |
| H2 | Bu tuzatish o'quv sifatini oshiradi | — | **isbotlanmagan** (o'quv tajribasi yo'q, P5) |

---

## 3. Risk registri

| # | Risk | Ehtimol | Ta'sir | Chora |
|---|---|---|---|---|
| R1 | "BZT-R32 softmax collapse ni tuzatadi" deb ortiq da'vo qilish | o'rta | yuqori | hisobotda cliff 37.43 = yadro chegarasi ekani ochiq yozilgan; C3 testi buni qo'riqlaydi |
| R2 | Etalon (etalon Decimal) o'zi cliffga tushishi | past | yuqori | `gold.residual()` yopiq formula bilan, ayirishsiz; test bilan qo'riqlanadi |
| R3 | Natijalar kod bilan mos kelmay qolishi | o'rta | o'rta | `test_committed_results_still_match_a_fresh_measurement` regressiya testi |
| R4 | Tasodifiylik kirib qolishi | past | yuqori | `test_no_randomness_in_the_package` manbani skanerlaydi |
| R5 | posit32 sekinligi noto'g'ri talqin qilinishi | o'rta | past | jadvalda "reference only" deb belgilangan |
| R6 | DeepMind maqolasi bilan noto'g'ri bog'lanish | o'rta | o'rta | §10: maqola offline bo'lgan, raqamlar unga bog'lanmagan |
| R7 | bfloat16 yaxlitlash xatosi (RNE emas) | past | o'rta | `bf16_roundtrip` RNE, `finite` maskasi bilan; `inf` buzuq emas (test) |
| R8 | Python versiyalari orasida natija farqi | past | o'rta | CI 3.10/3.11/3.12 da testlarni yurgizadi |

---

## 4. Benchmark xaritasi

| O'lchov | Fayl | nima o'lchanadi | holat |
|---|---|---|---|
| Cliff joylashuvi | `results/cliff.json` | p aynan 1.0 bo'ladigan birinchi margin | 5 format |
| Residual xatosi | `results/residual.csv` | `1−p` nisbiy xatosi, gradient, loss | 5 format × 15 margin |
| Gradient collapse | `results/gradient_collapse.json` | gradient aynan 0 bo'ladigan margin | 5 format |
| Sum-to-zero | `results/sum_to_zero.json` | 10 sinf, 64 namuna, eng yomon holat | 5 format |
| Distillatsiya | `results/distillation.csv`, `..._resolution.csv` | eng kichik ajratiladigan δ | 5 format × 4 margin |
| Log-domen | `results/log_domain.csv` | ayirish vs `expm1` | 9 margin, 0–130 |
| Representatsiya nazorati | `results/residual_representation.csv` | p saqlash vs q saqlash | 5 format × 7 margin |
| Tezlik | `results/throughput.json` | qiymat/s (Python reference) | 5 format |

Muhit: `results/meta.json` (Python, numpy, platforma). **Seed yo'q** — RNG ishlatilmaydi.

---

## 5. Bog'liqliklar va litsenziya

| Paket | Versiya (o'lchangan muhit) | Litsenziya | Nima uchun |
|---|---|---|---|
| numpy | 2.5.5 | BSD-3 | massiv amallari, bit ko'rinishlari |
| matplotlib | 3.11.2 | PSF-based | grafiklar |
| reportlab | 5.2.0 | BSD | PDF |
| pytest | 9.2.0 | MIT | testlar |

Barchasi ruxsat beruvchi litsenziya; repo MIT. Kod ichida boshqa repo manbasi yo'q.

---

## 6. P0 vazifalar taxtasi

| ID | Vazifa | Egasi (rol) | Natija | Holat |
|---|---|---|---|---|
| BZT-000 | Inventar va da'volar auditi | Project Lead + Analyst | shu hujjat, §1–2 | **bajarildi** |
| BZT-001 | Risk registri | Math Lead + QA | shu hujjat, §3 | **bajarildi** |
| BZT-010 | Formal BZT sonli spetsifikatsiya | Math Lead | `bztqdi/formats.py` docstring + hisobot §2 | **qisman** (to'liq spec P1 da) |
| BZT-011 | Reference encoder/decoder + test vektorlari | Codec Engineer | `bztqdi/formats.py`, 27 test | **bajarildi** (softmax doirasi uchun) |
| BZT-020 | Benchmark harness | Systems Engineer | `experiments/softmax_cliff/run.py` | **bajarildi** |
| BZT-021 | Baseline taqqoslash | Analyst | 5 format, Decimal etalon | **bajarildi** |
| BZT-030 | Invariantlar / SMT | Verification Engineer | — | **boshlanmagan** (P3) |
| BZT-031 | Property/fuzz/differensial testlar | QA | 27 test (property + edge + regressiya) | **qisman** |
| BZT-040…090 | Optimizer, AI, prognoz, kvant, HPC, nashr | — | — | **boshlanmagan** |

---

## 7. Yetishmayotgan kirishlar va bloklovchilar

1. **DeepMind maqolasi (Barron et al., 2026)** — to'liq matn yo'q; raqamlar unga bog'lanmagan.
   Bloklovchi emas.
2. **GPU (CUDA/ROCm) muhiti** — bf16 tensor kernelini o'lchash uchun kerak. P8 gacha bloklangan.
3. **Transformator o'quv byudjeti** — H2 gipotezasi (o'quv sifati) uchun. P5 gacha bloklangan.
4. **Kvant simulyatori** — P7 uchun (qiskit yoki braket). Hozircha kerak emas.

---

## 8. Xulosa bloklari

**Tasdiqlangan faktlar:** C1–C9 (yuqorida, har biri fayl va test bilan).
**Gipotezalar:** H1 (GPU), H2 (o'quv sifati) — ikkisi ham o'lchanmagan.
**Yiqilgan testlar:** 3 ta test dastlab yiqildi — uchtasi ham *mening taxminim* xato edi,
o'lchov emas (Decimal 60 xonada `1−p` ni saqlaydi; binary64 margin 20 da hali o'lik emas;
posit32 m=37 da 4.4e-6 beradi). Da'volar aniqlashtirildi, testlar tuzatildi — batafsil
`docs/SOFTMAX_CLIFF_REPORT.md` §4 va commit tarixida.
**Ochiq savollar:** GPU da cliff qanday? O'quv sifatiga ta'siri bormi? Uchta tavsiya (A/B/C)
amalda qanday birlashadi?
**Keyingi qadamlar:** P1 (to'liq sonli spetsifikatsiya) → P3 (property/fuzz testlar) →
P5 (KV-cache use case) → P8 (GPU kernel).
