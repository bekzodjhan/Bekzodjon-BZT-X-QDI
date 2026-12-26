# Taqsimot oynasi (WP-21/22): yutuq — **nuqta**, oraliq emas

**Xudoyberdiyev Bekzodjon Xamroqul o'g'li · 24 December 2026 · v0.27**

## 0. O'zbekcha xulosa

WP-20 da token taqsimoti 4 bitda yutdi. Savol: bu **oraliq**mi yoki **nuqta**mi? Ikkala tomondan
ham tekshirildi.

**Pol (`b_min = 2`), ALICE, probe-then-store:**

| bit | `rel` top-1 | `token` top-1 | farq |
|---|---|---|---|
| 6 | 0.9955 | 0.9925 | **−0.30** |
| **4** | 0.9744 | **0.9894** | **+1.51** |
| 3 | 0.9653 | 0.9578 | **−0.75** |

**Tarqoqlikni cheklash (`b_t = clip(budget ± cap)`):**

| bit | cap | oraliq | top-1 | `rel` |
|---|---|---|---|---|
| 6 | 1 | 5..7 | 0.9894 | 0.9955 |
| 6 | 2 | 4..8 | 0.9925 | 0.9955 |
| **4** | 1 | 3..5 | 0.9819 | 0.9744 |
| **4** | 2 | 2..6 | **0.9894** | 0.9744 |

## 1. Uch chegara va sababi

1. **6 bit — taqsimot kerak emas.** `rel` allaqachon `0.9955`
   (0.45 % almashinuv). Hech qanday taqsimot buni yaxshilay olmaydi, lekin **har qanday** taqsimot
   biroz yomonlashtiradi — cap 1 ham, cap 2 ham.
2. **4 bit — oyna.** `rel` `0.9744` (2.56 %), `token` cap 2
   `0.9894` (1.06 %) — **2.4× kam**. Bu yagona ishlaydigan nuqta.
3. **3 bit va undan past — pol bog'lanadi.** `b_min = 2` bilan tarqoqlik juda tor, va 2 bitda umuman
   imkonsiz (2 − 1 = 1 bit farq, u esa yutqazadi — WP-20).

**Umumiy qoida:** taqsimot faqat **pol bilan shift orasidagi tor doirada** foyda beradi. Pol past
bo'lsa — och qolgan tokenlar yutqaziqni keltiradi; shift baland bo'lsa — taqsimlash uchun joy yo'q.

## 2. Halol xulosa

- Yutuq **bitta nuqtada**: 4 bit, `b_min = 2`, cap 2 (yoki cheklovsiz — bir xil natija).
- 6 bitda **yutqazadi** — va cap uni qutqarmadi. Buni yashirmaymiz: algoritm **universal emas**,
  u **4-bitli rejim uchun**.
- Perplexity hamma joyda tegilmagan (`×0.999…×1.006`).
- Bitta model, ALICE; ALICE_LONG da 4 bitdagi yutuq `+0.2` punkt (WP-20).

## 3. Amaliy tavsiya (kutubxona uchun)

```
if budget == 4:  use token allocation (b_t = clip(½log₂w_t + c, 2, 6))
else:            use uniform relative storage
```

Bu — halol mahsulot qoidasi: foyda bor joyda ishlat, foyda yo'q joyda uniform qoldir.


## 5. Span darvozasi (WP-23): **hech qachon ochilmadi** — to'g'ri javob

G'oya: 4 bitda taqsimla, 6 bitda yo'q — qatlam darajasida *span* bo'yicha darvozalashtir
(`span_L ≥ gate` bo'lsagina taqsimla), chunki WP-14b "span > 1 bit bo'lmasa harakat yo'q" degan.

Qatlam spanlari (ALICE, probe):

```
5.3 3.8 10.0 11.5 10.5 13.2 12.5 14.1 11.6 13.2 13.8 13.4
```

- **Barcha 12 qatlamda span ≥ 3.8 bit** — demak 1 va 2 bitlik darvoza
  **hech qachon o'chirmaydi**: `12/12` qatlam taqsimlanadi, natija esa `ungated` bilan **aynan bir
  xil** (6 bitda `0.9925`, 4 bitda
  `0.9894`).
- Ya'ni darvoza g'oyasi **bu modelda ishlamaydi** — lekin sababi muhim: **span harakatni
  darvozalaydi, foyda yo'nalishini emas.** 6 bitda joy bor (span 4–14 bit), taqsimot esa baribir
  yutqazadi.

Bu — WP-15 ("zarur, lekin yetarli emas") ning **uchinchi mustaqil tasdig'i**, va "darvozalashtirib
tuzatamiz" degan tabiiy davoning **yopilishi**. Keyingi safar bu g'oyani qayta sinash shart emas.

## 6. Qayta chiqarish

```bash
python3 -m experiments.floor_sweep.run   # 6, 4, 3 bit, pol 2
python3 -m experiments.spread_cap.run    # cap 1, cap 2
python3 -m experiments.span_gate.run     # span darvozasi (o'chmaydi)
python3 -m pytest experiments/floor_sweep experiments/span_gate -q  # 9 test
```
