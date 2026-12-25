# The two-sided allocator (WP-8): exact, measured, and honest about its resolution

**Xudoyberdiyev Bekzodjon Xamroqul o'g'li · 24 December 2026 · v0.14**

## 0. O'zbekcha xulosa

- **Masala:** WP-4 da bir tomonlama allokator yutqazdi (uniform 6 bitdan 1.19e-3 yomon). Endi
  ikki tomonlama masala **aniq yechildi** (DP, 24 guruh × 3 sath) va **o'lchandi**.
- **Asosiy natija:** 132 bitda tanlab taqsimlash (4.08–4.28e-3 KL) bir xil byudjetdagi uniform
  taqsimotdan (interpolyatsiya, 6.02e-3) **1.41–1.48× yaxshi**; uniform 5 bit (120) esa
  **1.12e-2** — byudjet qarori taqsimot qaroridan **kattaroq**.
- **Halol mag'lubiyat:** DP model bo'yicha eng yaxshi reja edi (4.195e-3), lekin o'lchovda oddiy
  "arzonini tushir" rejasidan **4.4% yomon** chiqdi (4.264e-3 vs 4.077e-3). Sabab: rejalar
  orasidagi farq (0.5%) model xatosidan (1.6–3.5%) **kichik** — bu masala **tekis**.
- **Yangi miqdoriy natija:** birinchi tartibli model **siyrak** rejalarda 1.6–3.5% aniqlikda,
  **zich** rejalarda (24 guruh birdan) 7.4–11.5% — κ shu yerda ko'rinadi.

## 1. Masala

24 guruh (12 qatlam × {k, v}), har biri 6 bitda. Byudjetni 132 bitga tushirish kerak
(uniform 6 = 144). Qaysi guruhlar bit beradi?

WP-4 o'lchadi: `KL(b)` har bir guruhda **qavariq** — 6 dan 5 ga tushirish narxi 6 dan 7 ga
ko'tarish foydasidan median **4.41×** katta (24/24 guruh). Shuning uchun bir tomonlama qoida
bilan ikki tomonlama harakatni baholab bo'lmaydi, va WP-4 ning allokatori yutqazdi.

## 2. Aniq yechim va yopiq formula

    minimise   sum_g KL_g(b_g)
    subject to sum_g b_g <= B,   b_g in {5, 6, 7}

`KL_g` qavariq bo'lgani uchun masala **separabel qavariq**; 24×3 o'lchamda uni DP bilan
**aniq** yechish bir zumda bo'ladi (`margins.dp_allocate`), va u brute-force bilan
solishtirilib tekshirilgan (`test_dp_matches_brute_force`).

Uzluksiz bo'shashishning yopiq formasi: `KL_g(b) ≈ A_g·2^(-γ_g·b)` bo'lsa, Lagranj sharti

    γ_g·A_g·2^(-γ_g·b_g) = λ      =>      b_g = (log₂(γ_g·A_g) − log₂λ) / γ_g

ya'ni **marjinal zarar tenglashtiriladi** (water-filling). `A_g, γ_g` ikki o'lchangan marjindan
fit qilinadi: `cost = A(1 − 2^-γ)`, `gain = cost/2^γ`. `margins.closed_form` shu formulani
yechadi va DP bilan **bir sath ichida** mos keladi (`test_closed_form_agrees_with_the_dp_within_one_level`).

**Nima yangi:** water-filling klassik (Huang–Schultheiss 1963; Shoham–Gersho 1988). Bu yerda
yangi — marjinallar **real modelda o'lchangan**, qoida **brute-force optimuga** qarshi
tekshirilgan, va **bashorat o'lchov bilan** solishtirilgan, shu jumladan mag'lubiyat ham.

## 3. O'lchov (GPT-2 124M, 512 token, bitta matn, 5 reja)

| reja | bit | bashorat | **o'lchov** | uniform-6 dan ortiqcha | xato |
|---|---|---|---|---|---|
| uniform 6 | 144 | 2.858e-03 | **3.2278e-03** | — | -11.5% |
| **dp** (13×5, 10×6, 1×7) | 132 | 4.195e-03 | **4.2637e-03** | +1.036e-03 | -1.6% |
| **waterfill** (12×5, 12×6) | 132 | 4.217e-03 | **4.0766e-03** | +8.489e-04 | +3.5% |
| **naive** (12×5, 12×6) | 132 | 4.385e-03 | **4.2796e-03** | +1.052e-03 | +2.5% |
| uniform 5 | 120 | 1.207e-02 | **1.1237e-02** | +8.009e-03 | +7.4% |

Marjinal xarajatlar: median **2.34e-04**, eng arzon va eng qimmat orasida
**66.3×** farq; bepul tushiriladigan guruh yo'q
(0 ta).

## 4. Uch natija

### 4.1 Tanlab taqsimlash bir xil byudjetda uniformdan ~1.4× yaxshi
132 bitda uniform o'lchanmagan (butun bitlar). 144 va 120 nuqtalar orasida log-chiziqli
interpolyatsiya: `3.228e-03·(1.124e-02/3.228e-03)^0.5 = **6.023e-03**`. Tanlab taqsimlash
**4.0766e-03–4.2796e-03**, ya'ni **1.41–1.48×** yaxshi.
Bu — *baholash*, o'lchov emas; o'lchov 144 va 120 da.

### 4.2 Reja tanlovi tekis: modelning aniqligi rejalar orasidagi farqdan katta
DP model bo'yicha eng yaxshi edi (4.195e-03 vs 4.217e-03, 0.5% farq), lekin
o'lchovda **yutqazdi** (4.2637e-03 vs 4.0766e-03, 4.4%). Uchala tanlab reja
**105.0%** ichida. Xulosa: bu byudjetda taqsimot masalasi
**tekis**; 5% dan kichik farqlar bo'yicha tartib da'vo qilib bo'lmaydi.

DP nima uchun yutqazdi? U eng katta **absolyut** foydani ko'rdi — `07v` ni 7 bitga ko'tardi
(foyda 2.63e-4) — va buni 13-guruhni tushirish bilan to'ladi. Yakka guruhda o'lchangan foyda
**qo'shma** holatda yetib kelmadi: 12 guruh tushirilgan fonida 07v ni ko'tarish kamroq beradi.
Bu — κ ning reja darajasidagi ko'rinishi.

### 4.3 Birinchi tartibli model siyrak rejalarda yaxshi, zich rejalarda emas
| reja turi | xato |
|---|---|
| siyrak (12–14 guruh bir bit harakat) | **1.6%–3.5%** |
| zich (24 guruh birdan) | **7.4%–11.5%** |

Ya'ni qo'shilmaslik **dozaga bog'liq**: WP-4 ning κ = 1.13 butun to'plam uchun; siyrak
o'zgarishlarda u deyarli yo'qoladi. Bu amaliy jihatdan muhim: allokator rejasini baholash uchun
qo'shish modeli **yetarli**, lekin faqat oz sonli guruhlar harakat qilganda.

## 5. Retsept (amaliyot uchun)

1. **Byudjetni tanlash** — eng katta qaror: 144 → 120 bit KL ni **3.5×** oshiradi,
   taqsimotni o'zgartirish esa 1.4× beradi. Avval byudjet, keyin taqsimot.
2. **Taqsimlash:** DP ni yurgiz (24×3 — bir zumda), lekin rejalar orasidagi 5% dan kichik
   farqlarni **da'vo qilma**; ularni o'lchov bilan tasdiqla.
3. **Kim to'laydi** muhimroq: eng arzon marjinali guruhlar (spread 66×);
   "eng muhimini saqla" qoidasi bu yerda 1.5% yomon — katta emas, lekin bepul emas.
4. WP-4 ning muvaffaqiyatsizligi takrorlanmasin: **ikki tomonlama harakatni bir tomonlama
   narx bilan baholamang**.

## 6. Chegara va prior art

- Bitta model (GPT-2 124M), bitta matn, 512 token, 3 sath (5/6/7), faqat guruh-darajali
  kvantlash. Ko'p model/matn — ochiq masala (SYNTHESIS §7.1).
- Water-filling, rate–distortion va bit-allocation klassik: Huang & Schultheiss (1963),
  Shoham & Gersho (1988), Cover & Thomas §10. Bu ish **yangi algoritm** da'vo qilmaydi; u
  o'lchangan marjinallar, aniq yechim va **aniqlik chegarasini** beradi.
- `docs/PRIOR_ART.md` §4 ga muvofiq: "bizning allokatorimiz" iborasi ishlatilmaydi.

## 7. Qayta chiqarish

```bash
python3 -m experiments.allocator.run     # ~40 s (toleranslar keshlanadi)
python3 -m pytest experiments/allocator -q   # 15 test
```
