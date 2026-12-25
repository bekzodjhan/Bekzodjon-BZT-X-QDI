# Bits by the bound (WP-13): the tail earns the bits, the head does not

**Xudoyberdiyev Bekzodjon Xamroqul o'g'li · 24 December 2026 · v0.19**

## 0. O'zbekcha xulosa

Bekzodjon chegarasi `KL = Σ δ_i²/(2p_i)` byudjetni **qanday taqsimlash** kerakligini ham aytadi.
Masofani `b_i` bit nisbiy aniqlikda saqlasak, `δ_i ≤ d_i·2^-b_i`, demak

```
xarajat(b) = Σ_i c_i·2^(-2 b_i),        c_i = d_i²/(2 p_i)
```

`Σ b_i = B` cheklovi ostida minimallashtirish — suv quyish — va yopiq forma bor:

```
b_i = ½·log₂(c_i) + const,      const = B/n − mean(½·log₂ c_i)
```

**Natija:** bitlar `log(d²/p) = 2·log d − log p` bo'yicha ketadi. Ya'ni **qatorning boshi**
(`p → 1`, `d → 0`) **kam** bit oladi (uning `d` si allaqachon kichik), **dumi** (`p → 0`) **ko'p**
bit oladi (KL massa birligiga to'lanadi). Bu — `amax` masshtabi ishlatadigan "kattasini himoya qil"
qoidasining **teskarisi**.

**O'lchov (9 216 haqiqiy diqqat qatori, 512 ustun, bir xil byudjet):**

| taqsimlash | o'rtacha bit | KL (o'rtacha) | p99 | bit@bosh | bit@dum |
|---|---|---|---|---|---|
| uniform 8 | 8.00 | 5.459e-1 | 2.46 | 8.0 | 8.0 |
| uniform 16 | 16.00 | 3.629e-4 | 2.5e-3 | 16.0 | 16.0 |
| head protect (top 1 % → 16) | 8.08 | 5.455e-1 | 2.46 | 16.0 | 8.1 |
| **chegara @ 8** | **8.00** | **5.522e-3** | 3.3e-2 | **5.5** | **13.1** |
| **chegara @ 12** | **12.00** | **5.370e-6** | 4.0e-5 | 15.3 | 20.2 |

- **Bir xil 8 bitda: 99× yaxshiroq** (`5.5e-3` vs `5.46e-1`).
- **`head protect` hech narsa bermaydi** (5.455e-1 — uniform 8 bilan bir xil): eng katta qiymatni
  himoya qilish KL ni qo'riqlamaydi.
- **12 bit chegara 16 bit uniform'dan 68× yaxshi** — ya'ni byudjetni to'g'ri sarflash 4 bitni tejaydi.

## 1. Nega aynan shunday

`c_i = d_i²/(2p_i)`: bosh element uchun `d ≈ 1e-3`, `p ≈ 1` → `c ≈ 5e-7`; dum elementi uchun
`d ≈ 1`, `p = 1e-6` → `c ≈ 5e5`. Nisbat `10^12` → bitlarda `½log₂ ≈ 20` bit farq. Kichik `p` da
xato **qimmat**, chunki KL `δ²/(2p)` — massa kichrayishi bilan bo'linuvchi o'sadi.

## 2. Halol chegaralar

- **Aralash aniqlikdagi KV kesh — prior art** (KIVI, KVQuant; `docs/PRIOR_ART.md`). Da'vo —
  *taqsimlash qoidasi* va uning o'lchovi, g'oya emas.
- **Chegaraning absolyut qiymati 1e-30 dumda bo'sh** (`c` juda katta); u **tartib** uchun ishlaydi.
  Shu sababli jadvalda KL o'lchangan, bashorat esa faqat tartib uchun ishlatilgan: eng yaxshi
  uchtalikda tartib **aynan mos** (`bound@12 < uniform16 < bound@8`), oxirgi ikkitasi esa
  amalda teng (5.455e-1 vs 5.459e-1, 0.07 %).
- **Umumiy pol** (`floor = 1e-12`) barcha taqsimlashlarga bir xil qo'llanadi: musbat massa nol
  bo'lib saqlansa KL cheksiz bo'ladi, cheksizni esa tartiblab bo'lmaydi.
- **Model:** repo ichidagi GPT-2, 512 token, har 8-qator (9 216 qator).

## 3. Qayta chiqarish

```bash
python3 -m experiments.bound_alloc.run        # ~4 daqiqa
python3 -m pytest experiments/bound_alloc -q  # 9 test
```
