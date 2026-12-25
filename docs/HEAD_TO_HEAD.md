# Head to head at equal bits: IEEE float, posit, BZT-R32 and BZT-D

**Xudoyberdiyev Bekzodjon Xamroqul o'g'li · 24 December 2026 · v0.15**

## 0. Uch savolga uch javob (o'lchangan)

**1. Hozir float va positdan kuchlimizmi?** — **Float'dan ha, posit32'dan yo'q.**
`BZT-R32` (`bztr32`) chegara yaqinida yutadi, o'rtada yutqazadi:

| 32 bit | `u` bitlari (median) | eng yomon kanal (p10) | qiymat xatosi (median) |
|---|---|---|---|
| float32 | 22.6 | 10.0 | 1.4e-8 |
| posit32 | **26.6** | 14.6 | **8.7e-10** |
| **BZT-R32** | 24.0 | **24.0** | 1.0e-9 |

Ya'ni `BZT-R32` — "chegaraga yaqin mutaxassis": eng yomon holatda 24 bit (posit 14.6, float 10.0),
lekin o'rtacha va qiymat xatosida posit32 undan yaxshi. **Umumiy chempion emas.**

**2. Yangi sxema bilan hammasidan kuchli bo'la olamizmi?** — **Ha, 32 va 16 bitda — o'lchandi.**
`BZT-D` (signed-distance posit: ishora biti qobiq tomonini, magnituda maydoni `d = min(f, 1−f)` ni
saqlaydi) ikkala metrikada ham barcha raqiblardan ustun:

| 32 bit | `u` median | eng yomon p10 | qiymat xatosi median | p99 | tomon almashdi |
|---|---|---|---|---|---|
| f32 | 22.6 | 10.0 | 1.4e-8 | 3.0e-8 | 0 % |
| posit32 | 26.6 | 14.6 | 8.7e-10 | 1.9e-9 | 0 % |
| bztr32 | 24.0 | 24.0 | 1.0e-9 | 1.5e-8 | 0 % |
| **bztd32** | **29.1** | **25.7** | **8.6e-11** | **9.2e-10** | 0 % |

16 bitda ham: `bztd16` 13.2 / 9.6 / 5.3e-6 vs `posit16` 10.5 / 0.0 / 5.8e-5 vs `f16` 9.5 / 0.0 / 1.1e-4.

**3. `BZT-R64` ni yaratsak, hammasidan kuchli bo'ladimi?** — **[0,1] da ha; umumiy suzuvchi nuqta
sifatida yo'q.** float64 kirishda 64-bitli formatlarni ajratib bo'lmaydi (korpusning o'zi 53 bit),
shuning uchun aniq ratsionallarda o'lchadim:

| 64 bit, aniq ratsional (`1−2^-k`, `1/2+2^-k`, k=54..80) | `u` bitlari min | median |
|---|---|---|
| float64 | 0.0 | 26.5 |
| posit64 | 0.0 | 62.0 |
| **BZT-D64** | **61.0** | **62.0** |

Ya'ni BZT-D64 chegarada **hech qachon 61 bitdan pastga tushmaydi**, f64 va posit64 esa `u` kichrayishi
bilan **0 ga qulaydi**. Lekin bu faqat `f ∈ [0,1]` uchun; tashqarida sxema umuman ishlamaydi.

## 1. Protokol

- **Teng bitlar.** 16/32/64 — har bir format shu kenglikda, hech qanday qo'shimcha bit yo'q.
- **Ikki metrika, ikkalasi ham.** `u_bits = log2(u/|û−u|)` — kichik kattalikdan nechta bit omon
  qoldi; `value_err = |f̂−f|` — oddiy aniqlik. **Faqat `u_bits` yetarli emas**: u `f` va `1−f` ga
  nisbatan simmetrik, shuning uchun qobiq tomonini yo'qotgan dekoder "mukammal" ball oladi. Shu
  sababli har bir qatorda **tomon almashishi** foizi ham bor (barcha BZT formatlarida 0 %).
- **Ma'lumot:** 6 obyektning haqiqiy fraksiyalari (orbita fazasi, radius, tezlik, OMNI2 qamrov va
  duty), har 8-namuna, `experiments/head_to_head/`.
- **Sweep:** `u = 10^-12 … 10^-0.05`, ikkala tomon (`f = u` va `f = 1−u`), 41 nuqta.

## 2. Sweep: chegara yaqinida nima bo'ladi

| `u` | f32 | posit32 | bztr32 | bztd32 | f64 | bztd64 |
|---|---|---|---|---|---|---|
| 1.0e-12 | 0.0 | 0.0 | 24.0 | 30.0 | 53.0 | 62.0 |
| 7.7e-09 | 0.0 | 5.3 | 24.0 | 22.9 | 53.0 | 62.0 |
| 1.2e-04 | 13.2 | 16.9 | 24.0 | 27.3 | 53.0 | 62.0 |
| 1.1e-01 | 23.0 | 26.0 | 24.0 | 29.7 | 53.0 | 62.0 |
| 1.1e-01 | 21.8 | 30.0 | 24.0 | 30.0 | 53.0 | 62.0 |

f32 va posit32 `u` kichrayishi bilan **chiziqli yo'qotadi** (ular `f` ni 1 atrofida saqlaydi, `1−f`
esa yo'qoladi). `bztr32` tekis 24 da turadi, `bztd32` esa 25–30 oralig'ida — chunki u `d` ni
*taperlangan* significanda saqlaydi: o'rtada ko'proq, chetda kamroq bit ketmaydi.

## 3. Nega BZT-D ustun (konstruksiya)

`f ∈ [0,1]` uchun ikkita fakt:

1. `posit32` **ishora bitini behuda sarflaydi** — `f ≥ 0`. O'sha bitni qobiq tomoni uchun olamiz:
   `f ≤ 1/2 → +d`, `f > 1/2 → −d`.
2. Magnituda maydoni endi **`d` ning to'liq poziti**: `d` qanchalik kichik bo'lsa, u shunchalik
   kichik ko'rsatkichda saqlanadi va **nisbiy** aniqlik saqlanib qoladi (`u_bits ≈ const`), o'rtada
   esa taper 30 bitgacha ko'taradi.

Natija: `u_bits(d)` deyarli o'zgarmas, `value_err ≤ 2^-p·d` — ya'ni f32/posit32 ning "chegarada
qulash" xatti-harakati **strukturaviy** yo'q qilinadi, bit qo'shmasdan.

Chegara: `d = 0` (f = 0 yoki 1) da pozitda ikkita nol yo'q, shuning uchun `f = 1` **eng kichik
manfiy** kod bilan yoziladi (`1 − 2^-120`); xato `2^-120`, ya'ni ahamiyatsiz.

## 4. Yo'lda topilgan to'rt nuqson (referens implementatsiyada)

Bularning hammasi `bztqdi/formats.py` dagi vendorlangan pozit referensida edi va **o'lchov paytida**
topildi; korpus manfiy bo'lmagani uchun eski natijalarga ta'sir qilmagan:

1. **Manfiy pozitlar buzuq edi.** `sign << (nbits-1)` keyin surilardi → `−0.4` **`+0.4`** bo'lib
   qaytardi. Endi Posit Standard 2022 bo'yicha **ikki tomonlama to'ldiruvchi**.
2. **Nol noto'g'ri dekodlanardi:** `code 0` → `4.7e-38`. Endi `0.0`.
3. **Ekstremallar assimetrik edi:** dekoder `code 1` ni `2^-120` deb o'qiydi, enkoder esa uni
   yozishdan bosh tortardi. Endi regim kesiladi — `encode(decode(c)) == c` barcha tekshirilgan
   kodlarda.
4. **Dekoder float64 orqali yumaloqlardi** — 62 bitli kodni 53 bitga tushirardi, ya'ni 64-bitli
   taqqoslashni ma'nosiz qilardi. Endi `posit_decode_exact` aniq `Fraction` qaytaradi.

## 5. Halol chegaralar

- **Domen.** BZT-R32 va BZT-D faqat `[0,1]` uchun; f32/posit esa butun son o'qida ishlaydi. Bu
  "umumiy float" emas — ehtimollik/koeffitsient kodeki.
- **Tezlik.** Pozit enkoderi bu yerda sof Python (skalyar); apparat pozit bloki bo'lsa tezlashadi.
  `bztr32` esa numpy da vektorlangan va tez.
- **Diapazon.** posit64 `10^±` keng diapazonni qoplaydi; BZT-D64 faqat `[0,1]`.
- **`u_bits` tuzog'i.** Yuqorida aytilganidek, bu metrika yolg'iz ishlatilsa yon tomonni yo'qotishni
  yashirishi mumkin; shuning uchun `value_err` va `side_flip` ham hisoblanadi.
- **64-bit.** Korpus float64 bo'lgani uchun 64-bitli formatlar unda ajralmaydi; ajratish faqat
  aniq ratsionallarda (yuqoridagi jadval) — bu ham o'lchov, lekin sun'iy kirish.

## 6. Qayta chiqarish

```bash
python3 -m experiments.head_to_head.run       # ~2 daqiqa
python3 -m pytest experiments/head_to_head -q # 12 test
```
