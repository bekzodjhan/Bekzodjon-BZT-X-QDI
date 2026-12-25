# The header's rounding error (WP-9): a theorem, a census, and two statement defects

**Xudoyberdiyev Bekzodjon Xamroqul o'g'li · 24 December 2026 · v0.14**

## 0. O'zbekcha xulosa

- **Aniq chegara chiqarildi:** `|x − x̂| ≤ |δlo| + |δ(hi−lo)| + (span + |δ(hi−lo)|)/(2(2^b−1))`.
  Ilgari e'lon qilingan `yarim qadam + max(|δlo|,|δhi|)` **teorema emas**: uchlar qarama-qarshi
  tomonga yumaloqlansa, xato **3× gacha** kam ko'rsatiladi. Korpusda bu **10377**
  blokda (**50%**) uchraydi, maksimal **2.72×**.
- **Lekin eski chegara o'lchovda hech qachon buzilmadi:** `delivered/old ≤
  1.0000000001` — ya'ni u **tasodifan** omon qolgan, isbot tufayli emas.
- **Ikki xatolik bizning *bayonotimizda* edi, kodekda emas:**
  1. **Birliklar:** `encode_channel(tol)` **absolyut** (`bits = log2(span/tol)`), lekin biz
     `tol·span` (nisbiy) va'da qilgan edik. Voyager VY blokida farq **1.9e4×**.
  2. **Konstanta:** header haddi `|δlo| + |δ(hi−lo)|`, `max(|δlo|,|δhi|)` emas.
- **Haqiqiy chegaralar (ikkalasi ham `stated_bound` da aytilgan):** 16-bit shift
  (8673 blok) va katta ofsetli kanallarda header haddi (eng kattasi
  **1006** birlik). Shu sababli `tol` 5114 blokda
  bajarilmaydi — lekin **jimgina emas**.
- `twolayer` va indekslangan format `lo`/`hi` ni **float64** saqlaydi → header aniq, hadd yo'q.

## 1. Teorema

Blok: `lo ≤ x ≤ hi`, `span = hi − lo`, `M = 2^b − 1`, kod `q = rint(u·M)` (`u = (x−lo)/span`),
dekod `x̂ = lo' + (q/M)(hi' − lo')`, bunda `lo' = fl32(lo)`, `hi' = fl32(hi)`.

`δlo = lo' − lo`, `δhi = hi' − hi`, `δ = δhi − δlo` deb belgilaymiz va `q/M = u + ε`,
`|ε| ≤ 1/(2M)`:

    x̂ − x = δlo + (u+ε)(span + δ) − u·span
           = δlo + u·δ + ε(span + δ)

Demak

    |x̂ − x|  ≤  |δlo| + |δ| + (span + |δ|)/(2M)          (*)

Bu **o'tkir**: eng yomon holat `u → 1` va `ε = −1/(2M)` da, ya'ni `hi` ga yaqin qiymatlarda
erishiladi. `|δ| ≤ |δlo| + |δhi|` bo'lgani uchun (*) `max(|δlo|,|δhi|)` dan **2–3× katta**
bo'lishi mumkin.

## 2. Eski formula nima uchun yetarli emas

Konstruksiya: `base = fl32(8e9)` (spacing 512), `lo = base + 0.6·512`, `hi = base + 2.4·512`.
`lo` **yuqoriga**, `hi` **pastga** yumaloqlanadi: `|δlo| = 204.8`, `|δhi| = 204.8`,
`|δ| = 409.6`. Eski: `0.5·span/M + 204.8`; yangi: `204.8 + 409.6 + ...` → **nisbat 3.00**.
Test: `test_opposite_sign_rounding_breaks_the_old_bound`.

## 3. Korpus bo'yicha sanoq (20859 blok, 6 obyekt, tol ∈ {1e-2, 1e-3, 1e-4})

| obyekt | blok | `exact > old` | `tol` bajarilmadi | `tol·span` bajarilmadi | 16-bit shift |
|---|---|---|---|---|---|
| GOES16 | 414 | 330 | 167 | 107 | 179 |
| ISS | 2430 | 1888 | 1122 | 8 | 1365 |
| Moon | 432 | 365 | 216 | 202 | 216 |
| Parker | 810 | 741 | 406 | 37 | 413 |
| Voyager1 | 414 | 414 | 207 | 207 | 207 |
| OMNI2 | 16359 | 6639 | 2996 | 0 | 6293 |
| **jami** | **20859** | **10377** | **5114** | **561** | **8673** |

Eng yomon blok (chegara **o'tkir**): `OMNI2/V_sw` @ 30080, tol 0.001,
span 48, lo 329: yetkazilgan **3.662165e-04**, `stated_bound`
**3.662165e-04**, nisbat **1.0000000001**.

## 4. Birliklar xatosi

`encode_channel(x, tol)` `bits = ceil(log2(span/tol))` dan foydalanadi → `tol` **absolyut**,
kafolat `tol/2 + header`. Hujjatlarda esa va'da `tol·span` (nisbiy) deb yozilgan edi.
Voyager-1 `VY` bloki: span **5.357e-5**, `lo = −16.4016`, `tol = 1e-4` → 1 bit, yetkazilgan
**2.712e-5** ≤ `tol` ✓, lekin `tol·span = 5.36e-9` ✗. Ya'ni "5000× buzilish" — **noto'g'ri
va'da bilan** solishtirish natijasi. Nisbiy shartnoma kerak bo'lsa, `relative_bits(rel)`:
`bits = ceil(log2(1/rel))` (bu blok uchun 14 bit, 1 emas).

Nisbiy shartnoma narxi (korpus bo'yicha qo'shimcha bit/qiymat):
tol 1e-2 → **0.132**, 1e-3 → **0.151**, 1e-4 → **0.216**.

## 5. Ikki haqiqiy chegara (jimgina emas, `stated_bound` da)

1. **16-bit shift.** `span/tol > 2^16` bo'lsa kodek 16 bitda to'xtaydi:
   8673 blok. Bu `tol` ni bajarib bo'lmaydigan holatlarning asosiy sababi.
2. **Katta ofsetli kanallar.** OMNI2 kabi kanallarda `lo ~ 1e9` → `ulp32 = 512–1024`, header
   haddi **1006** birlik. Absolyut `tol` kichik bo'lsa, bu hadd ham yetarli
   emas — va `stated_bound` buni ko'rsatadi.

## 6. Nima qilish kerak

- **Kontrakt — `stated_bound`**, `tol` emas. `bound_reachable` faqat "`stated_bound ≤ tol`" ni
  bildiradi.
- Nisbiy aniqlik kerak bo'lsa: `relative_bits(rel)` bilan bit ajrat, `relative_bound` bilan baho
  ber — va narxini yuqoridagi jadvaldan ol.
- `twolayer`/indekslangan formatda header haddi **yo'q** (f64) — katta ofsetli kanallar uchun
  shu konteynerni ishlat.

## 7. Qayta chiqarish

```bash
python3 -m experiments.header.run          # ~90 s
python3 -m pytest experiments/header -q    # 9 test
```
