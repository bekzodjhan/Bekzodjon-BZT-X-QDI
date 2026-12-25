# Closed loop (WP-14b): the currency survives the model — and the span decides the rest

**Xudoyberdiyev Bekzodjon Xamroqul o'g'li · 24 December 2026 · v0.20.1**

## 0. O'zbekcha xulosa

- **Valyuta modeldan o'tdi.** Bir xil 8 bitda **nisbiy saqlash** `amax`/int8 dan **33× kam qator-KL**
  (`5.05e-06` vs `1.70e-04`) va **0** top-1 almashinuvi
  (int8: 0.59 %, loss `+0.0010`).
- **Kanal darajasida taqsimot — yo'q.** Sabab endi **o'lchangan**: kanal og'irliklari atigi
  **0.68 bit** oraliqda yotadi, ya'ni butun son bitlarda
  **bitta qiymat** chiqadi (`channel_bits_unique = 1`) — taqsimot
  **hech narsa qilmaydi** va natija uniform nisbiy 8 bilan **bit-ma-bit bir xil**.
- **Qator darajasida — ha.** Qator og'irliklari `13.2` bit oraliqda
  (p10 `6.9`), shuning uchun u yerda taqsimot 99× beradi (WP-13).
- **Span qoidasi:** taqsimot faqat og'irliklarining `log₂` oralig'i ~1 bitdan katta bo'lsa
  ishlaydi. Bu — tuzilma, sozlash emas.

## 1. Topilgan xato (va tuzatildi)

Birinchi urinishda Fisher og'irligi **noto'g'ri kesim** bilan hisoblangan: kalitlar o'qi
`q[:CALIB]` bilan kesilgan, holbuki kalibrlash faqat **qatorlar** bo'yicha bo'lishi kerak, kalitlar
butun ketma-ketlikni qamraydi. Kesim tufayli og'irlik sun'iy ravishda "keng" ko'rinib, taqsimot
tasodifiy bitlar bergan va **yutqazgan**. Kesim tuzatilgach og'irliklar tekis bo'lib chiqdi.

## 2. Natija (tuzatilgan)

| saqlash | bit | loss | Δloss | top-1 | qator-KL |
|---|---|---|---|---|---|
| `int8` (amax/254) | 8.00 | 3.1590 | +0.0010 | 0.9941 | 1.697e-04 |
| **`rel 8`** | 8.00 | 3.1579 | -0.0001 | **1.0000** | **5.053e-06** |
| `fisher @ 8` | 8.00 | 3.1579 | -0.0001 | 1.0000 | 5.053e-06 |
| `var @ 8` (nazariy) | 8.00 | 3.1579 | -0.0001 | 1.0000 | 5.053e-06 |
| `var @ 12` | 12.00 | 3.1580 | +0.0000 | **1.0000** | **1.977e-08** |

Baseline loss `3.1580`. `var` — nazariy hosil qilingan sezgirlik:
kanal xatosi `δ_j` skorlarni `q_jδ_j/√d` ga suradi, birinchi tartib normallashuv tufayli yo'qoladi,
demak `KL ≈ (δ_j²/(2d))·Σ_rows Var_p(q_{.j})`.

## 3. Span qoidasi (o'lchangan)

| daraja | og'irlik | `log₂` oraliq | taqsimot bitta qiymatmi? | natija |
|---|---|---|---|---|
| kanal | `Σ_rows Var_p(q_{.c})` | **0.68 bit** | ha (1) | taqsimot = uniform |
| qator | `d²/(2p)` | **13.2 bit** (p10 6.9) | yo'q | 99× (WP-13) |

**Xulosa:** taqsimlashdan foyda olish uchun og'irliklarning `log₂` oralig'i butun-son yaxlitlashdan
(~1 bit) katta bo'lishi shart. Diqqat qatorida u 13 bit, kanalda 0.7 bit — shuning uchun chegara
qatorda ishlaydi, kanalda ishlamaydi.

## 4. Halol chegaralar

- `rel 8` — bu **nisbiy** saqlash; u ham masofa valyutasining natijasi, lekin taqsimot emas.
  Taqsimotning o'zi faqat qator darajasida o'lchangan (WP-13).
- `int8` — LLM.int8 uslubidagi `amax/254`; boshqa amax variantlari boshqacha chiqishi mumkin.
- Bitta model (repo ichidagi GPT-2), 512 token, bitta matn.

## 5. Qayta chiqarish

```bash
python3 -m experiments.closed_loop.run     # ~6 daqiqa, 6 ta saqlash
python3 -m experiments.closed_loop.spans   # ~3 daqiqa, span qoidasi
python3 -m pytest experiments/closed_loop -q
```
