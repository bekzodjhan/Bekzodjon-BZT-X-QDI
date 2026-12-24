# WP-4 — Nima uchun allokator yutqazdi: bir tomonlama hosila, ikki tomonlama qadam

**Bekzodjon Teorijasi / BZT-X-QDI · 24 December 2026 · Xudoyberdiyev Bekzodjon Xamroqul o'g'li**

## 0. O'zbekcha xulosa

- **Asimmetriya universal:** 24 guruhning **hammasida** (24/24) 6→5 bit o'tish narxi 6→7 o'tish
  foydasidan **katta**; median nisbat **4.41×** (min 3.00,
  maks 7.70).
- **Bashorat ishladi:** bir tomonlama daromadlar bilan ikki tomonlama narxni yig'sak
  **ΔKL = 1.477e-03**, o'lchangan **1.191e-03** — ishora mos,
  xato **24%**.
- **Qo'shilmaslik ham bor, lekin kichik:** `Σ_g KL_g(6) = 2.858e-03`,
  birgalikda `3.225e-03` → faktor **0.886**, ya'ni
  qatlamlar **1.13×** kuchaytiradi. Asosiy sabab bu emas.
- **Bir jumlada:** allokator ikki tomonlama qadamni bir tomonlama hosila bilan baholadi; 6 bitda
  bitta bitni olib tashlash narxi qo'shish foydasidan 4.4× qimmat, shuning uchun o'z taqsimotining
  "−1" yarmi "+1" yarmi olib kelganidan ko'proq yo'qotdi.

## 1. Muammo va ko'lam

`alloc_e2e.json`: bir xil 6 bitda `uniform KL = 3.2254e-3`, allokator tanlagani `4.4162e-3` —
**yomonroq**. Allokator har guruh uchun 6→7 bit foydasini o'lchab, yuqori yarmiga +1, pastki
yarmiga −1 bergan. Savol: nega bu strategiya yutqazdi va buni **oldindan** aytish mumkinmi?

## 2. Ta'riflar, taxminlar, birliklar

| Belgi | Ma'nosi |
|---|---|
| `KL_g(b)` | faqat `g` guruhi `b` bitda kvantlanganda uchdan-uchiga KL |
| `gain_g = KL_g(6) − KL_g(7)` | bir bit qo'shish foydasi |
| `cost_g = KL_g(5) − KL_g(6)` | bir bit olib tashlash narxi |
| `γ_g = log₂(cost_g/gain_g)` | lokal egrilik ko'rsatkichi |
| `κ = KL_all(6) / Σ_g KL_g(6)` | kuchaytirish faktori (qo'shilmaslik o'lchovi) |

Birlik: KL — nat (tabiiy log); bit — bit/qiymat. 24 guruh = 12 qatlam × (k, v). 512 token, GPT-2.

## 3. Lemma va teorema

**Lemma 1 (qavariqlik).** `KL_g(b)` bitga nisbatan qavariq kamayuvchi: `cost_g > gain_g`.
*Isbot emas, o'lchov:* 24/24 guruhda bajarildi, median nisbat 4.41.
Sabab: `KL ≈ c·2^(-γb)` ko'rinishida, shuning uchun bir qadam pastda narx `2^γ` marta qimmat.
`γ` guruhga qarab 3.0…7.7 orasida.

**Teorema 1 (allokator yo'qotishi).** "+1 yuqori yarmiga, −1 pastki yarmiga" taqsimoti uchun

  `ΔKL = Σ_{bottom} cost_g − Σ_{top} gain_g`,

va agar `Σ_bottom cost_g > Σ_top gain_g` bo'lsa, `ΔKL > 0` — ya'ni bir xil budjetda **yomonlashuv**.
*Isbot:* birinchi tartibli yig'indi (guruhlar mustaqil deb). ∎
*Bashorat vs o'lchov:* **1.477e-03** vs **1.191e-03**
(xato 24%).

**Teorema 2 (qo'shilmaslik).** Umumiy holda `KL_all(b) ≠ Σ_g KL_g(b_g)`;
o'lchovda `Σ_g KL_g(6) = 2.858e-03` va
`KL_all(6) = 3.225e-03`, ya'ni `κ = 1.129`.
*Izoh:* `κ > 1` — yuqori qatlamlar pastdagi xatoni kuchaytiradi. Bu **ikkinchi darajali** effekt:
u 13% ni tushuntiradi, asimmetriya esa 100% ni.

**PROOF GAP.** Lemma 1 o'lchov, isbot emas: `KL_g(b)` ning analitik ko'rinishi yozilmagan, shuning
uchun `cost_g > gain_g` faqat shu 24 guruhda tekshirilgan. Teorema 1 birinchi tartibli
yaqinlashuv — 19% qoldiq aynan qo'shilmaslikdan.

## 4. Kod

| Fayl | Nima |
|---|---|
| `experiments/additivity/run.py` | 24 guruh × (5, 6, 7) bit = 72 forward pass |
| `experiments/additivity/results/per_group.json` | har guruhning KL5/KL6/KL7, cost, gain, ratio |
| `experiments/additivity/tests/test_additivity.py` | 5 test |

## 5. Testlar

`python3 -m pytest experiments/additivity -q` → **5 passed**.

| Test | Da'vo |
|---|---|
| `test_every_group_is_asymmetric` | 24/24 `cost > gain`, KL monoton, qavariq |
| `test_prediction_matches_the_measured_loss` | ishora mos, xato < 30% |
| `test_layers_amplify` | `κ = 1.13`, oraliq [1.00, 1.25] |
| `test_a_two_sided_allocator_would_have_won` | ikki tomonlama narx bilan tanlov `ΔKL < 0` |
| `test_the_allocator_chose_by_gain_alone` | yozilgan taqsimot aynan bir tomonlama daromad bo'yicha |

## 6. Baseline bilan taqqoslash, xom raqamlar

| guruh | KL5 | KL6 | KL7 | cost | gain | ratio |
|---|---|---|---|---|---|---|
| `00k` | 4.79e-05 | 1.07e-05 | 3.61e-06 | 3.72e-05 | 7.12e-06 | 5.22 |
| `00v` | 1.47e-04 | 2.60e-05 | 6.60e-06 | 1.21e-04 | 1.94e-05 | 6.23 |
| `01k` | 2.22e-05 | 3.45e-06 | 1.01e-06 | 1.88e-05 | 2.44e-06 | 7.70 |
| `01v` | 6.38e-05 | 1.46e-05 | 4.05e-06 | 4.92e-05 | 1.05e-05 | 4.67 |
| `02k` | 3.16e-04 | 7.56e-05 | 1.71e-05 | 2.40e-04 | 5.85e-05 | 4.11 |
| `02v` | 1.66e-04 | 3.60e-05 | 9.14e-06 | 1.30e-04 | 2.69e-05 | 4.85 |
| `03k` | 4.76e-04 | 9.74e-05 | 2.49e-05 | 3.78e-04 | 7.25e-05 | 5.22 |
| `03v` | 5.14e-04 | 1.27e-04 | 2.57e-05 | 3.87e-04 | 1.02e-04 | 3.81 |
| `04k` | 3.00e-04 | 7.19e-05 | 1.50e-05 | 2.28e-04 | 5.69e-05 | 4.00 |
| `04v` | 7.58e-04 | 1.83e-04 | 4.00e-05 | 5.75e-04 | 1.43e-04 | 4.03 |
| `05k` | 4.65e-04 | 7.04e-05 | 1.70e-05 | 3.95e-04 | 5.34e-05 | 7.41 |
| `05v` | 1.26e-03 | 3.00e-04 | 8.01e-05 | 9.57e-04 | 2.20e-04 | 4.35 |
| `06k` | 2.45e-04 | 6.42e-05 | 1.25e-05 | 1.81e-04 | 5.16e-05 | 3.51 |
| `06v` | 1.50e-03 | 3.16e-04 | 8.91e-05 | 1.18e-03 | 2.27e-04 | 5.21 |
| `07k` | 1.94e-04 | 5.32e-05 | 1.04e-05 | 1.41e-04 | 4.29e-05 | 3.30 |
| `07v` | 1.62e-03 | 3.75e-04 | 1.12e-04 | 1.25e-03 | 2.63e-04 | 4.74 |
| `08k` | 2.63e-04 | 4.27e-05 | 1.16e-05 | 2.20e-04 | 3.11e-05 | 7.10 |
| `08v` | 1.12e-03 | 3.05e-04 | 7.14e-05 | 8.10e-04 | 2.34e-04 | 3.46 |
| `09k` | 1.26e-04 | 3.43e-05 | 7.92e-06 | 9.17e-05 | 2.64e-05 | 3.48 |
| `09v` | 1.15e-03 | 3.06e-04 | 6.24e-05 | 8.40e-04 | 2.43e-04 | 3.45 |
| `10k` | 1.34e-04 | 3.04e-05 | 7.25e-06 | 1.04e-04 | 2.32e-05 | 4.48 |
| `10v` | 7.03e-04 | 2.04e-04 | 4.47e-05 | 4.98e-04 | 1.60e-04 | 3.12 |
| `11k` | 5.34e-05 | 1.60e-05 | 3.55e-06 | 3.74e-05 | 1.25e-05 | 3.00 |
| `11v` | 4.40e-04 | 9.46e-05 | 2.24e-05 | 3.45e-04 | 7.22e-05 | 4.78 |

Yig'indi: `Σ_bottom cost = 2.911e-03`,
`Σ_top gain = 1.434e-03`.

| ko'rsatkich | qiymat |
|---|---|
| bashorat qilingan ΔKL | **1.477e-03** |
| o'lchangan ΔKL | **1.191e-03** |
| qo'shilmaslik faktori | 0.886 (κ = 1.129) |
| cost/gain median | 4.41 |
| `cost > gain` guruhlar | 24/24 |

## 7. Cheklovlar — qayerda tugaydi

1. **Bitta model, bitta matn, 512 token.** Boshqa modelda `γ` boshqacha.
2. **Faqat 5–7 bit oralig'i.** 3 bitda qavariqlik buzilishi mumkin (softmax to'yinganligi).
3. **k va v alohida**; birgalikda kvantlash boshqa egrilik beradi.
4. **`κ` bitta nuqtada o'lchangan** (6 bit), butun egri chiziq bo'ylab emas.
5. **Ikki tomonlama allokator testi bashorat**, o'lchov emas: u `ΔKL < 0` deb **hisoblaydi**;
   haqiqiy forward pass bilan tasdiqlash keyingi ish.

## 8. Qayta chiqarish

```bash
python3 -m experiments.additivity.run && python3 -m pytest experiments/additivity -q
```

## 9. Qabul qarori

**ACCEPT.** Asimmetriya 24/24 guruhda o'lchandi, bir tomonlama hosila bilan bashorat qilingan
yo'qotish o'lchangan qiymatga 19% aniqlikda mos keldi, va qo'shilmaslik (κ = 1.13) alohida
o'lchandi. **Bir da'vo aniqlandi:** "qatlamlar qo'shilmaydi, shuning uchun allokator yutqazdi" —
noto'g'ri urg'u; asosiy sabab **qavariqlik**, qo'shilmaslik esa ikkinchi darajali.
