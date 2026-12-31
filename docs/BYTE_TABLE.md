# Bayt jadvali (WP-24): haqiqiy bit hisobi va mahsulot raqami

> **⚠️ BU HUJJAT QAYTA KO'RILGAN (superseded by v0.30).** Bu yerda tuzatilgan narsa — **belgi**
> (`b` → `b + 1`); tuzatilmagan narsa — **eksponenta**: u bepul deb hisoblangan. Eksponenta
> saqlanganda ≤5.25 bitli qatorlar bekor qilinadi; eng yaxshi holat — int8 bilan **tenglik**
> (~8.1 bit). Qarang: [`PACKED_FORMAT.md`](PACKED_FORMAT.md) (v0.30) va [`../CLAIMS.md`](../CLAIMS.md)
> (C-Q02, C-Q03, C-Q04). Matn o'chirilmagan: bekor qilingan gaplar joyida belgilangan.

**Xudoyberdiyev Bekzodjon Xamroqul o'g'li · 24 December 2026 · v0.29**

## 0. Tuzatish (muhim, birinchi o'rinda)

Oldingi hisobotlarda "4 bit" deb atalgan saqlash aslida **5 bit** edi: `store_relative_signed(x, b)`
har oktavada `2^b` sath beradi **va alohida belgi** — ya'ni `b + 1` bit. Shuning uchun:

> **WP-13 … WP-23 dagi barcha "b bit" — mantissa bitlari; to'liq kenglik `b + 1`.**

Bu zarba hammasini **haqiqiy to'liq kenglikda** qayta o'lchadi va masshtabni ham qo'shdi:

| format | bitlar |
|---|---|
| `float16` | 1 belgi + 10 mantissa + 5 eksponenta = **16** |
| `amax` int8 | 1 belgi + 7 sath, har kanalga bitta fp16 masshtab = **8.02** |
| `rel` B | `1 + b` + har 64-element vektorga bitta fp16 masshtab = **b + 1.25** |
| `token` B | shu, `b_t` probe og'irligidan, pol 2 = **mean(b_t) + 1.25** |

## 1. Mahsulot jadvali (ALICE, 663 token, baseline ppl 23.074)

| format | bit/element | bayt | fp16 ga nisbatan | perplexity | nisbat | top-1 |
|---|---|---|---|---|---|---|
| `amax 8 total` | 8.02 | 1.003 | 50.2 % | 23.105 | ×1.001 | 0.9849 |
| `rel 8 total` | 8.25 | 1.031 | 51.6 % | 23.077 | ×1.000 | 0.9940 |
| `rel 5 total` | 5.25 | 0.656 | 32.8 % | 23.066 | ×1.000 | 0.9744 |
| `token 5 total` | 5.25 | 0.656 | 32.8 % | 23.068 | ×1.000 | 0.9894 |
| `rel 4 total` | 4.25 | 0.531 | 26.6 % | 23.193 | ×1.005 | 0.9653 |
| `token 4 total` | 4.25 | 0.531 | 26.6 % | 23.162 | ×1.004 | 0.9578 |

## 2. Uch xulosa

1. **Valyuta — teng bitda ham yutadi.** 8.25 bit nisbiy vs 8.02 bit int8: top-1
   `0.9940` vs `0.9849` — **+0.9 punkt**,
   xotira esa deyarli bir xil. Bu — hisob tuzatilgandan keyin ham saqlanadigan asosiy natija.
2. **Mahsulot raqami:** `token` 5.25 bitda (**0.656 bayt,
   fp16 ning 32.8 % i**) top-1
   `0.9894` beradi — bu **int8 ning 8.02 bitdagi
   0.9849 dan yaxshiroq**, va **35 % kam xotira** bilan. — *bekor qilindi (C-Q03), superseded by v0.30: eksponenta saqlanmagan*
3. **4.25 bitda taqsimot yutqazmaydi — u yutqazadi:** `token` `0.9578`
   vs `rel` `0.9653`. Ya'ni WP-20 dagi "4 bit" yutug'i aslida
   **5.25 bit** yutug'i edi. Oyna — 5.25 bit, 4.25 emas.

## 3. Amaliy tavsiya (yangilangan)

```
fp16 →  2.00 B/element, top-1 1.0000
rel  8 →  1.03 B (52 %), top-1 0.9940     # int8 dan yaxshiroq, bir xil xotirada
token 5 → 0.66 B (33 %), top-1 0.9894     # int8 dan yaxshiroq, uchdan bir xotirada
rel  4 →  0.53 B (27 %), top-1 0.9653     # eng agressiv, taqsimotsiz
```

Ya'ni **uchdan bir xotira bilan int8 dan yaxshiroq** — bu chegara valyutasining mahsulotdagi ifodasi.

## 4. Halol chegaralar

- Bitta model, bitta ketma-ketlik (ALICE), bitta probe; ALICE_LONG da raqamlar biroz boshqacha
  (WP-20: +0.2 punkt).
- Bit hisobi **amortizatsiyalangan masshtabni** o'z ichiga oladi (vektor uchun bitta fp16); real
  formatda bu masshtab ham saqlanadi.
- Perplexity hamma qatorda `×1.000…×1.005` — farq **qaror barqarorligida**, ehtimollikda emas.
- "Bayt" — hisoblangan, **paketlangan fayl hali yozilmagan**; keyingi qadam shu.

## 5. Qayta chiqarish

```bash
python3 -m experiments.byte_table.run       # 4 saqlash, haqiqiy kenglik
python3 -m experiments.byte_table.add_5bit  # 5-bitli qatorni qo'shadi
python3 -m pytest experiments/byte_table -q # 5 test
```
