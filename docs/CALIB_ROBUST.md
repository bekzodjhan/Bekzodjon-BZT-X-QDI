# Kalibrlash mustahkamligi (WP-17): taqsimot o'z ma'lumotiga yopishmagan

**Xudoyberdiyev Bekzodjon Xamroqul o'g'li · 24 December 2026 · v0.23**

## 0. O'zbekcha xulosa

WP-16 da 4 bitda taqsimot **1.8×** yutdi — lekin **o'zi kalibrlangan qatorlarda**. O'z ma'lumotida
yutadigan natija — **fit**, natija emas. Bu zarba shuni hal qiladi.

4 bit, uch holat, `rel` (uniform nisbiy) — yengilishi kerak bo'lgan pol:

| holat | `rel` top-1 | **`alloc` top-1** | `rel` 2-yarim | **`alloc` 2-yarim** |
|---|---|---|---|---|
| self: 1-yarim → 2-yarim | 0.9785 | 0.9883 | 0.9766 | **0.9961** |
| cross: ALICE_LONG → ALICE | 0.9744 | 0.9759 | 0.9699 | **0.9759** |
| cross: ALICE → ALICE_LONG | 0.9785 | 0.9863 | 0.9766 | **0.9922** |

1. **Self, ushlab turilgan yarimda ham yutadi.** Kalibrlash — birinchi yarim; **ikkinchi yarimda**
   `alloc` `0.9961` vs `rel`
   `0.9766` — ya'ni fit emas.
2. **Boshqa matnga o'tadi.** `ALICE_LONG` da kalibrlangan og'irliklar `ALICE` da ham yutadi
   (`0.9759` vs `0.9744`),
   va teskari yo'nalishda **1.5 punkt** (`0.9922`
   vs `0.9766`).
3. **Loss — durang.** Barcha holatlarda loss farqi `0.005` dan kichik; foyda **top-1** da.
   Buni yashirmaymiz: taqsimot **barqarorlikni** oshiradi (kamroq almashinuv), **lossni** emas.

## 1. Nega bu muhim

"Kalibrlash" degani — og'irliklarni **bir matnda** o'lchab, **boshqasida** ishlatish. Agar yutuq
faqat kalibrlangan qatorlarda bo'lsa, u haqiqiy tizimda foydasiz (yangi matnda yo'qoladi). Uch
holatning uchalasida ham yutuq saqlanib qoldi — demak og'irlik **matn tuzilishiga** bog'liq, aniq
tokenlarga emas.

## 1b. WP-18c tuzatishi (keyinroq qo'shildi)

Keyingi zarba (`docs/THREE_BITS.md`, 5-bo'lim) matnlararo o'tishni **3 va 2 bitda takrorlay olmadi**:
`ALICE` da `alloc` `rel` dan `−0.0075` (3 bit) va `−0.0045` (2 bit) ga **yomonroq**. Shuning uchun
bu hujjatdagi "matnlararo o'tadi" da'vosi **pasaytiriladi**: u faqat **4 bitda va `+0.0015`**
(marginal) bilan kuzatilgan. O'z-o'zini ushlab turilgan yarimdagi yutuq (`0.9961` vs `0.9766`)
**o'z kuchida qoladi**.

## 2. Halol chegaralar

- Ikki matn ham bir xil kitobdan (Alice); boshqa janr/modelda tekshirilmagan.
- `cross (long -> alice)` da farq kichik (`+0.0015` top-1) — **ishonch chegarasida**.
- Loss bo'yicha farq yo'q — da'vo faqat **top-1 barqarorligi** haqida.
- 4 bit — yagona byudjet; 3 bitda tekshirilmagan.

## 3. Qayta chiqarish

```bash
python3 -m experiments.calib_robust.run        # ~8 daqiqa, 3 holat
python3 -m pytest experiments/calib_robust -q  # 5 test
```
