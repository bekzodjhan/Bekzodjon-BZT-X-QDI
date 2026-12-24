# WP-5 — Break-even: how slow may the encoder be before the bill goes up

**Bekzodjon Teorijasi / BZT-X-QDI · 24 December 2026 · Xudoyberdiyev Bekzodjon Xamroqul o'g'li**

## 0. O'zbekcha xulosa

- **Yopiq formula:** `v_be = 8 / (8/(v_rival·10⁶) + Δb·P_byte/(P_cpu/3600)) / 10⁶` MB/s.
- **Tasdiqlangan raqam:** `0.256651 MB/s` — `cost_fast.json` dagi pin qilingan qiymat bilan
  **aynan** mos (test: `abs < 1e-4`).
- **Masshtabsiz:** bar uchta mijoz o'lchamida ham **bir xil** (0.2567), chunki saqlash, egress va
  CPU hammasi namunalar soniga proporsional. Faqat dollar farq qiladi: $0.58 → $6.96 → **$579.84**.
- **Sezgirlik (aniq elastikliklar):** CPU narxi **+1.00**, saqlash **−0.43**, egress **−0.57**,
  `bits_rival` **−2.01**, `bits_bzt` **+1.01**, raqib tezligi **+0.0008** (e'tiborsiz).
  Ya'ni bar narxga chiziqli, raqib tezligiga esa deyarli bog'liq emas.
- **Xulosa:** 0.257 MB/s — bu **injenerlik nishoni**: bitta yadroda 0.26 MB/s dan tez kodlasang,
  BZT zfp dan arzon. `bzt_fast` 3.28 MB/s — nishondan **12.8×** yuqori.

## 1. Muammo va ko'lam

Bitlar arzonligi biznes natijasi emas; hisob-faktura natija. Savol: qaysi kodlash tezligida BZT
zfp dan **arzon** bo'ladi? Ko'lam: `experiments/breakeven/model.py`, `bzt_fast` o'lchovlari,
`bzt_ledger.cost` narxlari.

## 2. Ta'riflar, taxminlar, birliklar

| Belgi | Ma'nosi | Birlik |
|---|---|---|
| `b_bzt, b_rival` | bit/qiymat | bit |
| `Δb = (b_rival − b_bzt)/8` | tejangan bayt/qiymat | bayt |
| `P_byte` | saqlash + egress narxi | USD/bayt-yil |
| `P_cpu` | CPU narxi | USD/yadro-soat |
| `v_rival`, `v_bzt` | kodlash tezligi | MB/s |
| `v_be` | break-even tezlik | MB/s |

`P_byte = 23·12/10¹² + 4·0.09/10⁹ = 6.360e-10` USD/bayt-yil
(saqlash ulushi **43.4%**).

**Farazlar:** (H1) bir marta kodlash, `retention = 12` oy; (H2) yiliga 4 analitik o'qish;
(H3) narxlar ro'yxat narxi (S3 Standard, S3 egress, kichik instansiya); (H4) dekod tezligi
hisobga olinadi, lekin bar tenglamasida kodlash ustun.

## 3. Lemma va teorema

**Lemma 1 (bar tenglamasi).** Bir qiymat uchun BZT arzon bo'ladi, agar

  `Δb·P_byte ≥ (t_bzt − t_rival)·P_cpu/3600`,

bu yerda `t = 8/(v·10⁶)`. Tenglikdan `t_bzt` yechiladi va `v_be = 8/(t_bzt·10⁶)`.

**Teorema 1 (masshtabsizlik).** `v_be` ish yuklamasiga (sun'iy yo'ldosh soni, chastota, kanal
soni) **bog'liq emas**.
*Isbot.* `annual_cost` da saqlash, egress va kompyut — uchalasi ham `samples` ga proporsional
(`samples = hz·sekundlar·kanallar·sun'iy yo'ldoshlar`). Tengsizlikning ikkala tomoni `samples` ga
bo'linadi, ya'ni bar faqat **bir qiymat** narxlariga bog'liq. ∎
*(O'lchov: uch stsenariyda bar bir xil, 0.256651; dollar tejash esa `samples` nisbatida.)*

**Teorema 2 (elastikliklar).** `ln v_be` bo'yicha:
`∂/∂ln P_cpu = +1`, `∂/∂ln P_byte = −1` (saqlash va egress ulushlari bo'yicha taqsimlanadi),
`∂/∂ln b_rival = −b_rival/Δb`, `∂/∂ln b_bzt = +b_bzt/Δb`.
*Isbot.* `v_be = 1/(t_rival + Δb·P_byte·3600/P_cpu)/10⁶`; logarifmik differensiallash. ∎
*(O'lchov: +0.999, -0.434,
-0.566, -2.007, +1.007.)*

**PROOF GAP.** Model **bir marta** kodlashni va doimiy narxlarni faraz qiladi; qayta kodlash,
qismli dekod, sovuq saqlash sinfi va IO narxi kirmagan. Shuningdek zfp tezligi (303 MB/s) bitta
o'lchovdan olingan.

## 4. Kod

| Fayl | Nima |
|---|---|
| `experiments/breakeven/model.py` | formula, elastiklik, 3 stsenariy |
| `experiments/breakeven/run.py` | `results/breakeven.json` + `docs/figures/bzt_breakeven.png` |
| `experiments/breakeven/tests/test_breakeven.py` | 5 test |

## 5. Testlar

`python3 -m pytest experiments/breakeven -q` → **5 passed**.

| Test | Da'vo |
|---|---|
| `test_reproduces_the_pinned_breakeven` | `0.256651` (pin bilan 1e-4 ichida) |
| `test_break_even_is_scale_free` | uch stsenariyda bar bir xil, dollar `samples` nisbatida |
| `test_elasticities_are_the_formula` | saqlash+egress = −1, CPU = +1, raqib tezligi < 0.01 |
| `test_curve_crosses_zero_at_the_bar` | bar ostida zarar, ustida foyda |
| `test_no_saving_means_no_bar` | bayt tejalsa 0, aks holda 0 |

## 6. Baseline bilan taqqoslash, xom raqamlar

Kirish: `b_bzt = 5.2666`, `b_rival = 10.49`,
`v_rival = 303 MB/s`, `v_bzt = 3.283 MB/s`.

**Bar: 0.256651 MB/s** (pin 0.256651, mos: True).

| stsenariy | namuna/yil | zfp USD | BZT USD | tejash | % | tezlik zaxirasi |
|---|---|---|---|---|---|---|
| one satellite, housekeeping | 1513.7M | 1.26 | 0.68 | **0.58** | 45.9% | 12.8× |
| constellation of 12 | 18164.7M | 15.16 | 8.20 | **6.96** | 45.9% | 12.8× |
| fleet of 100, 10 Hz | 1513728.0M | 1263.26 | 683.42 | **579.84** | 45.9% | 12.8× |

**Sezgirlik (elastiklik):**

| kirish | ∂ln v_be/∂ln x |
|---|---|
| CPU narxi | +0.999 |
| saqlash narxi | -0.434 |
| egress narxi | -0.566 |
| o'qishlar soni | -0.566 |
| `bits_rival` | -2.007 |
| `bits_bzt` | +1.007 |
| raqib tezligi | +0.0008 |

Rasm: `docs/figures/bzt_breakeven.png` — uch mijoz uchun tejash egri chizig'i, bar va
`bzt_fast` tezligi.

## 7. Cheklovlar — qayerda tugaydi

1. **Bitta kodlash** farazi: qayta kodlash bo'lsa, bar `1/(kodlashlar soni)` ga bo'linadi.
2. **Narxlar ro'yxat narxi**; shartnomada boshqacha bo'lishi mumkin — `PRICES` almashtiriladi.
3. **IO va tarmoq** narxi yo'q; real bulutda egress allaqachon kiritilgan, IO yo'q.
4. **zfp tezligi bitta o'lchov** (303 MB/s); u bar ga deyarli ta'sir qilmaydi (elastiklik 0.0008).
5. **Dekod** tejashga kirmaydi (bar tenglamasida), lekin `annual_cost` da hisobga olinadi.

## 8. Qayta chiqarish

```bash
python3 -m experiments.breakeven.run && python3 -m pytest experiments/breakeven -q
```

## 9. Qabul qarori

**ACCEPT.** Formula pin qilingan 0.256651 ni aynan qayta chiqaradi, masshtabsizlik va elastikliklar
isbotlandi va o'lchov bilan mos, uch stsenariy va bitta rasm tayyor. **Yagona shart:** bar
"bir marta kodlash, ro'yxat narxlari" sharoitida — bu cheklov hujjatda yozilgan.
