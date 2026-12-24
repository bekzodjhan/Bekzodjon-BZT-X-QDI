# WP-2 — The bit law: what a codec spends, before it runs

**Bekzodjon Teorijasi / BZT-X-QDI · 24 December 2026 · Xudoyberdiyev Bekzodjon Xamroqul o'g'li**

## 0. O'zbekcha xulosa

- **Qonun bor, va u aniq:** 261 haqiqiy qatorda hull kodning xatosi **median 0.0007 bit**,
  p90 **0.004 bit**; flat kodda **xato 0.000 bit** (108/108 qator aynan).
- **Optimal blok:** model tanlagan blok o'lchov tanlagan blok bilan **36/36 qatorda ±1 qadam**
  ichida.
- **Pol (floor):** `8 + 128/B + 368/n`. O'lchangan 8.4497 = bashorat qilingan 8.4497.
  `test_hull_floor_is_structural` qulflagan **8.97** ham aynan shu formuladan chiqadi.
- **Yopiq forma:** `B* = h·ln2/α`, `h = 128` bit (hull) yoki `80` bit (flat),
  `α = d log₂M / d log₂B` — ma'lumotdan o'lchanadi. α = 0.15…1.02 → B* = 87…573.
- **QARSHI MISOL (reja kutganidan farq):** "optimal blok — 128" **umumiy qonun emas**.
  KV sweep da 192-blok 128 dan **kichikroq** (6.083 vs 6.146 bit), lekin KL **yomonroq**
  (3.834e-3 vs 3.571e-3). Ya'ni 128 ni bit qonuni emas, **buzilish (distortion)** tanlaydi.
- **Konstantalar taxmin emas, o'lchandi:** flat sarlavhasi 8 emas, **10 bayt**
  (`lo,hi` f4 + `bits` u1 + `count` u1). Model 8 bayt deb olganda xato aynan 16/B bo'ldi
  (B=32 da −0.5 bit) — o'lchov konstantani tuzatdi.

## 1. Muammo va ko'lam

9-bitli pol va "optimal blok 128" o'lchangan, lekin **formulasi yo'q** edi. Bu ish paketi
formulani beradi va uni o'lchov bilan tekshiradi. Ko'lam: `bztqdi/twolayer.py` (hull) va
`bztqdi/flat.py` (flat). Kod o'zgarmadi — faqat model qo'shildi.

## 2. Ta'riflar, taxminlar, birliklar

| Belgi | Ma'nosi | Birlik |
|---|---|---|
| `n` | kanaldagi qiymatlar soni | — |
| `B` | blok o'lchami | qiymat |
| `S = ptp(x)` | kanal kengligi (global) | qiymat |
| `rng_b` | blok kengligi | qiymat |
| `u` | blok ichida normallashtirilgan qiymat | [0,1] |
| `d = min(u, 1-u)` | chekkagacha masofa | [0,0.5] |
| `M(B) = max_i d_i·rng_{b(i)}` | eng yomon mutlaq chekka-masofa | qiymat |
| `τ` | yo'l qo'yiladigan xato | **hull: S ga nisbatan**; **flat: mutlaq** |
| `w` | baza kengligi (1 tomon + 5 eksponent + mbits) | bit/qiymat |

**Muhim birlik farqi:** hull `τ` ni kanal kengligiga nisbatan oladi, flat esa mutlaq oladi.
Ikkalasini bir xil deb hisoblash — modelning birinchi xatosi edi (median xato 2.7 bit).

## 3. Lemma va teorema

**Lemma 1 (taper xatosi).** `d = f·2^-k`, `f ∈ [1,2)` ko'rinishida saqlanadi: `k-1` 5 bitda,
`f-1` esa `mbits` bitda, yaxlitlash eng yaqin qiymatga. U holda dekoder xatosi

  `|d̂ − d| ≤ d · 2^-(mbits+1)`.

*Isbot.* `f` ning qadami `2^-mbits`, yaxlitlash xatosi yarim qadam: `|f̂ − f| ≤ 2^-(mbits+1)`.
`d = f·2^-k` bo'lgani uchun `|d̂ − d| = |f̂ − f|·2^-k = d·|f̂−f|/f ≤ d·2^-(mbits+1)` (f ≥ 1). ∎

**Teorema 1 (kenglik qonuni).** Kanal bo'yicha talab `max_i |d̂_i − d_i|·rng_b ≤ τ·S`. Lemma 1
bilan bu

  `mbits ≥ log₂(M(B)/(τ·S)) − 1`,

ya'ni `w(B,τ) = 6 + max(2, ⌈log₂(M(B)/(τ·S))⌉ − 2)`.

**PROOF GAP.** `−2` koeffitsienti ikkita narsadan yig'iladi: yaxlitlashning yarim qadami
(`−1`, Lemma 1 dan) va qidiruvning `⌈·⌉` dan keyin bir qadam pastini sinashi (`−1`). Ikkinchisi
isbotsiz — u **o'lchov** natijasi (153 qatorda median xato 0.0007 bit). Shuning uchun teorema
"bashorat" deb ataladi, "isbot" emas.

**Natija (oqim narxi).** `bits(B,τ) = (w·n + 128·n_blocks + 368)/n` — 16 bayt `lo/hi` har blokda,
46 bayt bosh (42 sarlavha + 4 CRC) butun oqimda.

**Natija (flat, aniq).** `bits = Σ_b [80 + 8·⌈count_b·bits_b/8⌉]/n`,
`bits_b = min(16, max(1, ⌈log₂(rng_b/τ)⌉))`, `rng_b = 0 → 0`.

## 4. Kod

| Fayl | Nima |
|---|---|
| `experiments/bit_law/model.py` | `edge_distance_max`, `hull_width`, `hull_bits`, `flat_bits` — 60 satr |
| `experiments/bit_law/run.py` | 261 qator o'lchovi (6 obyekt × 3 τ × 9/6 blok) |
| `experiments/bit_law/figure.py` | `docs/figures/bzt_bit_law.png` |
| `experiments/bit_law/tests/test_bit_law.py` | 9 test |

## 5. Testlar

`python3 -m pytest experiments/bit_law -q` → **9 passed**.

| Test | Da'vo |
|---|---|
| `test_law_constants_are_the_format_fields` | 1, 5, 2, 128, 80, 16, 368 — formatning o'z maydonlari |
| `test_a_wrong_header_constant_breaks_the_fit` | sarlavhani 2× qilsa xato > 0.5 bit → konstanta yuk ko'taradi |
| `test_law_predicts_measured_bits` | hull median ≤ 0.5, flat max ≤ 0.5 |
| `test_law_predicts_the_block_the_search_picks` | 36/36 ±1 qadam |
| `test_law_predicts_the_floor` | 12 qator < 0.02 bit; `sin` misolida 8.97 |
| `test_local_optimality_criterion` | `128(1/B₁−1/B₂) > w(B₂)−w(B₁)` — qidiruv tanlagan blokda bajarilmaydi |
| `test_closed_form_is_indicative_only` | yopiq forma kamida bir marta diskret optimumdan uzoq (ISS) |
| `test_there_is_no_universal_optimal_block` | B* tarqalishi > 3× — "128 hamma joyda" noto'g'ri |
| `test_kv_sweep_prefers_128_for_quality_not_for_bits` | 192 kichikroq, lekin KL yomonroq |

## 6. Baseline bilan taqqoslash, xom raqamlar

| ko'rsatkich | hull | flat |
|---|---|---|
| qatorlar | 153 | 108 |
| median abs xato | **0.0007** bit | **0.0000** bit |
| p90 abs xato | 0.0041 bit | 0.0000 bit |
| maks abs xato | 1.00 bit | 0.00 bit |
| median o'lchov / bashorat | 13.30 / 13.30 | 16.63 / 16.63 |

Optimal blok: **36/36** ±1 qadam.
Pol: o'lchangan **8.4497** = bashorat **8.4497**.

**α va yopiq forma (hull, `τ = 1e-3`):**

| obyekt | α | `B* = 128·ln2/α` | diskret optimum |
|---|---|---|---|
| GOES16 | 0.80 | 111 | 1024 |
| ISS | 0.41 | 218 | 2048 |
| Moon | 0.78 | 114 | 1024 |
| Parker | 0.88 | 101 | 1024 |
| Voyager1 | 1.02 | 87 | 512 |
| OMNI2 | 0.15 | 573 | 2048 |

## 7. Cheklovlar — qayerda tugaydi

1. **Qonun kenglikni bashorat qiladi, buzilishni emas.** Qaysi blok *sifat* uchun yaxshi —
   bu WP-3 ning ishi. KV da 128 ni aynan shu tanlaydi.
2. **2/153 qatorda qidiruv bir bit kam topadi** (OMNI2, B = 32/64): Lemma 1 — yuqori chegara,
   aniq qiymat emas.
3. **Yopiq forma faqat ko'rsatma.** Diskret `⌈·⌉` qadamlar tufayli ISS da 218 emas, 2048.
4. **Rezidual qatlam modellashtirilmagan.** 153 qatorda qidiruv rezidualni tanlamadi; tanlaganda
   model 1 bitgacha xato beradi.
5. **`n < B` holati** o'lchanmagan (qidiruv bunday blokni tashlab ketadi).

## 8. Qayta chiqarish

```bash
python3 -m experiments.bit_law.run && python3 -m experiments.bit_law.figure && python3 -m pytest experiments/bit_law -q
```

## 9. Qabul qarori

**ACCEPT.** Qonun 261 qatorda median 0.0007 bit xato bilan bashorat qiladi, optimal blokni
36/36 topadi, polni aynan beradi. **Bir da'vo RAD ETILDI:** "optimal blok 128" — bu bit qonuni
emas, rate–distortion qarori; u WP-3 ga o'tkazildi va testda qarshi misol sifatida qulflandi.
