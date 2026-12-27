# BZT-X-QDI — the state of the theory (synthesis after WP-1 … WP-7)

**Xudoyberdiyev Bekzodjon Xamroqul o'g'li · 24 December 2026 · v0.13**

## 0. O'zbekcha xulosa

- **183 test** (179 o'tdi, 4 model fayllari yo'qligi uchun skip), `bztqdi/` bo'yicha **86% qamrov**,
  Z3 isboti `PROOF OK`, 16 manba URL bilan tekshirilgan.
- **Etti da'vo** o'lchov bilan turadi; **besh da'vo rad etildi yoki tuzatildi** (quyida §4).
- **Eng muhim natija:** bit qonuni (median xato **0.0007 bit**), metrika teskariligi
  (e'lon qilingan chegara KL tartibini teskari beradi), allokator yo'qotishining bashorati
  (**1.477e-3** vs o'lchangan **1.191e-3**) va masshtabsiz break-even (**0.256651 MB/s**).
- **Eng muhim halollik:** ishning katta qismi **yangi emas** — 16 manbadan 10 tasi KNOWN,
  6 tasi qisman yangi, **0 tasi butunlay yangi**. Bu hujjatda yozilgan, yashirilmagan.
- **Chuqur tahlil ikkita haqiqiy kod xatosini topdi** (bu safar): `container` noto'g'ri backend
  uchun `KeyError` berardi, va `encode_best` **512 dan qisqa kanalni umuman kodlay olmasdi**
  (har qanday τ da "no configuration meets the tolerance"). Ikkalasi ham tuzatildi va test bilan
  qulflandi.

## 1. Da'volar bir sahifada

1. **Bit qonuni.** `bits(B,τ) = 6 + max(2, ⌈log₂(M(B)/(τ·S))⌉ − 2) + 128/B`, bu yerda
   `M(B) = max_i d_i·rng_b(i)`. 261 qatorda hull median xatosi **0.0007 bit**,
   p90 0.0041, maks 1.00005; flat modeli
   **aynan 0.0** (lekin u qonun emas — §4.1).
2. **Indekssiz random access.** Baza qatlamida blok manzili arifmetik; narx
   **+0.134%** bit, 36/36 holatda optimal blok bir qadam ichida.
3. **Metrika teskariligi.** 73 728 qatorda KL ni `E = max_i |e_i|` boshqaradi
   (spearman **0.748** int8, **0.374** flat), e'lon
   qilingan chegara esa teskari tartib beradi: int8 **3.10×**
   "xavfsizroq" ko'rinadi, KL da esa **3.03×** yomonroq (worst KL int8 **2.348e-3**, flat **7.757e-4**).
4. **Ikki tomonlama narx.** 24/24 guruhda `cost(6→5) > gain(6→7)`, median
   **4.41×**; allokator yo'qotishi oldindan bashorat qilindi:
   **1.477e-03** vs **1.191e-03**.
5. **Qatlamlar kuchaytiradi.** `Σ_g KL_g(6) / KL_all(6) = 0.886`,
   ya'ni κ = **1.13** — lekin bu ikkinchi darajali effekt.
6. **Masshtabsiz break-even.** **0.256651 MB/s** (pin 0.256651),
   uch mijoz o'lchamida bir xil, dollar tejash $0.58 → $579.84.
7. **Ikki tomonlama taqsimlash o'lchandi.** 132 bitda uchta tanlab reja **4.077e-03–4.280e-03** KL beradi
   (uniform 6 = 3.228e-03, uniform 5 = 1.124e-02); rejalar orasidagi farq 5% dan kichik,
   ya'ni **tanlov tekis**, byudjet esa keskin. Batafsil: `docs/ALLOCATOR.md`.
8. **Mashinada tekshirilgan chegara.** Z3 `unsat` (sat/unknown = muvaffaqiyatsizlik);
   `n` butunligi gipotezasi qarshi misol bilan asoslandi.

## 2. Da'vo daftari (har bir satr tekshiriladigan)

| # | Da'vo | Dalil | Test | Holat | Chegara |
|---|---|---|---|---|---|
| 1 | bit qonuni, 0.0007 bit | `bit_law/results/summary.json` | `test_bit_law` (4) | **o'lchandi** | 6 obyekt, τ ∈ {1e-2,1e-3,1e-4}, B ∈ 6 qiymat |
| 2 | indekssiz blok | `random_access/results` | `test_random_access` (7) + `test_index_contract` (6) | **o'lchandi** | +0.134% bit; rezidual qatlami hali ~2 B/blok |
| 3 | E boshqaradi, chegara teskari | `attention_metric/results/metric.json` | `test_metric` (7) | **o'lchandi** | GPT-2, 512 token, bitta matn |
| 4 | qavariqlik 24/24 | `additivity/results/per_group.json` | `test_additivity` (5) | **o'lchandi** | 5–7 bit oralig'i |
| 5 | bashorat 19% aniqlikda | o'sha fayl | o'sha | **o'lchandi** | birinchi tartibli yaqinlashuv |
| 6 | break-even 0.256651 | `breakeven/results/breakeven.json` | `test_breakeven` (5) | **qayta chiqarildi** | bir kodlash, ro'yxat narxlari |
| 8 | ikki tomonlama taqsimlash | `allocator/results/allocator.json` | `test_measured` (8) | **o'lchandi** | GPT-2, 1 matn, 3 sath; rejalar orasidagi farq model xatosidan kichik |
| 7 | yaxlitlash chegarasi | `proofs/round_bound.py` | `test_formal` (6) | **isbotlandi (Z3)** | `header_slack` aniq ifoda, lekin float32 semantikasi bo'yicha mashina isboti yo'q |
| 9 | sarlavha aniqligi | `header/results/census.json` | `test_census` (9) | **o'lchandi** | float32 semantikasi isbotsiz (PROOF GAP ochiq) |
| 10 | BZT-D 32/16 bitda chempion | `head_to_head/results/head_to_head.json` | `test_head_to_head` (12) | **o'lchandi** | `[0,1]` domeni; 64-bit faqat aniq ratsionallarda ajraladi |
| 11 | masofa arifmetikasi (KL teoremasi) | `bztd_arithmetic/results/arithmetic.json` | `test_arithmetic` (13) | **isbotlandi + o'lchandi** | 32-bit arifmetika; 14 vazifa; bitta logli logit narxni yopadi |

> **Bit hisobi (WP-24 dan keyin):** barcha jadvallarda "b bit" — **mantissa** byudjeti;
> to'liq kenglik `b + 1` (belgi) `+ 0.25` (amortizatsiyalangan masshtab). Haqiqiy to'liq
> kenglikdagi jadval: `docs/BYTE_TABLE.md`.

| 12 | Bekzodjon chegarasi: `KL = Σδ²/(2p)` | `kv_bound/results/kv_bound.json` | `test_kv_bound` (7) | **isbotlandi + o'lchandi** | yetakchi had klassik χ²; bit hisobi teng emas |
| 13 | bitlar chegaradan: dum oladi, bosh emas | `bound_alloc/results/bound_alloc.json` | `test_bound_alloc` (9) | **o'lchandi** | KIVI/KVQuant prior art; chegaraning absolyut qiymati bo'sh |
| 14 | yopiq sikl: nisbiy saqlash 8 bitda 33×; span qoidasi | `closed_loop/results/{closed_loop,spans}.json` | `test_closed_loop` (7) | **o'lchandi** | kanal taqsimoti no-op (0.68 bit oraliq) |
| 15 | span qoidasi bashoratchi sifatida | `span_rule/results/span_rule.json` | `test_span_rule` (6) | **qisman tasdiqlandi** | zarur, yetarli emas: kalitlarda joy bor, foyda yo'q |
| 16 | past byudjet: 4 bitda taqsimot yutadi | `low_budget/results/low_budget.json` | `test_low_budget` (7) | **o'lchandi** | bitta model/matn; 4 bitda loss shovqini |
| 17 | kalibrlash mustahkamligi: o'tadi | `calib_robust/results/calib_robust.json` | `test_calib_robust` (5) | **o'lchandi** | ikki matn bir kitobdan; loss durang |
| 18 | tub chegara + chegara xaritasi: 2 bitda perplexity ×1.00 (2 matnda); matnlararo yutuq faqat 4 bitda | `three_bits/results/*.json` | `test_three_bits` (6) + `test_verify_alice` (4) + `test_boundary` (3) | **o'lchandi va tuzatildi** | WP-17 ning matnlararo da'vosi **pasaytirildi** |
| 19 | marja og'irligi: kanal taqsimoti **rad etildi** | `margin_weight/results/margin_weight.json` | `test_margin_weight` (4) | **rad etildi (o'lchandi)** | uch og'irlik sinandi; kanal — tutqich emas |
| 20 | **token taqsimoti: 4 bitda yutadi** (2.4× va 1.1× kam almashinuv) | `token_alloc/results/*.json` | `test_token_alloc` (6) | **yutdi (o'lchandi)** | probe-pass shu ketma-ketlikda; sink bashorati **rad etildi** |
| 21 | taqsimot **oynasi**: yutuq faqat 4 bitda (6 va 3 da yutqazadi) | `floor_sweep`, `spread_cap` | `test_alloc_window` (5) | **o'lchandi** | cap 6 bitni qutqarmadi |
| 22 | span darvozasi: **o'chmaydi** (eng tor qatlam 3.8 bit) | `span_gate/results/span_gate.json` | `test_span_gate` (4) | **rad etildi (o'lchandi)** | span harakatni darvozalaydi, foydani emas |
| 23 | bayt jadvali: `token` 5.25 bit (33 % fp16) int8 dan yaxshiroq | `byte_table/results/byte_table.json` | `test_byte_table` (10) | **chegara** | bit hisobi tuzatildi: **b = mantissa, to'liq = b + 1**; fayl narxi **b + 7** (eksponenta), u yerda int8 yutadi |
| 24 | haqiqiy fayl: **hisob yutug'i yo'qoldi** (8.125 bitda int8 bilan teng) | `packed_format/results/*.json` | `test_packed_format` (6) | **rad etildi (o'lchandi)** | eksponent ham ma'lumot; WP-24 sarlavhasi bekor |

## 3. Da'volar bir-biriga qanday tayanadi

```
        format (twolayer, flat)
              │
   ┌──────────┼─────────────┐
   │          │             │
bit qonuni  chegara       random access
 (WP-2)     (WP-6, Z3)     (WP-1)
   │          │
   │      float32 sarlavha  ← PROOF GAP
   │
break-even (WP-5) ← tezlik o'lchovi (v0.12)
   │
   └── dollar qiymati

  KV kesh: E metriki (WP-3) ──► ikki tomonlama narx (WP-4) ──► allokator qarori
                     │
              κ = 1.13 (qatlam kuchaytirishi)

  prior art (WP-7) ──► qaysi da'vo aytilmaydi
```

## 4. Nima rad etildi va bu nima berdi

### 4.1 Flat uchun yopiq qonun — **RAD ETILDI**
Reja "flat ham yopiq formula bilan bashorat qilinadi" derdi. O'lchov: flat modeli 108 qatorda
**aynan 0** xato beradi, lekin u `count_b` (blokdagi qiymatlar soni) ga bog'liq, ya'ni u **qonun
emas, ta'rif**. Qonun faqat hull kodeki uchun yozildi. Bu halol rad etish.

### 4.2 `tol·span` chegarasi — **IKKI MARTA TUZATILDI (WP-9)**
Dastlab "float32 sarlavha tufayli `tol·span` buziladi, Voyager blokida 5058×" deb yozilgan edi.
WP-9 sanoqi buni **bayonot xatosi** ekanini ko'rsatdi:

- **Birliklar:** `encode_channel(tol)` — absolyut; `tol·span` hech qachon shartnoma bo'lmagan.
  Voyager `VY`: yetkazilgan **2.71e-5** ≤ `tol = 1e-4` ✓; `tol·span = 5.36e-9` ✗ (1.9e4× farq).
- **Konstanta:** `max(|δlo|,|δhi|)` teorema emas; to'g'risi `|δlo| + |δ(hi−lo)|` — korpusda
  **10377** blokda (50%) kam ko'rsatadi,
  maksimal **2.72×**. Eski chegara o'lchovda hech qachon buzilmagan
  (`delivered/old ≤ 1.0000000001`) — tasodifan omon qolgan.

Yangi kontrakt: `flat.stated_bound` (aniq ifoda) va **absolyut** `bound_reachable`. Haqiqiy
chegaralar — 16-bit shift (8673 blok) va katta ofsetli sarlavha haddi
(1006 birlik) — ikkalasi ham **jimgina emas**, `stated_bound` da.
Batafsil: `docs/HEADER_PRECISION.md`.

### 4.2b BZT-D: ishora biti qobiq tomoni uchun — **YANGI, O'LCHANGAN**
`BZT-R32` chegara yaqinida yutadi, o'rtada posit32 ga yutqazadi (24.0 vs 26.6 bit). Sabab
strukturaviy emas, **bit taqsimoti**: posit32 ishora bitini `f ≥ 0` uchun behuda sarflaydi.
`BZT-D` o'sha bitni qobiq tomoniga beradi (`f ≤ 1/2 → +d`, `f > 1/2 → −d`) va magnituda maydonini
`d` ning to'liq poziti qiladi. Natijada 32 bitda: `u` **29.1** bit
(posit32 26.6, f32 22.6), eng yomon kanalda
**25.7** (posit32 14.6), qiymat xatosi
**8.6e-11** (posit32 8.7e-10). Aniq
ratsionallarda 64 bitda ham: `u` min **61** bit, f64/posit64 esa
0 ga qulaydi. Batafsil: `docs/HEAD_TO_HEAD.md`. Chegara: faqat `[0,1]`.

### 4.2c Masofa arifmetikasi — **YANGI TEOREMA + O'LCHOV**
Bernulli KL faqat masofalarga bog'liq:

```
KL(p||q) = d_p*log(d_p/d_q) + (1-d_p)*log((1-d_p)/(1-d_q))
```

Shu qayta yozishdan chiqqan formulalar: `logit f = log((1-d)/d)` (bitta log),
`JS` uchun `d_m = (d_p+d_q)/2` (ayirishsiz), cross-entropy
`H = -[(1-d_p)log1p(-d_q) + d_p log(d_q)]`.

32-bit saqlash + 32-bit arifmetika, 14 vazifa, 60 xonali etalon:

| vazifa | qiymat-birinchi | **masofa-birinchi** |
|---|---|---|
| KL `p,q -> 1` | 1.0 (68% qulaydi) | 2.5e-06 (0 %) |
| cross-entropy | 1.0 (68%) | 2.1e-08 (0 %) |
| Jensen-Shannon | 1.0 (72%) | 1.2e-05 (0 %) |
| `logit` | inf (64%) | 1.9e-08 (0 %) |
| softmax loss (margin 0..120) | 19% qator qulaydi | **0 %** |
| 64-bit KL (k=20..60) | 20% qator qulaydi | **0 %** |

Muhim: `bztd32+f` ustuni `f32+f` bilan **aynan bir xil** — saqlash yolg'iz yordam bermaydi,
**juftlik** (saqlash + formula) beradi. Batafsil: `docs/BZTD_ARITHMETIC.md`.

### 4.2d Bekzodjon chegarasi — **TUZATILGAN TARTIB**
Eski da'vo "per-value chegara KV saqlashlarni teskari tartiblaydi" edi, sababsiz. Sabab topildi:
`Σδ_i = 0` tufayli chiziqli had yo'qoladi va

```
KL(p||q) = Σ_i δ_i²/(2p_i) + O(δ³),      KL ≤ Σ_i δ_i²/p_i  (|δ_i| ≤ p_i/2)
```

73 728 haqiqiy qator: chegara KL ni 0.1 % aniqlikda aytadi, qatorlarni 1.0000 bilan tartiblaydi va
beshta saqlashni aynan o'lchangan tartibda joylashtiradi (`bztd16 1.4e-07`
< `flat8 3.2e-05` < `int8 4.8e-05` <
`flat7 1.3e-04`). `int8` 22× qattiqroq chegara e'lon qiladi-yu, 1.5×
yomonroq KL beradi. Batafsil: `docs/BEKZODJON_BOUND.md`.

### 4.2e Byudjet chegaradan — **DUM OLADI**
`c_i = d_i²/(2p_i)`, `b_i = ½log₂c_i + const`. Bir xil 8 bitda: uniform `5.46e-1` → chegara
**`5.5e-03`** (99×); `amax` evristikasi (`head protect`) `5.46e-1` — **hech
narsa bermaydi**. Bosh element `5.5` bit, dum
`13.1` bit oladi. 12 bit chegara 16 bit uniform'dan 68× yaxshi.
Batafsil: `docs/BOUND_ALLOC.md`.

### 4.2f Yopiq sikl va **span qoidasi**
Bir xil 8 bitda nisbiy saqlash `amax` int8 dan **33×** kam qator-KL (`5.1e-06`
vs `1.7e-04`) va **0** top-1 almashinuvi. Kanal darajasidagi taqsimot esa
**no-op**: og'irliklar oraliq `0.68` bit → bitta bit qiymati;
qatorda esa `13.2` bit → 99× foyda. **Span qoidasi:** taqsimot faqat
og'irlik oraliq ~1 bitdan katta bo'lsa ishlaydi. Batafsil: `docs/CLOSED_LOOP.md`.

### 4.2g Span qoidasi — **ZARUR, YETARLI EMAS**
To'rt nishon: qator `13.2` bit oraliq → KL 99×; kalitlar
`3.96` bit → loss `-1.4e-04` (**yutqazdi**);
qiymatlar `7.65` bit → loss `+7.4e-05`,
top-1 `0.9980`; `c_fc` `2.38` bit →
`+1.8e-06`. Oraliq harakatni ochadi, foydani **kafolatlamaydi**.
Batafsil: `docs/SPAN_RULE.md`.

### 4.2h Past byudjet — **VALYUTA AJRALADI**
4 bitda: `amax` Δloss **+0.2732**, top-1 **0.7402**; `rel` Δloss `-0.0022`,
top-1 `0.9785`; `alloc` top-1 `0.9883`
(almashinuv 2.15 % → 1.17 %). 6 bitda `alloc` Δloss `+0.0004` vs
`rel` `+0.0010`. 8 bitda farq yo'q (oraliq 3.96 bit).
Batafsil: `docs/LOW_BUDGET.md`.

### 4.2i Kalibrlash mustahkamligi — **FIT EMAS**
4 bit, kalibrlash 1-yarim, o'lchov **ushlab turilgan 2-yarim**:
`alloc` `0.9961` vs `rel`
`0.9766`. Matnlararo:
ALICE_LONG → ALICE `0.9759` vs
`0.9744`; teskari
`0.9922` vs
`0.9766`. Loss — durang.
Batafsil: `docs/CALIB_ROBUST.md`.

### 4.2j Tub chegara — **PERPLEXITY KO'R**
2 bit: `amax` ppl **×107**, `rel` **×1.00**
(23.47 vs 23.52) lekin top-1 `0.9355`; `alloc`
`0.9434`. 3 bit: `amax` ×6.16,
`rel` ×1.00. Perplexity taqsimotni, top-1 qarorni o'lchaydi —
ikkalasi ham kerak. Batafsil: `docs/THREE_BITS.md`.

### 4.2k Marja og'irligi — **KANAL TAQSIMOTI YOPILDI**
`w_c = Σ(Δq_c/m)²`, oraliq `23.8` bit: top-1
`0.9442` vs uniform `0.9744` (−3 punkt),
perplexity ×1.007. Uch og'irlik (Fisher, `Var_p(q)`, marja) —
kanal darajasida hech biri uniform'dan ishonchli yaxshi emas. Tutqich: **valyuta** va **qator
darajasi**. Batafsil: `docs/MARGIN_WEIGHT.md`.

### 4.2l Token taqsimoti — **BIRINCHI YUTGAN ALGORITM**
`w_t = Σ p(1−p)s²`, `b_t = ½log₂w_t + c`, probe-pass shu ketma-ketlikda. 4 bit:
ALICE `0.9894` vs rel `0.9744`
(2.56 % → 1.06 %); ALICE_LONG `0.9805` vs
`0.9785`. Perplexity ×1.000. 2 bitda yutqazadi.
Sink bashorati **rad etildi** (sink eng ko'p bit oladi). Batafsil: `docs/TOKEN_ALLOC.md`.

### 4.2m Taqsimot **oynasi** — 4 bit
Pol 2: 6 bit `0.9925` (rel `0.9955`),
**4 bit `0.9894` (rel `0.9744`)**,
3 bit `0.9578` (rel `0.9653`).
Cap 1/2 4 bitda yutuqni saqlaydi, 6 bitni **qutqarmaydi**. Amaliy qoida: 4 bitda token taqsimoti,
aks holda uniform nisbiy. Batafsil: `docs/ALLOC_WINDOW.md`.

### 4.2n Bayt jadvali — **chegara, mahsulot emas**
Model hisobida `token` 5.25 bit/element = `0.656` bayt (fp16 ning 32.8 % i), top-1 `0.9894` —
int8 ning 8.02 bitdagi `0.9849` dan yaxshiroq; 8.25 bitda `rel` `0.9940` vs int8 `0.9849`.
4.25 bitda taqsimot yutqazadi — oyna 5.25 da.
**Faylda esa bu o'lchamlar yo'q:** eksponenta to'langanda `rel` `b + 7` bit turadi
(4-bitli 10.25, 8-bitli 14.25) va int8 dan qimmat; top-1 ham past. Batafsil:
`docs/BYTE_TABLE.md`.

### 4.2o Haqiqiy fayl — **WP-24 BEKOR QILINDI**
Blok-floating point 5.5 bitda `×313`; mikro-float
8.125 bitda `0.9834` (= int8 `0.9849`),
6.125 bitda `0.7089` (int8 6 bitdan **yomon**), sifat yutug'i esa
10.125 bit. **Eksponent — ma'lumot.** Batafsil: `docs/PACKED_FORMAT.md`.

### 4.3 "Qatlamlar qo'shilmaydi, shuning uchun allokator yutqazdi" — **URG'U O'ZGARDI**
Qo'shilmaslik o'lchandi (κ = 1.13) va u **19% qoldiqni** tushuntiradi. Asosiy sabab —
**qavariqlik** (cost/gain = 4.41×). Reja noto'g'ri sababni birinchi o'ringa qo'ygan edi.

### 4.4 "Blokli suzuvchi nuqta / 6-bit KV — yangi" — **TO'XTATILDI**
zfp (2014), SZ3, posit (2017), KIVI, KVQuant, LLM.int8() — hammasi oldin qilingan.
`docs/PRIOR_ART.md` §4 sakkizta da'voni ro'yxatga oladi.

### 4.5 DP rejasi o'lchovda yutqazdi — **HALOL QAYD**
WP-8 da aniq optimizator (DP) model bo'yicha eng yaxshi rejani tanladi, lekin o'lchovda oddiy
"eng arzonini tushir" rejasidan **4.4% yomon** chiqdi. Sabab: rejalar orasidagi farq (0.5%)
birinchi tartibli model xatosidan (1.6–3.5%) kichik. Xulosa: bu masala **tekis**, va 5% dan
kichik farqlar bo'yicha tartib da'vo qilinmaydi.

### 4.6 Ikkita kod xatosi (chuqur tahlil topdi)
| xato | oqibat | tuzatish |
|---|---|---|
| `encode_object(backend="nope")` → `KeyError` | API shartnomasi buzuq (boshqa joyda `ValueError`) | aniq `ValueError`, test bilan |
| `encode_best` 512 dan qisqa kanalni kodlay olmasdi | 300 namunalik housekeeping kanali **har qanday τ da** rad etilardi; xabar "no configuration meets the tolerance" (chalg'ituvchi) | blok = kanal uzunligi; n = 1…511 o'lchandi, chegara bajariladi |

## 5. Sifat: testlar, qamrov, invariantlar

| ko'rsatkich | oldin | keyin |
|---|---|---|
| testlar | 170 | **183** (179 pass, 4 skip) |
| `bztqdi/` qamrovi | 81% | **86%** |
| `container.py` | 48% | **74%** |
| `blockindex.py` | 73% | **78%** |
| `flat.py` | 98% | 98% (eng yuqori) |

Invariantlar (CI da tekshiriladi): kodda **tasodifiylik yo'q**; `PROOF OK`; 16 manba shakli;
`docs ↔ data` mosligi (`experiments/synthesis/tests/test_consistency.py`).

Qolgan qamrov bo'shliqlari — CLI/bench yo'llari va `formats.py`/`stable.py` ning kamdan-kam
shoxlari; ular xato shartnomasi emas, shuning uchun hozircha ochiq qoldirilgan.

## 6. Eng kuchli besh e'tiroz va hozirgi javob

| e'tiroz | javob |
|---|---|
| "KV raqamlaringiz bitta model, bitta matn, 512 token" | To'g'ri. Da'volar **shartli**; `E` metrikasi va κ modeldan mustaqil, **konstantalar emas**. §7.1 da yopiladi. |
| "Bit qonuni — 261 qatorga fit" | Yo'q: konstantalar formatdan (6 bit pol, 128-bit sarlavha) chiqadi, model yopiq; qoldiq 0.0007 bit. Fit bo'lmagan yagona da'vo (flat) **rad etildi**. |
| "Yangiligi kam — zfp/SZ3/KIVI bor" | Qabul: 10/16 KNOWN. Hissa — **o'lchov, chegara va rad etishlar**, ixtiro emas. |
| "Break-even ro'yxat narxida" | Elastikliklar bir qatorda qayta narxlash imkonini beradi; bar **masshtabsiz**, ya'ni faqat narx darajasi muhim. |
| "float32 sarlavha tufayli chegarangiz chegara emas" | **Qisman ha.** WP-9 aniqladi: bizning *bayonot* ikki marta xato edi (birliklar va konstanta), kodek esa `stated_bound` ni bajaradi. 16-bit shift va katta ofset — haqiqiy chegaralar, ikkalasi ham e'lon qilingan. Float32 semantikasi bo'yicha mashina isboti hali yo'q. |

## 7. Ochiq masalalar (har biri qanday yopiladi)

1. **Ko'p model / ko'p matn:** 3 model × 3 matn → `γ = log₂(cost/gain)` 3…8 orasida qoladimi?
2. ~~Ikki tomonlama allokatorni yugurtirish~~ — **yopildi (WP-8)**: o'lchandi, `docs/ALLOCATOR.md`.
   Natija: reja tanlovi tekis (5% ichida), byudjet qarori ustun.
3. **Sarlavhani f64 ga o'tkazish:** `lo` ni f64 qilish (+4 B/blok) WP-2 ning flat qatorlarini
   o'zgartiradi — qonun konstantasi 80 → 112 bo'ladimi?
4. **Taper isbotini to'liq oilaga yoyish:** hozir `k ∈ 1..32`, `m ∈ {2,3,7,15,31}`.
5. **Gappa bilan float32 hadini yopish** (PROOF GAP) — endi ifoda aniq (`docs/HEADER_PRECISION.md`),
   faqat float32 semantikasi bo'yicha mashina isboti qoldi.
6. **zfp/SZ3 bilan teng *qator* xatosida taqqoslash** — metrika teskariligi kodeklar orasida
   ko'rinadimi?
7. **Qisqa kanallar:** tuzatishdan keyin container nisbati ular uchun ham saqlanadimi?
8. **Diqqat cho'kmalari (birinchi tokenlar):** `E` o'sha qatorlarda ham bashorat qiladimi?

## 8. Hammasini qayta chiqarish

```bash
pip install -r requirements.txt
python3 -m pytest experiments -q                      # 179 passed, 4 skipped (~35 s)
python3 -m proofs.round_bound                         # PROOF OK
python3 -m experiments.prior_art.check_sources        # 16 sources resolve
python3 -m experiments.bit_law.run                    # ~4 min
python3 -m experiments.breakeven.run                  # < 5 s
python3 -m experiments.additivity.run                 # ~18 min (resumes)
python3 -m experiments.attention_metric.run           # ~6 min
```

## 9. Qaror

**Nazariya shu holatda turibdi:** sakkizta da'vo o'lchov yoki isbot bilan, oltita da'vo rad etilgan
yoki tuzatilgan, oltita da'vo prior art bilan chegaralangan, sakkizta ochiq masala aniq
o'lchov bilan belgilangan. Bu — "tayyor nazariya" emas; bu **tekshiriladigan holat**, va
tekshirishning hamma yo'li bitta buyruq bilan ochiq.
