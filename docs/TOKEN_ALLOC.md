# Token taqsimoti (WP-20): **BIRINCHI YUTGAN ALGORITM**

**Xudoyberdiyev Bekzodjon Xamroqul o'g'li · 24 December 2026 · v0.26**

## 0. O'zbekcha xulosa

Uch kanal og'irligi yutqazdi. Sabab chegaraning o'zida ko'rinib turardi: **kanal — KL to'lanadigan
obyekt emas, massa to'lanadi.** Keshda kalitning massasi — unga berilgan diqqat. Demak taqsimot
**token** bo'yicha bo'lishi kerak:

```
w_t = Σ_rows p(1−p)·s²          s = q·k_t/√d
```

`p(1−p)` — qator qarorining dispersiyasi, `s²` — nisbiy xatoning shu tokenga ta'siri. Keyin oddiy
suv quyish: `b_t = ½log₂w_t + const`.

**Protokol:** per-token bitlar bir matndan boshqasiga **ko'chmaydi** (indekslar mos kelmaydi). Shuning
uchun real tizim qiladigan ish: **bitta probe-pass** (prefill) — shu ketma-ketlikning o'zida
o'lchab, keyin saqlash. Bu aynan o'lchandi.

| ketma-ketlik | bit | `rel` top-1 | **`token` top-1** | almashinuv | perplexity |
|---|---|---|---|---|---|
| ALICE (663) | 4 | 0.9744 | **0.9894** | 2.56 % → **1.06 %** | ×1.000 |
| ALICE_LONG (512) | 4 | 0.9785 | **0.9805** | 2.15 % → **1.95 %** | ×0.997 |
| ALICE (663) | 2 | 0.9276 | 0.9110 | — | ×1.010 |

- **4 bitda ikkala ketma-ketlikda ham yutadi**: ALICE da almashinuv **2.56 % → 1.06 %** (**2.4× kam**),
  ALICE_LONG da 2.15 % → 1.95 % (**1.1× kam**).
- **Perplexity tegilmagan**: ×1.000 va ×0.997.
- **2 bitda yutqazadi** (`0.9110` vs `0.9276`): byudjet juda yupqa, `b_min = 1` ko'p tokenni och qoldiradi.

## 1. Rad etilgan mexanizm (natija emas)

Men "attention sink eng kam bit oladi" deb bashorat qilgandim — **noto'g'ri chiqdi**: sink
**eng ko'p** bit oladi (`7.6`), eng past og'irlikli token esa
`2.3`. Ya'ni yutuq sinkka bit **berishdan** keladi, undan
**olishdan** emas. Algoritm ishlaydi, mexanizm haqidagi hikoya esa tuzatilishi kerak — buni test
bilan qulfladim (`test_the_sink_prediction_was_wrong`).

Ehtimoliy to'g'ri o'qish: sinkning skori juda katta, shuning uchun uning **nisbiy** xatosi butun
qatorning shaklini buzadi; kichik og'irlikli tokenlar esa hech qachon argmax bo'lmaydi.

## 2. Nega bu **yutgan** algoritm (boshqalardan farqi)

| daraja | nima | natija |
|---|---|---|
| kanal | 768 ta kanal bo'yicha bitlar | uch og'irlik ham yutqazdi / neytral |
| **token** | **har bir kalit tokeni uchun bitlar** | **4 bitda ikkala ketma-ketlikda yutadi** |
| qator | qator elementi (kesh emas) | 99× (WP-13) |

Ya'ni massa **token** darajasida taqsimlanadi — bu kvantlashda haqiqiy tutqich.

## 3. Halol chegaralar

- Probe-pass **shu ketma-ketlikda** — matnlararo ko'chmaydi (indekslar mos kelmaydi). Bu usulning
  xossasi; real tizimda prefill bor, shuning uchun amaliy.
- Yutuq **o'lchami ketma-ketlikka bog'liq**: +1.5 punkt (ALICE) va +0.2 punkt (ALICE_LONG).
- 2 bitda yutqazadi; 4 bit — bu algoritmning ish diapazoni.
- Bitta model, ikki ketma-ketlik, perplexity o'zgarmagan (ya'ni yutuq **qaror barqarorligida**).

## 4. Qayta chiqarish

```bash
python3 -m experiments.token_alloc.run         # ~7 daqiqa, 4 va 2 bit
python3 -m experiments.token_alloc.verify_long # ~5 daqiqa, ikkinchi ketma-ketlik
python3 -m pytest experiments/token_alloc -q   # 6 test
```
