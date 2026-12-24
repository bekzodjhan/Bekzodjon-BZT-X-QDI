# WP-3 — The metric: what a per-value bound does not say

**Bekzodjon Teorijasi / BZT-X-QDI · 24 December 2026 · Xudoyberdiyev Bekzodjon Xamroqul o'g'li**

## 0. O'zbekcha xulosa

- **Ikki lemma 147 456 qatorda tekshirildi, buzilish yo'q:** Pinsker `KL ≥ D²/2` va siljish
  `KL ≤ 2ε` (`ε = max|Δscore|`).
- **Pinsker qattiq:** median `KL/(D²/2) = 1.65` — ya'ni chegara
  2× ichida. Siljish chegarasi esa **2728× bo'sh** — kafolat, bashorat emas.
- **Metrika xulosasi:** qatorni **kogerent xato** `E = Σᵢ|q·Δkᵢ|/√d` boshqaradi. Spearman:
  `KL~E` = **0.748** / **0.374**, `KL~per-value` =
  0.682 / 0.118. E **har ikki kodda** yutadi.
- **QARSHI MISOL (asosiy):** *e'lon qilingan* chegara bo'yicha tartib **teskari**.
  int8 **0.0524** va'da qiladi (aniqligi 1.00×),
  flat **1.1781** (va'dasi 69.8× bo'sh).
  Ya'ni int8 **22× xavfsizroq** ko'rinadi, lekin KL da
  **3.03× yomonroq**. Chegara — va'da, bashorat emas.

## 1. Muammo va ko'lam

`bound.json`: int8 ning per-value chegarasi qattiqroq (0.052), flat niki bo'sh (1.178), lekin
attention zarari int8 da 3.2× yomon. Demak **noto'g'ri metrika** ishlatilgan. Bu ish paketi
qaysi metrika to'g'ri ekanini o'lchaydi va chegaralarni isbotlaydi.

## 2. Ta'riflar, taxminlar, birliklar

| Belgi | Ma'nosi |
|---|---|
| `sᵢ = q·kᵢ/√d` | skor (logit) |
| `Δᵢ = ŝᵢ − sᵢ` | skor xatosi |
| `ε = maxᵢ|Δᵢ|` | softmax ko'radigan eng katta siljish |
| `E = Σᵢ|Δᵢ|` | **kogerent chegara**: bir vaqtda erishiladigan maksimum |
| `p = softmax(s)`, `p̂ = softmax(ŝ)` | qator ehtimollari |
| `D = ‖p̂ − p‖₁` | qator siljishi |
| `KL = KL(p‖p̂)` | qator buzilishi |

Birlik: KL — nat (bit emas); `D` — ehtimol birligida [0,2]; `ε`, `E` — logit birligida.

## 3. Lemma va teorema

**Lemma 1 (Pinsker).** `KL(p‖p̂) ≥ ½‖p−p̂‖₁² = D²/2`.
*Isbot:* Pinsker tengsizligi (Csiszár–Körner, Lemma 11.6.1) tabiiy logarifmda
`KL ≥ ½‖·‖₁²` beradi; tabiiy logdan 2-asosga o'tish KL ni `1/ln2` ga ko'paytiradi, ya'ni
`KL₂ ≥ D²/(2 ln 2)`. O'lchovda tabiiy log ishlatilgan, shuning uchun `KL ≥ D²/2`. ∎
*(O'lchov: 73728 qator × 2 kod, buzilish **0**; median nisbat 1.65.)*

**Lemma 2 (siljish chegarasi).** `|Δᵢ| ≤ ε` bo'lsa, `KL(p‖p̂) ≤ 2ε`.
*Isbot.* `p̂ᵢ = pᵢe^{Δᵢ}/Z`, `Z = Σⱼ pⱼe^{Δⱼ}`.
`KL = ln Z − Σᵢ pᵢΔᵢ`. `ln Z ≤ ln(e^ε Σp) = ε`, va `−ΣpᵢΔᵢ ≤ ε`. Demak `KL ≤ 2ε`. ∎
*(O'lchov: buzilish **0**, lekin bo'shlik 2728× — bu chegara
xavfsizlik uchun, dizayn uchun emas.)*

**Teorema (metrika).** `E ≥ ε` doim, va `E = Σᵢ|q·Δkᵢ|/√d`. Per-value chegara `εᵢ` faqat
`Σᵢ|qᵢ|εᵢ` orqali `E` ga ta'sir qiladi. Shuning uchun **bir xil per-value xatoda** kogerent
(korrelyatsiyalangan) xato ko'proq zarar beradi.
*Isbot:* uchburchak tengsizligi: `|q·Δkᵢ| ≤ Σⱼ|qⱼ||Δkᵢⱼ| ≤ ‖q‖·max‖Δkᵢ‖`. ∎
*Natija:* `D ≤ √(2·KL)` (Lemma 1) va `KL ≤ 2E` (Lemma 2 + `ε ≤ E`).

**PROOF GAP.** `E` va `KL` orasidagi aniq funksional bog'lanish yozilmagan: `E` — yuqori
chegara, lekin qator ichida xatolar qanday taqsimlanganiga qarab bo'sh qoladi. O'lchangan
korrelyatsiya (Spearman 0.748) — dalil, isbot emas.

## 4. Kod

| Fayl | Nima |
|---|---|
| `experiments/attention_metric/run.py` | GPT-2 512 token, 2 kod, 147 456 qator |
| `results/metric.json` | chegaralar, bo'shliqlar, korrelyatsiyalar |
| `results/rows_*.npz` | har qatorning `eps, E, D, kl, per_value, stated` |
| `experiments/attention_metric/tests/test_metric.py` | 7 test |

## 5. Testlar

`python3 -m pytest experiments/attention_metric -q` → **7 passed**.

| Test | Da'vo |
|---|---|
| `test_pinsker_holds_on_every_row` | 147 456 qatorda `KL ≥ D²/2` |
| `test_pinsker_is_tight_within_two` | median nisbat ≤ 2 |
| `test_shift_lemma_holds_on_every_row` | `KL ≤ 2ε` hamma qatorda |
| `test_shift_bound_is_a_guarantee_not_a_predictor` | bo'shlik > 100× (hujjatlashtirilgan) |
| `test_coherent_error_predicts_better_than_per_value` | Spearman(E) > Spearman(per-value), ikki kodda |
| `test_stated_bound_ordering_is_reversed` | va'da tartibi teskari (qarshi misol) |
| `test_counterexample_rows_exist` | per-value median ostida, KL yuqori desilda qatorlar bor |

## 6. Baseline bilan taqqoslash, xom raqamlar

| ko'rsatkich | int8 | flat 8 bit |
|---|---|---|
| qatorlar | 73728 | 73728 |
| eng yomon KL | **2.348e-03** | **7.757e-04** |
| eng yomon `ε` | 0.3398 | 0.1045 |
| eng yomon `E` | 39.3 | 12.1 |
| haqiqiy per-value xato | 0.0524 | 0.0169 |
| **e'lon qilingan chegara** | **0.0524** | **1.1781** |
| va'da / haqiqat | 1.00× | **69.8×** |
| Pinsker bo'shligi (median) | 1.65× | 1.69× |
| siljish chegarasi bo'shligi | 2728× | 2344× |
| Spearman `KL~E` | **0.748** | **0.374** |
| Spearman `KL~per-value` | 0.682 | 0.118 |

**Teskari tartib:** int8 va'dasi flat nikidan 22× qattiqroq,
lekin KL da 3.03× yomonroq.

## 7. Cheklovlar — qayerda tugaydi

1. **`2ε` chegarasi dizayn uchun yaroqsiz** (2728× bo'sh). U faqat
   "buzilmaydi" degan kafolat.
2. **`E` — yuqori chegara, bashorat emas.** U qatorlarni *tartiblaydi* (Spearman
   0.748), lekin KL qiymatini bermaydi.
3. **Bitta model, bitta matn, 512 token.** Boshqa modelda koeffitsientlar boshqacha bo'lishi mumkin.
4. **`D` va `KL` tabiiy logda**; 2-asosga o'tish `1/ln2` koeffitsientini qo'shadi.
5. **Top-1 flips** bu ish paketida o'lchanmadi (u `bound.json` da).

## 8. Qayta chiqarish

```bash
python3 -m experiments.attention_metric.run && python3 -m pytest experiments/attention_metric -q
```

## 9. Qabul qarori

**ACCEPT.** Ikkala lemma 147 456 qatorda buzilmadi, Pinsker 2× ichida qattiq, va metrika da'vosi
o'lchov bilan tasdiqlandi: qatorni **kogerent xato `E`** boshqaradi, per-value chegara emas.
**Yangi metrika:** hisobotda `E` va `D` ko'rsatilsin; `max|Δvalue|` yolg'iz o'zi chalg'itadi,
chunki u va'da, bashorat emas.
