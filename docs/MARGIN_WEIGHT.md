# Marja og'irligi (WP-19): hosil qilindi, harakat qildi, yutqazdi — mavzu yopildi

**Xudoyberdiyev Bekzodjon Xamroqul o'g'li · 24 December 2026 · v0.25**

## 0. O'zbekcha xulosa

Top-1 ni KL emas, **marja** hal qiladi: `m_i = s_(1) − s_(2) = log(p_(1)/p_(2))`. Kanal xatosi
`δ_c` marjani `Δq_c·δ_c/√d` ga suradi, demak ag'darilish masshtabi `(Δq_c/m_i)²`. Bundan **hosil
qilingan** og'irlik:

```
w_c = Σ_rows ( q_(1),c − q_(2),c )² / m_i²
```

4 bit, `ALICE` da o'lchov, `ALICE_LONG` da kalibrlash (matnlararo):

| saqlash | perplexity | baseline | top-1 |
|---|---|---|---|
| `rel` (uniform) | 23.066 | ×1.000 | **0.9744** |
| `var` (KL sezgirligi) | 23.062 | ×1.000 | 0.9759 |
| `margin` (marja) | 23.243 | ×1.007 | **0.9442** |

- Marja og'irligining **oralig'i 23.8 bit** (`var` niki
  3.8) — ya'ni u **harakat qiladi**, lekin **noto'g'ri tomonga**:
  top-1 `0.9442` — uniform'dan **3.0 punkt yomon**,
  perplexity ham `×1.007`.
- `var` — **neytral** (`0.9759` vs `0.9744`).

## 1. Nima uchun bu muhim: mavzu yopildi

Uch xil og'irlik sinandi:

| og'irlik | manba | natija |
|---|---|---|
| `Fisher` (`p(1−p)q²`) | taxmin | yutqazdi (WP-14b) |
| `Var_p(q)` | KL dan hosil qilindi | **neytral** / marginal (WP-15, 17, 18) |
| `margin` (`Δq²/m²`) | argmaxdan hosil qilindi | **yutqazdi** (−3 punkt, WP-19) |

Demak **kanal darajasidagi taqsimot — tutqich emas**. Tutqich: (a) **valyuta** — nisbiy saqlash
(qator-KL da 33×, perplexity 2 bitda ×1.00), va (b) **qator darajasidagi taqsimot** (WP-13: 99×).
Kanal darajasida eng yaxshisi — uniform nisbiy saqlash; undan yaxshiroq og'irlik topilmadi.

Bu **rad etilgan da'vo**, lekin foydali: endi kimdir "kanalga bit taqsimlaymiz" desa, uchta
o'lchangan urinish va sababi bor.

## 2. Halol chegaralar

- Bitta model, ikki matn, 4 bit.
- Marja og'irligi `p_(1)/p_(2)` dan olinadi — bu `s_(1) − s_(2)` ga **aynan** teng (softmax), shuning
  uchun yaqinlashuv emas.
- `margin` yutqazishining sababi hali **isbotlanmagan**: u taqsimotning dumini bitsiz qoldiradi,
  ehtimol shu. Bu — keyingi savol, da'vo emas.

## 3. Qayta chiqarish

```bash
python3 -m experiments.margin_weight.run        # ~5 daqiqa
python3 -m pytest experiments/margin_weight -q  # 4 test
```
