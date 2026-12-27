# Haqiqiy fayl (WP-25): **hisob yutug'i implementatsiyada yo'qoldi**

**Xudoyberdiyev Bekzodjon Xamroqul o'g'li · 24 December 2026 · v0.30**

## 0. O'zbekcha xulosa (halol va og'ir)

WP-24 dagi bayt jadvali **buxgalteriya** edi: u har bir elementga **o'z eksponentasi** bepul
keladi deb hisoblagan. Haqiqiy formatda bu eksponent **saqlanadi** — va narx to'lanadi:

```
per-element eksponent (haqiqiy float)   = 1 + 4 + b = b + 5 bit
blok-floating point (16 element)        = 1 + b + 0.5 bit
mikro-float (2–4 eksponent biti)        = 1 + e + m + 0.125 bit
```

Uch format ham **haqiqiy faylga** yozildi, o'qildi, dekodlandi va model shu kalitlar bilan o'lchandi.

| format | haqiqiy bit/element | fayl | perplexity | top-1 |
|---|---|---|---|---|
| int8 (`amax`, 8.02 bit) | 8.02 | — | ×1.001 | **0.9849** |
| BFP b=7, blok 16 | 8.50 | 6,492,096 B | ×0.999 | 0.9879 |
| BFP b=4, blok 16 | 5.50 | 6,492,096 B | **×313** | **0.0468** |
| mikro e=3 m=4 | 8.125 | 6,205,680 B | ×0.997 | **0.9834** |
| mikro e=2 m=3 | 6.125 | 4,678,128 B | ×1.263 | **0.7089** |
| mikro e=4 m=5 | 10.125 | 7,733,232 B | ×1.001 | 0.9894 |

## 1. Uch xulosa — va bittasi tuzatish

1. **Blok-floating point past bitda o'ladi.** Bitta eksponent 16 elementga: 5.5 bitda perplexity
   **×313** (23 → 7 223), top-1 `0.0468`. Kalit
   vektori ichidagi dinamik oraliq 4 oktavaga sig'maydi. 8.5 bitda esa yaxshi (`0.9879`) — lekin
   u int8 dan **qimmat**.
2. **Mikro-float 8 bitda int8 bilan teng:** `0.9834` vs int8
   `0.9849` — farq 0.15 punkt, xotira esa 8.125 vs 8.02 bit.
   Ya'ni **teng xotirada teng sifat**, yutuq yo'q.
3. **8 bitdan pastda mikro-float int8 dan tezroq qulaydi:** 6.125 bitda `0.7089`, int8 ning 6-bitdagi
   `0.9453` iga qarshi. **Sifat yutug'i (0.9894) esa 10.125 bitga tushadi** — int8 dan **qimmat**.

## 2. Tuzatish: WP-24 ning sarlavhasi bekor qilinadi

> WP-24: "`token` 5.25 bit (0.656 B, fp16 ning 33 % i) int8 dan yaxshiroq".
> **WP-25: bu raqam haqiqiy formatda erishilmaydi.** 5.25 bit — *mantissa* + *bepul eksponent*
> hisobi. Eksponent to'langanda **eng yaxshi holat — int8 bilan tenglik (8.1 bit)**, past bitda esa
> **undan yomonroq**.
>
> **O'lchandi (v0.31, `experiments/byte_table/packed_rel.py`):** eksponenta elementga besh bit
> turadi, ya'ni nisbiy saqlash faylda `b + 7` bit. `rel 4` — **10.25 bit** (top-1 `0.9653`),
> `rel 8` — **14.25 bit**, int8 esa **8.02 bit** va `0.9849`. Ya'ni nisbiy saqlash int8 dan
> **ham qimmat, ham sifatsiz**; "8.1 bitda tenglik" — bu formula, fayl emas.

Chegara valyutasi (nisbiy saqlash) **KL da** ustun (`amax` dan 33×), lekin **fayl hajmida** u
`amax` bilan teng yoki yomonroq, chunki eksponent — bu ham ma'lumot.

## 3. Nima omon qoldi

- **`KL = Σδ²/(2p)`** — nazariy chegara, o'zgarmaydi.
- **`amax` 4 bitdan pastda o'ladi** (WP-16/18) — bu **haqiqiy fayl** bilan ham to'g'ri (BFP,
  mikro-float ikkalasi ham past bitda halokat).
- **Perplexity sezgir emas, top-1 sezgir** (WP-18).
- **Metrikalar bir xil obyekt emas** (WP-18/16b).

## 4. Halol chegaralar

- Bitta model, bitta matn; boshqa modelda raqamlar boshqacha.
- `micro e=3 m=4` da 4 oktava ishlatildi; `e=4` bilan 8 oktava 10.125 bitga tushadi — kelishuv.
- int8 bazasi `amax/127` (per-channel), ya'ni u ham yaxshi tanlangan raqib.
- Bu natija **salbiy**, lekin **muhim**: u "buxgalteriya yutug'i" bilan "implementatsiya yutug'i"
  orasidagi farqni o'lchaydi — va aynan shu farq ko'p maqolalarda yo'qoladi.

## 5. Qayta chiqarish

```bash
python3 -m experiments.packed_format.run        # BFP: blok 16 va 64
python3 -m experiments.packed_format.microfloat # mikro-float: 3 konfiguratsiya
python3 -m pytest experiments/packed_format -q  # 6 test
```
