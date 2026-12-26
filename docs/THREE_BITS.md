# Tub chegara (WP-18): perplexity ko'r, top-1 ko'rmaydi

**Xudoyberdiyev Bekzodjon Xamroqul o'g'li · 24 December 2026 · v0.24**

## 0. O'zbekcha xulosa

WP-16 8 → 6 → 4 bitni ko'rdi. Bu zarba **3 va 2 bitga** tushadi va **perplexity** ni yakuniy metrika
sifatida qo'shadi (loss `3.16` — yuqori, lekin `ppl = exp(nll)` farqni ko'zga ko'rinadigan qiladi).

| bit | saqlash | perplexity | baseline ga nisbatan | top-1 moslik |
|---|---|---|---|---|
| 3 | amax | 144.87 | **×6.16** | 0.2461 |
| 3 | rel | 23.53 | **×1.00** | 0.9727 |
| 3 | alloc | 23.60 | **×1.00** | 0.9707 |
| 2 | amax | 2518.37 | **×107.06** | 0.0684 |
| 2 | rel | 23.47 | **×1.00** | 0.9355 |
| 2 | alloc | 23.53 | **×1.00** | 0.9434 |

Baseline: perplexity `23.524` (nll `3.1580`).

1. **`amax` butunlay yiqiladi.** 3 bitda `×6.16`,
   2 bitda **`×107`** (`2518` vs `23.5`) va top-1
   `0.0684` — model amalda ishlamaydi.
2. **`rel` 2 bitda ham perplexityni ushlab turadi:** `×1.00`
   (ya'ni **shovqin ichida**), lekin top-1 `0.9355` ga tushadi.
3. **`alloc` 2 bitda top-1 ni yaxshilaydi:** `0.9434` vs
   `0.9355` — almashinuv `6.5 %` → `5.7 %` (**12 % kam**).

## 1. Eng muhim saboq: metrikalar bir xil narsani o'lchamaydi

- **Perplexity** — ehtimollik taqsimotining silliqligi. KV kvantlashuvi unga deyarli tegmaydi
  (`×1.00`), chunki keyingi-token **taqsimoti** barqaror qoladi.
- **Top-1** — argmax, ya'ni taqsimotdagi eng katta element. U **sezgir**: 2 bitda 6.5 % almashinadi.
- **`amax`** ikkalasini ham buzadi, chunki u kichik elementlarda nisbiy xatoni ulkan qiladi
  (`δ²/(2p)` portlaydi).

Ya'ni "perplexity bo'yicha 2 bit bepul" degan xulosa **chala** bo'lardi: taqsimot saqlanadi, qaror
esa yo'qoladi. Ikkalasi ham yozildi.

## 2. Halol chegaralar

- Bitta model (kichik GPT-2, lug'ati kichik), bitta matn (512 token), bitta kalibrlash.
- Baseline perplexity `23.5` — katta modelda raqamlar boshqacha bo'ladi;
  **nisbatlar** (`×`) esa mazmunli.
- 2 bitda `rel` ning perplexity `×1.00` ekani **hayratlanarli** — shuning uchun alohida test bilan
  qulflandi; boshqa matnda takrorlanishi kerak.
- `alloc` ning 2 bitdagi yutug'i (`+0.8` punkt top-1) — kichik, lekin `rel` ustida.

## 3. Qayta chiqarish

```bash
python3 -m experiments.three_bits.run        # ~8 daqiqa, 2 byudjet × 3 saqlash
python3 -m pytest experiments/three_bits -q  # 6 test
```
