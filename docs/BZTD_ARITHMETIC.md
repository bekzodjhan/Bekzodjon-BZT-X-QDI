# Distance arithmetic (WP-11): the formulas that survive the boundary

**Xudoyberdiyev Bekzodjon Xamroqul o'g'li · 24 December 2026 · v0.17**

## 0. O'zbekcha xulosa

1. **Teorema.** Bernulli KL faqat masofalarga bog'liq:

   `KL(p ‖ q) = d_p·log(d_p/d_q) + (1 − d_p)·log((1 − d_p)/(1 − d_q))`, `d_p = min(p, 1−p)`.

   O'ng tomonda `p` ham, `q` ham yo'q: `KL(p‖q) = KL(1−p‖1−q)`.
2. **Bitta logarifmli logit.** `logit f = log((1−d)/d)` — avvalgi ikki logli shakl
   (`log1p(−d) − log(d)`) 2–4× aniqroq raqibga ega edi; endi u yo'q (`test_one_log_is_not_worse_than_two`).
3. **Aniq o'rta nuqta.** JS uchun `d_m = (d_p + d_q)/2` — **ayirishsiz**, bir tomon bo'lsa aniq.
4. **O'lchov (14 vazifa, 32-bit saqlash + 32-bit arifmetika).** Chegara vazifalarida
   qiymat-birinchi yo'l qatorlarning **64–72 %** ida butunlay qulaydi; masofa yo'li **0 %** va
   `2·10^-11 … 2·10^-5` aniqlik beradi. `logit`/`odds` da qiymat-birinchi yo'l `inf` qaytaradi.
5. **Softmax loss, margin 120 gacha:** 32-bitli qiymat-birinchi variantlar marginlarning **19 %**
   ini yo'qotadi, `bztd32+d` — **0 %**.
6. **64 bit:** `float64` `1−2^-k` ni faqat `k ≤ 53` gacha saqlaydi; undan keyin faqat masofa
   qoladi — `f64+f` 20 % qatorda qulaydi, `bztd64+d` **0 %**.
7. **Muhim halol nuqta:** `bztd32+f` ustuni `f32+f` bilan **aynan bir xil** — saqlash yolg'iz
   yordam bermaydi, **juftlik** (saqlash + formula) beradi.
8. **Determinizm:** tasodif yo'q; kirishlar `2^-k`, `sin`, oltin nisbat kasrlari; haqiqat 60 xonali
   `Decimal`/`Fraction` da.

## 1. Protokol: haqiqat — aniq masofa, qiymat emas

Vazifa `p` dan emas, **aniq ratsional masofadan** quriladi. Sabab: `p = 1 − 2^-60` ni `float64` da
yozib bo'lmaydi — demak `p` dan boshlangan vazifa o'lchamoqchi bo'lgan rejimni **ifodalay olmaydi**.
Shu bilan birga ikkala variantga **bir xil ma'lumot** beriladi:

| variant | saqlaydi | formula |
|---|---|---|
| `f32+f`, `posit32+f`, `f64+f` | qiymat `p` | qiymat formasi |
| `f32+d`, `posit32+d`, `f64+d` | qiymat `p`, keyin `d = min(p, 1−p)` | masofa formasi |
| `bztd32+f` | masofa `d` | qiymat formasi |
| **`bztd32+d`** | **masofa `d`** | **masofa formasi** |

Arifmetika saqlash kengligida bajariladi (32-bit → `float32`, 64-bit → `float64`).

## 2. Formulalar

```
1 − f            = d                                   (bayroqni almashtirish, aniq)
−log f           = −log1p(−d)          (f = 1−d)       (f = d bo'lsa: −log d)
logit f          = log((1−d)/d)                        (bitta log)
f/(1−f)          = (1−d)/d
f ∪ g            = 1 − d_f·d_g                         (ikkalasi ham 1 ga yaqin)
H(f, g)          = −[(1−d_f)·log1p(−d_g) + d_f·log(d_g)]
KL(f‖g)          = d_f·log(d_f/d_g) + (1−d_f)·[log1p(−d_f) − log1p(−d_g)]
JS(f, g)         = ½KL(f‖m) + ½KL(g‖m),   d_m = (d_f + d_g)/2
```

**Isbot (KL).** `p = 1−d_p` ni klassik ta'rifga qo'yamiz:
`p log(p/q) = (1−d_p)[log1p(−d_p) − log1p(−d_q)]` va `(1−p) log((1−p)/(1−q)) = d_p[log d_p − log d_q]`.
`p ≤ ½` holatda ham aynan shu ikki had chiqadi (o'rinlari almashadi), shuning uchun ifoda tomonga
bog'liq emas. ∎

## 3. O'lchov: 14 vazifa, bir xil sharoit

Katak: **median nisbiy xato (10 % dan oshgan qatorlar ulushi)**. 32-bit saqlash + 32-bit arifmetika;
oxirgi ustun — `float64` ma'lumotnomasi.

| vazifa | f32+f | posit32+f | bztd32+f | **bztd32+d** | f64+f |
|---|---|---|---|---|---|
| KL, `p,q → 1` (`d = 2^-k`, k=16..40) | 1.0e+00 (68%) | 1.0e+00 (68%) | 1.0e+00 (68%) | **2.5e-06 (0%)** | 8.8e-15 (0%) |
| KL, `p,q → 0` | 2.6e+00 (68%) | 2.6e+00 (68%) | 2.6e+00 (68%) | **2.5e-06 (0%)** | 8.8e-15 (0%) |
| cross-entropy, `p,q → 1` | 1.0e+00 (68%) | 1.0e+00 (68%) | 1.0e+00 (68%) | **2.1e-08 (0%)** | 0 (0%) |
| Jensen-Shannon, `p,q → 1` | 1.0e+00 (72%) | 1.0e+00 (72%) | 1.0e+00 (72%) | **1.2e-05 (0%)** | 1.4e-14 (0%) |
| `−log p`, `p → 1` | 1.0e+00 (64%) | 1.0e+00 (64%) | 1.0e+00 (64%) | **2.9e-11 (0%)** | 0 (0%) |
| `logit p`, `p → 1` | inf (64%) | inf (64%) | inf (64%) | **1.9e-08 (0%)** | 0 (0%) |
| `p/(1−p)`, `p → 1` | inf (64%) | inf (64%) | inf (64%) | **7.3e-12 (0%)** | 0 (0%) |
| `log p` at margin 0..120 (softmax loss) | 0 (19%) | 0 (19%) | 0 (19%) | **0 (0%)** | 0 (3%) |
| KL, mid-range (control, both sides) | 8.7e-05 (0%) | 9.5e-05 (0%) | 9.5e-05 (0%) | **6.1e-05 (0%)** | 7.6e-14 (0%) |
| softmax row, 64 entries | 1.5e-06 (0%) | 1.7e-06 (0%) | 1.7e-06 (0%) | **1.7e-06 (0%)** | 0 (0%) |
| 8×64 KV matrix | 1.1e-06 (0%) | 8.1e-07 (0%) | 8.1e-07 (0%) | **8.1e-07 (0%)** | 0 (0%) |
| 4096-long drifting sequence | 1.3e-07 (0%) | 1.3e-07 (0%) | 1.3e-07 (0%) | **3.3e-08 (0%)** | 0 (0%) |
| `p ∪ q`, `p,q → 1` | 0 (0%) | 0 (0%) | 0 (0%) | **0 (0%)** | 0 (0%) |

**64 bit** (`kl64`, k = 20..60, `float64` arifmetikasi):

| variant | median | 10 % dan oshgan qatorlar |
|---|---|---|
| `f64+f` | 9.6e-15 | **20%** |
| `posit64+f` | 9.6e-15 | 20% |
| `bztd64+f` | 9.6e-15 | 20% |
| **`bztd64+d`** | 9.6e-15 | **0%** |

## 4. Qayerda ortdamiz, qayerda ortda qolamiz

**Oldinda (0 % qulash, 5–11 tartib aniqlik):** KL (ikki tomonda ham), cross-entropy,
Jensen-Shannon, `−log p`, `logit`, `odds`, softmax loss (margin 120), 64-bit KL.

**Teng:** softmax qatori, 8×64 KV matritsa, `p ∪ q`, o'rta oraliqdagi KL (biz 1.4× yaxshi).

**Ortda:** hech qayerda 10 % dan ortiq farq yo'q; o'rta oraliqda `f64` baribir eng aniq
(`1e-14`), lekin u `k > 53` da qulaydi va biz u yerda ishlayveramiz.

## 5. Determinizm va takrorlash

```bash
python3 -m experiments.bztd_arithmetic.run        # 14 vazifa
python3 -m pytest experiments/bztd_arithmetic -q  # 13 test
```

Testlar: teorema, bir logli logit, aniq o'rta nuqta, chegara yutilishi, "saqlash yolg'iz
yordam bermaydi", softmax margin, 64-bit ajralishi, RNG yo'qligi, ikki yugurish bir xilligi.
