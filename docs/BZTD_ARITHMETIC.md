# Distance arithmetic (WP-11): the formula that survives the boundary

**Xudoyberdiyev Bekzodjon Xamroqul o'g'li · 24 December 2026 · v0.16**

## 0. O'zbekcha xulosa

- **Teorema.** Bernulli KL divergensiyasi faqat **masofalarga** bog'liq:

  ```
  KL(p ‖ q) = d_p·log(d_p/d_q) + (1 − d_p)·log((1 − d_p)/(1 − d_q)),   d_p = min(p, 1−p)
  ```

  O'ng tomonda `p` ham, `q` ham yo'q. Natijalar: `KL(p‖q) = KL(1−p‖1−q)`, va hisoblash uchun
  `log1p(−d)` kerak, `log(1−d)` emas.
- **O'lchov (32-bit arifmetika, 32-bit saqlash).** Chegara vazifalarida qiymat-birinchi yo'l
  **68 % qatorda butunlay qulaydi** (`median` nisbiy xato **1.0**), masofa-birinchi yo'l esa
  **2.5e-6** beradi va **birorta qator 10 % dan oshmaydi**. `logit`/`odds` da qiymat-birinchi yo'l
  `inf` qaytaradi (64 % qator), masofa yo'li javob beraveradi.
- **Muhim halol nuqta:** `bztd32` saqlash **yolg'iz** yordam bermaydi — u `f32` bilan aynan bir xil
  qulaydi (`bztd32+f` ustuni). **Juftlik** (saqlash + formula) hissa qo'shadi.
- **Qayerda ortda qolamiz:** `logit`/`odds` da qiymat hali ifodalanadigan oraliqda qiymat-birinchi
  forma bir log bilan ishlaydi va 2–4× aniqroq; `f64` hali ham eng aniq (lekin `u < 2^-53` da u ham
  qulaydi — `docs/HEAD_TO_HEAD.md`).
- **Determinizm:** hech qanday tasodif yo'q — barcha kirishlar `sin`, 2 ning darajalari va oltin
  nisbat kasrlaridan quriladi; ikki yugurish bayt-baytga bir xil (`test_the_run_is_deterministic`).

## 1. Teorema va isbot

`p = 1 − d_p`, `q = 1 − d_q` (masofa har doim `[0, 1/2]` da). Klassik ta'rif:

```
KL(p‖q) = p·log(p/q) + (1−p)·log((1−p)/(1−q))
```

`p = 1−d_p` ni qo'yamiz: `log(p/q) = log((1−d_p)/(1−d_q)) = log1p(−d_p) − log1p(−d_q)`, va
`1−p = d_p` bo'lgani uchun ikkinchi had `d_p·(log d_p − log d_q)`. Ikkala hadni yig'sak — bu
yuqoridagi ifoda. `p ≤ 1/2` holatda ham hadlar **aynan shu ikki ko'rinishda** chiqadi (faqat
o'rinlari almashadi), shuning uchun ifoda tomonga bog'liq emas. ∎

**Nega bu muhim.** `p, q → 1` da `p·log(p/q)` ikkita deyarli teng logarifmning ayirmasi; 32-bit
arifmetikada ularning har biri `1e-7` atrofida bo'lib, ayirma butun ma'nosini yo'qotadi. Masofa
formasida esa `log1p(−d)` to'g'ridan-to'g'ri kichik `d` dan hisoblanadi va ayirish umuman yo'q.

## 2. Qayta yozish jadvali

| ifoda | qiymat koordinatasida | masofa koordinatasida |
|---|---|---|
| `1 − p` | ayirish (katastrofik) | `d` — **bayroqni almashtirish**, aniq |
| `−log p` | `log(1−d)` yo'qoladi | `−log1p(−d)` |
| `logit p` | `log(p/(1−p))` → `inf` | `log1p(−d) − log(d)` |
| `p/(1−p)` | `p/(1−p)` → `inf` | `(1−d)/d` |
| `p ∪ q` | `p+q−pq` | `1 − (1−p)(1−q) = 1 − d_p·d_q` (ikkalasi ham 1 ga yaqin bo'lsa) |
| `KL(p‖q)` | `p log(p/q) + (1−p) log((1−p)/(1−q))` | `d_p log(d_p/d_q) + (1−d_p) log1p(...) − ...` |

## 3. O'lchov: 10 struktura, bir xil sharoit

Har bir katak: **median nisbiy xato (10 % dan oshgan qatorlar ulushi)**. Saqlash ham, arifmetika
ham 32-bit (oxirgi ustun — `float64` ma'lumotnomasi). `f64` — qiymat-birinchi forma, 64-bit.

| struktura / vazifa | f32+f | posit32+f | bztd32+f | **bztd32+d** | f64+f |
|---|---|---|---|---|---|
| KL, p,q → 1 (`1−2^-k`, k=16..40) | 1.0e+00 (68%) | 1.0e+00 (68%) | 1.0e+00 (68%) | **2.5e-06 (0%)** | 2.7e-08 (0%) |
| KL, p,q → 0 (`2^-k`) | 2.6e+00 (68%) | 2.6e+00 (68%) | 2.6e+00 (68%) | **2.5e-06 (0%)** | 8.8e-15 (0%) |
| `−log p`, p → 1 | 1.0e+00 (64%) | 1.0e+00 (64%) | 1.0e+00 (64%) | **2.7e-08 (0%)** | 4.1e-10 (0%) |
| `logit p`, p → 1 | inf | inf | inf | **2.5e-08 (0%)** | 2.6e-11 (0%) |
| `p/(1−p)`, p → 1 | inf | inf | inf | **2.5e-08 (0%)** | 4.1e-10 (0%) |
| KL, o'rta oraliq (nazorat) | 6.8e-05 (0%) | 6.5e-05 (0%) | 6.5e-05 (0%) | **4.1e-05 (0%)** | 9.4e-14 (0%) |
| softmax qatori (64) | 5.7e-05 (0%) | 3.3e-05 (0%) | 3.3e-05 (0%) | **3.3e-05 (0%)** | 0.0e+00 (0%) |
| 8×64 KV matritsa | 3.6e-05 (0%) | 3.3e-05 (0%) | 3.3e-05 (0%) | **3.3e-05 (0%)** | 0.0e+00 (0%) |
| 4096 uzunlikdagi ketma-ketlik | 1.3e-07 (0%) | 1.3e-07 (0%) | 1.3e-07 (0%) | **3.2e-08 (0%)** | 2.0e-16 (0%) |
| `p∪q`, p,q → 1 | 0.0e+00 (0%) | 0.0e+00 (0%) | 0.0e+00 (0%) | **0.0e+00 (0%)** | 0.0e+00 (0%) |

**O'qish qoidasi.** `bztd32+f` ustuni `f32+f` bilan bir xil — bu **tasodif emas, dalil**: faqat
saqlashni o'zgartirish hech narsa bermaydi, chunki `1−d` ni baribir qiymat sifatida
materiallashtirishga to'g'ri keladi va u 32 bitda yo'qoladi. Formulani ham almashtirganda natija
5–8 tartib yaxshilanadi.

## 4. Qayerda ortdamiz, qayerda ortda qolamiz

**Oldinda:**
- `KL` (ikki tomonda ham: `p→1` va `p→0`), `−log p` — 5.6–8 tartib, 0 % qulash.
- `logit`, `odds` — `inf` o'rniga chekli javob.
- `sequence` — 4× aniqroq (3.2e-8 vs 1.25e-7).

**Teng:**
- `softmax` qatori, `KV` matritsa — farq yo'q (u yerda `p` katta, masofa 0.5 ga yaqin).
- `kl_mid` — biz 1.7× yaxshiroq (4.1e-5 vs 6.8e-5), lekin ikkalasi ham arifmetika chegarasida.

**Ortda:**
- `logit`/`odds` da qiymat hali ifodalanadigan oraliqda (`k ≤ 20`) qiymat-birinchi forma 2–4×
  aniqroq: bitta log ikki logdan yaxshi. Bu **haqiqiy narx**, yashirmaymiz.
- `f64` hali ham eng aniq — 64 bitda muammo yo'q (u faqat `u < 2^-53` da boshlanadi).

## 5. Determinizm

- Tasodif yo'q: kirishlar `2^-k`, `sin(0.37·i)`, oltin nisbat kasrlari, `softmax` — hammasi aniq
  formulalar.
- `test_no_randomness_in_the_arithmetic` modulda RNG ishlatilmasligini tekshiradi;
  `test_the_run_is_deterministic` ikki qurishning bayt-baytga bir xilligini tekshiradi.
- Natija `results/arithmetic.json` da qulflanadi, testlar unga tayanadi.

## 6. Qayta chiqarish

```bash
python3 -m experiments.bztd_arithmetic.run      # ~40 s
python3 -m pytest experiments/bztd_arithmetic -q  # 9 test
```
