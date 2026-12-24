# BZT-X QDI

**Quantum · Deterministic · Intelligence** — sonli formatlar, siqish, AI xotirasi va
verifikatsiya uchun **o'lchovga asoslangan** muhandislik dasturi.

**Xudoyberdiyev Bekzodjon Xamroqul o'g'li** · MIT · **v0.1.0** · [english](README.md)

> *"When something is important enough, you do it even if the odds are not in your favor."*
> — Elon Musk, *60 Minutes*, 2012-yil 18-mart

Bu repo o'sha gap tufayli bor. Yarim tugatib qo'yilgan yo'nalish — **ehtimollik 1 ga yaqin
saqlanganda aslida nima bo'ladi** — endi tugatilgan, o'lchangan va test bilan qo'riqlangan.
Qoida bitta: **o'lchovsiz da'vo — gipoteza, va u gipoteza deb yoziladi.**

---

## Birinchi natija: softmax precision cliff

Logitlar farqi `m = z₁ − z₀` bo'lsa, ehtimollik `p = σ(m)`, va uning butun ma'lumoti
`1 − p ≈ e^−m` qoldig'ida. Bu qoldiq `p` ni saqlayotgan formatning qadami (spacing) dan kichik
bo'lganda format `p = 1.0` qaytaradi, gradient `p − 1` **aynan nolga** aylanadi, loss esa
jimgina nol bo'ladi. 60 xonali Decimal etaloniga qarshi, margin 0 → 130, **birorta tasodifiy
son ishlatilmagan**:

| | bfloat16 | binary32 | posit32 | **BZT-R32** | binary64 |
|---|---|---|---|---|---|
| cliff: `p` aynan 1.0 bo'ladigan birinchi `m` | 6.24 | 17.33 | 20.11 | **37.43** | 37.43 |
| `1 − p` nisbiy xatosi, `m = 20` | 1.00 | 1.00 | 8.07e-1 | **7.18e-8** | 1.80e-8 |
| `m = 20` da ko'rinadigan eng kichik `δ` | yo'q | yo'q | yo'q | **1e-6** | 1e-7 |
| `Σ(p̂ − y)` buzilishi, 10 sinf, `m = 30` | 7.46e-13 | 7.46e-13 | 7.46e-13 | **3.02e-16** | 3.02e-16 |

Nazariya **aynan** mos: bfloat16 uchun `ln(2⁹) = 6.238` → o'lchandi 6.24; binary32 uchun
`ln(2²⁵) = 17.329` → 17.33; binary64 uchun `ln(2⁵⁴) = 37.430` → 37.43.

### BZT-R32 Softmax Collapse ni tuzatadimi?

**Format ichida — ha**, o'zi boshqara oladigan 24 bit uchun. `p` o'rniga chekkagacha masofa
`d = min(p, 1−p)` saqlansa, binary32 yo'qotadigan qoldiq **o'sha 4 baytda** saqlanadi va
`Σ(p̂ − y)` binary64 darajasiga qaytadi.

**Yadrodan narida — hech bir format tuzata olmaydi.** BZT-R32 ning o'z cliffi 37.43, va bu
**binary64 ning** cliffi: saqlash kodeki o'ziga berilgan qiymatdan aniqroq bo'la olmaydi.
Hisobot buni **cheklov** sifatida yozadi, test esa qo'riqlaydi.

**Asl sabab — ayirish.** `1 − p` ni ayirish bilan hisoblash qoldiqni olishning noto'g'ri yo'li.
`−expm1(log σ(m))` to'g'ri, va u **har bir formatda**, binary32 ni ham qo'shib, cliffni
margin **130** gacha yo'qotadi (nisbiy xato 1.6e-17).

| | O'zgarish | Natija | Narx |
|---|---|---|---|
| **A** | ehtimollarni BZT-R32 da saqlash | 24 bit qo'shimcha qoldiq, kod o'zgarmaydi | 4 bayt, binary32 cast dan 2.2× |
| **B** | `1 − p` ni hech qachon ayirmaslik: `log_softmax` + `expm1` | istalgan marginda cliff yo'q | kod o'zgarishi, xotira narxi yo'q |
| **C** | ehtimol emas, **qoldiq** saqlash (checkpoint, distillatsiya buferi) | binary32 `m = 37` da 5.08e-10 ga chiqadi | interfeys o'zgarishi |

A va B birga ishlaydi: B yadro chegarasini, A saqlash chegarasini yo'qotadi.

*To'liq hisobot: [`docs/SOFTMAX_CLIFF_REPORT.pdf`](docs/SOFTMAX_CLIFF_REPORT.pdf)
(inglizcha + 2 bet o'zbekcha xulosa) · audit va P0 registri:
[`docs/00_AUDIT_P0.md`](docs/00_AUDIT_P0.md).*

---

## Qanday ishga tushirish

```bash
pip install -r requirements.txt

python3 -m pytest experiments -q                 # 27 test, ~2 s
python3 -m experiments.softmax_cliff.run         # results/*.json + results/*.csv
python3 -m experiments.softmax_cliff.charts      # docs/figures/*.png
```

Yuqoridagi har bir jadval ikkinchi buyruq bilan qayta hosil bo'ladi. `results/meta.json` da
Python/numpy versiyalari va platforma yozilgan; `results/cliff.json` ni regressiya testi yangi
o'lchov bilan solishtiradi — **maqola kod bilan mos kelmay qololmaydi.**

---

## Ichida nima bor

```
bztqdi/
  formats.py       bfloat16, binary32/64, posit16/32, BZT-R32 (self-contained encode/decode)
  gold.py          60 xonali Decimal etalon: sigma, 1−sigma yopiq formulada, softplus
experiments/softmax_cliff/
  softmax.py       cliff joyi, qoldiq aniqligi, gradient collapse, sum-to-zero,
                   distillatsiya aniqligi, log-domen nazorati, tezlik
  run.py           -> results/*.json, results/*.csv
  charts.py        -> docs/figures/*.png
  results/         hisobotdagi har bir raqam, xom JSON va CSV
  tests/           27 test: nazariya, format shartnomasi, etalon, nazorat, regressiya
docs/
  00_AUDIT_P0.md            inventar, da'vo/dalil registri, risk registri, vazifalar taxtasi
  SOFTMAX_CLIFF_REPORT.md   hisobot (manba)
  SOFTMAX_CLIFF_REPORT.pdf  hisobot (PDF, 8 bet, EN + UZ xulosa)
  figures/                  beshta o'lchangan grafik
  plan/                     dastur nizomi: master reja, vazifalar registri, shu brief
scripts/md2pdf.py           Markdown -> PDF
```

---

## Dastur holati

| Bosqich | Nima | Holat |
|---|---|---|
| P0 | repo auditi, da'vo/dalil registri, risk registri | **bajarildi** — `docs/00_AUDIT_P0.md` |
| P1 | formal sonli spetsifikatsiya, reference kodek | **qisman** — bu masala uchun yozilgan va testlangan |
| P2 | benchmark harness (baseline, versiya, seed) | **bajarildi** (shu tajriba uchun) |
| P3 | property/fuzz/differensial testlar, invariantlar | **qisman** — 27 test, fuzz va SMT qoldi |
| P4 | adaptiv koeffitsiyent optimizatori | boshlanmagan |
| P5 | bitta AI xotira / KV-cache qo'llanishi | boshlanmagan — **keyingi tabiiy qadam** |
| P6 | bitta prognoz qo'llanishi | boshlanmagan |
| P7 | kvant maqsadga muvofiqlik tajribasi | boshlanmagan |
| P8 | GPU/HPC profili va kernellari | boshlanmagan — CUDA mashina kerak |
| P9 | mustaqil takrorlash va nashr | boshlanmagan |

---

## Bu repo buzmaydigan qoidalar

1. **O'lchanmagan da'vo yo'q.** Har bir raqam `results/` dagi faylga va uni qayta hosil
   qiladigan buyruqqa ishora qiladi. Gipotezalar `H`, faktlar `C` deb belgilanadi (P0 registri).
2. **Tasodifiylik yo'q.** Namunalar van der Corput ketma-ketligi, etalon — Decimal, va test
   manbani `random` uchun skanerlaydi.
3. **Lossless va lossy hech qachon aralashmaydi.** Bu tajriba — xato chegaralangan saqlash haqida.
4. **Cheklovlar yutuqlar bilan birga chop etiladi.** BZT-R32 0.5 dan pastda binary32 bilan
   bit-bayt bir xil; u akkumulyatsiya driftini kamaytirmaydi; posit32 oddiy ehtimolliklarda
   undan yaxshi; ZFP BZT-2L kodekidan tez. Har biri — o'lchov, yon berish emas.
5. **Sintetik ma'lumot hech qachon.** Ma'lumot topilmasa, band **ochiq qoladi**, qulay
   o'rinbosar bilan to'ldirilmaydi.

---

## Dasturning boshqa qismi

BZT ning siqish tomoni ota-repoda:
[`bekzodjhan/Bekzodjon-Teoriyasi`](https://github.com/bekzodjhan/Bekzodjon-Teoriyasi) —
`bztx/` (BZT-2L kosmik telemetriya kodeki, v2.0, 30 real kanal va 10 yillik OMNI2 da ZFP ga
qarshi tekshirilgan) va `bench/` (BZT-R32 vs binary32/64/posit) — bu yerdagi formatlar
o'sha yerdan **o'zgartirilmasdan** olindi.

## Iqtibos

```bibtex
@misc{bztqdi2026,
  author = {Xudoyberdiyev, Bekzodjon Xamroqul o'g'li},
  title  = {BZT-X QDI: the softmax precision cliff, measured},
  year   = {2026},
  note   = {v0.1.0. Beshta format, 60 xonali etalon, margin 0-130, deterministik},
  url    = {https://github.com/bekzodjhan/Bekzodjon-BZT-X-QDI}
}
```

MIT litsenziyasi. **Qarshi misol tasdiqdan foydaliroq** — ma'lumot va uni hosil qilgan buyruq
bilan issue oching.
