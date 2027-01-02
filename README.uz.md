# BZT-X QDI

> 📌 **Holat, isbotlar va strategiya (2026-12-27):** [o'zbekcha](https://github.com/bekzodjhan/Bekzodjon-Teoriyasi/blob/main/docs/HOLAT_UZ.md) · [English](https://github.com/bekzodjhan/Bekzodjon-Teoriyasi/blob/main/docs/STATUS_EN.md). Tajriba 2 (KV-kesh) rejada, hali o'tkazilmagan.

**Quantum · Deterministic · Intelligence** — sonli formatlar, siqish, AI xotirasi va
verifikatsiya uchun **o'lchovga asoslangan** muhandislik dasturi.

**Xudoyberdiyev Bekzodjon Xamroqul o'g'li** · MIT · **v0.30.0** · [english](README.md)

> *"When something is important enough, you do it even if the odds are not in your favor."*
> — Elon Musk, *60 Minutes*, 2012-yil 18-mart

Bu repo o'sha gap tufayli bor. Yarim tugatib qo'yilgan yo'nalish — **ehtimollik 1 ga yaqin
saqlanganda aslida nima bo'ladi** — endi tugatilgan, o'lchangan va test bilan qo'riqlangan.
Qoida bitta: **o'lchovsiz da'vo — gipoteza, va u gipoteza deb yoziladi.**

## O'lchangan ustunliklar

[`docs/ADVANTAGES.uz.md`](docs/ADVANTAGES.uz.md) ([english](docs/ADVANTAGES.en.md)) har bir
yo'nalishni formula va manba fayli bilan beradi.

Bu repodagi eng kuchli natija tezlik yoki aniqlik raqami emas. Eng kuchlisi — **o'nta da'vo holat
bilan yozilgan va ikkitasi joyida bekor qilingan** (`CLAIMS.md`), va buni
`scripts/check_retired_claims.py` majburiy qiladi. `C-Q03` va `C-Q04` mavjud bo'lmagan 5.25-bitli
yutuqni da'vo qilgan; ular bekor deb belgilangan va iqtibos qilib bo'lmaydi. Qolgan uchta repo
aynan shu intizomga tuzatilgan.

| yo'nalish | bizniki | xulosa |
|---|---|---|
| holati aniq yozilgan da'volar | 10 / 10 | yutuq |
| joyida bekor qilingan da'volar | 2 | yutuq — bekor qilishning o'zi dalil |
| int8 ~8.02 bit vs micro-float ~8.1 | `0.9834` vs `0.9849` | durang (paritet, yutuq emas) |
| ~6 bitdan pastda perpleksiya ko'rligi | ppl ~x1.0, top-1 `0.0468` | yutuq — metodologik natija |

## Haqiqiy fayl: hisob yutug'i implementatsiyada yo'qoldi (v0.30)

WP-24 ning bayt jadvali **buxgalteriya** edi — har bir elementga o'z eksponentasi bepul keladi deb hisoblangan. Haqiqiy formatda eksponent **saqlanadi** va **to'lanadi**.

| format | haqiqiy bit/element | fayl | perplexity | top-1 |
|---|---|---|---|---|
| int8 (`amax`, 8.02 bit) | 8.02 | — | ×1.001 | **0.9849** |
| BFP b=7, blok 16 | 8.50 | 6,492,096 B | ×0.999 | 0.9879 |
| BFP b=4, blok 16 | 5.50 | 6,492,096 B | **×313** | **0.0468** |
| mikro e=3 m=4 | 8.125 | 6,205,680 B | ×0.997 | **0.9834** |
| mikro e=2 m=3 | 6.125 | 4,678,128 B | ×1.263 | **0.7089** |
| mikro e=4 m=5 | 10.125 | 7,733,232 B | ×1.001 | 0.9894 |

1. **BFP past bitda o'ladi** — 5.5 bitda perplexity ×313.
2. **Mikro-float 8.125 bitda int8 bilan teng** (`0.9834` vs `0.9849`) — **yutuq yo'q**.
3. **8 bitdan pastda int8 dan tezroq qulaydi** (6.125 bitda `0.7089` vs int8 ning `0.9453`), sifat yutug'i esa **10.125 bit** — int8 dan qimmat.

> To'liq da'vo reyestri: [`CLAIMS.md`](CLAIMS.md).

**WP-24 ning sarlavhasi bekor qilinadi:** "5.25 bit (0.656 B) int8 dan yaxshiroq" — mantissa hisoblanib, eksponenta bepul berilgan edi. Eksponent to'langanda eng yaxshi holat — **int8 bilan tenglik**, pastda esa undan **yomon**. Valyuta **KL da** yutadi, **faylda** emas: eksponent ham ma'lumot.

To'liq hisobot: [docs/PACKED_FORMAT.md](docs/PACKED_FORMAT.md).

## Bayt jadvali va bitta tuzatish (v0.29)

Avval tuzatish, chunki u oldingi barcha raqamlarni qanday o'qishni o'zgartiradi: `store_relative_signed(x, b)` har oktavada `2^b` sath **va alohida belgi** beradi — ya'ni `b + 1` bit. WP-13…WP-23 dagi har bir "b bit" — **mantissa** byudjeti. Bu zarba haqiqiy to'liq kenglikda, masshtabni ham qo'shib qayta o'lchadi.

| format | bit/element | bayt | fp16 ga | perplexity | top-1 |
|---|---|---|---|---|---|
| `amax 8 total` | 8.02 | 1.003 | 50.2 % | 23.105 | ×1.001 | 0.9849 |
| `rel 8 total` | 8.25 | 1.031 | 51.6 % | 23.077 | ×1.000 | 0.9940 |
| `rel 5 total` | 5.25 | 0.656 | 32.8 % | 23.066 | ×1.000 | 0.9744 |
| `token 5 total` | 5.25 | 0.656 | 32.8 % | 23.068 | ×1.000 | 0.9894 |
| `rel 4 total` | 4.25 | 0.531 | 26.6 % | 23.193 | ×1.005 | 0.9653 |
| `token 4 total` | 4.25 | 0.531 | 26.6 % | 23.162 | ×1.004 | 0.9578 |

Uch natija:

1. **Valyuta teng bitda ham yutadi.** 8.25 bit nisbiy vs 8.02 bit int8: top-1 `0.9940` vs `0.9849` — **+0.9 punkt**, xotira bir xil. Tuzatilgan hisobda ham saqlanadi — asosiysi shu.
2. ~~**Mahsulot raqami.** `token` 5.25 bitda (`0.656` B, fp16 ning 32.8 % i) top-1 `0.9894` — int8 ning 8.02 bitdagi `0.9849` dan **yaxshiroq**, **35 % kam xotira** bilan.~~
   **bekor qilindi (C-Q03), superseded by v0.30:** 5.25 bit faqat mantissani sanaydi; eksponenta saqlansa, shu sifat ≥8.1 bitda; 8 bitdan pastda mikro-float int8 dan **yomon** (6.125 bitda `0.7089`).
3. ~~**"4 bit" yutug'i aslida 5.25 bit yutug'i.** 4.25 bitda taqsimot uniform'dan yutqazadi (`0.9578` vs `0.9653`). Oyna — 5.25 bit.~~
   **bekor qilindi (C-Q04):** oyna mantissa bitlarida edi; bu o'lchovda int8 dan yutadigan ≤5.25 bitli saqlanadigan format yo'q.

```
fp16     → 2.00 B, top-1 1.0000
rel 8    → 1.03 B (52 %), top-1 0.9940
token 5  → 0.66 B (33 %), top-1 0.9894
rel 4    → 0.53 B (27 %), top-1 0.9653
```

Baytlar **hisoblangan**, fayl hali yozilmagan — keyingi qadam shu. Perplexity 0.5 % dan ko'p qimirlamaydi. To'liq hisobot: [docs/BYTE_TABLE.md](docs/BYTE_TABLE.md).

## Taqsimot oynasi: **nuqta**, oraliq emas (v0.27)

WP-20 ning 4-bitli yutug'i ikki tomondan tekshirildi. Pol 2 bitda (ALICE, probe-then-store):

| bit | `rel` top-1 | `token` top-1 | farq |
|---|---|---|---|
| 6 | 0.9955 | 0.9925 | −0.30 |
| **4** | 0.9744 | **0.9894** | **+1.51** |
| 3 | 0.9653 | 0.9578 | −0.75 |

Tarqoqlikni cheklash (`b_t = clip(budget ± cap)`) 4-bitli yutuqni **saqlaydi** (cap 2 —
`0.9894`, cheklovsiz bilan bir xil), lekin 6 bitni **qutqarmaydi**:
cap 1 `0.9894`, cap 2 `0.9925` — uniform
`0.9955` dan past.

Uch chegara, uch sabab: 6 bitda uniform allaqachon 0.45 % almashinuvda — taqsimlash uchun narsa yo'q,
har qanday tarqoqlik esa qimmat. 4 bitda byudjet tor ham, keng ham — yagona ishlaydigan nuqta.
3 bit va undan pastda pol bog'lanadi.

Amaliy qoida:

```
if budget == 4:  token taqsimoti (b_t = clip(½log₂w_t + c, 2, 6))
else:            uniform nisbiy saqlash
```

Algoritm universal emas — u **4-bitli rejim**. Perplexity hech qayerda qimirlamaydi
(`×0.999…×1.006`). To'liq hisobot: [docs/ALLOC_WINDOW.md](docs/ALLOC_WINDOW.md).

**Span darvozasi (WP-23).** Tabiiy davo — faqat og'irliklari `span > 1 bit` bo'lgan qatlamlarda
taqsimlash edi. U **hech qachon ochilmaydi**: eng tor qatlam 3.8 bit, shuning
uchun 1–2 bitlik darvoza 12 qatlamning hammasida taqsimlaydi va natija `ungated` bilan bir xil.
6-bitli yutqaziq hamma joyda joy borligida ham saqlanadi — bu span **harakatni**, foyda yo'nalishini
emas, darvozalashini **uchinchi marta** tasdiqlaydi. Darvoza — yozib qo'yilgan boshi berk ko'cha.

## Token taqsimoti: **birinchi yutgan algoritm** (v0.26)

Uch kanal og'irligi yutqazdi. Chegara sababini aytadi: kanal — KL to'lanadigan obyekt emas, **massa**
to'lanadi. Keshda kalitning massasi — unga berilgan diqqat, demak taqsimot **token** bo'yicha:

```
w_t = Σ_rows p(1−p)·s²        (s = q·k_t/√d)
b_t = ½·log2(w_t) + const
```

Per-token bitlar matndan matnga **ko'chmaydi** (indekslar mos kelmaydi), shuning uchun protokol real
tizimdagidek: **bitta probe-pass** (prefill), keyin saqlash.

| ketma-ketlik | bit | `rel` top-1 | **`token` top-1** | almashinuv | perplexity |
|---|---|---|---|---|---|
| ALICE (663) | 4 | 0.9744 | **0.9894** | 2.56 % → **1.06 %** | ×1.000 |
| ALICE_LONG (512) | 4 | 0.9785 | **0.9805** | 2.15 % → **1.95 %** | ×0.997 |
| ALICE (663) | 2 | 0.9276 | 0.9110 | — | ×1.010 |

4 bitda **ikkala ketma-ketlikda ham yutadi** — ALICE da **2.4× kam** almashinuv, ALICE_LONG da 1.1×
kam — perplexity tegilmagan. 2 bitda yutqazadi: byudjet yupqa, `b_min = 1` ko'p tokenni och qoldiradi.

Bashorat qilgan mexanizm **noto'g'ri** chiqdi va yozib qo'yildi: sink **eng ko'p** bit oladi
(`7.6`), eng kam emas — ya'ni yutuq sinkni **boqishdan** keladi. Algoritm
qoladi, izoh tuzatiladi. Ehtimoliy o'qish: sinkning skori juda katta, uning **nisbiy** xatosi butun
qatorni buzadi; kichik og'irlikli tokenlar esa hech qachon argmax bo'lmaydi.
To'liq hisobot: [docs/TOKEN_ALLOC.md](docs/TOKEN_ALLOC.md).

## Marja og'irligi: hosil qilindi, harakat qildi, yutqazdi — mavzu yopildi (v0.25)

Top-1 ni KL emas, marja hal qiladi: `m = s_(1) − s_(2) = log(p_(1)/p_(2))`. Kanal xatosi marjani
`Δq_c·δ_c/√d` ga suradi, ag'darilish masshtabi `(Δq_c/m)²`, demak **hosil qilingan** og'irlik:

```
w_c = Σ_rows ( q_(1),c − q_(2),c )² / m_i²
```

4 bit, `ALICE_LONG` da kalibrlash, `ALICE` da o'lchov:

| saqlash | perplexity | baseline | top-1 |
|---|---|---|---|
| `rel` (uniform) | 23.066 | ×1.000 | **0.9744** |
| `var` (KL sezgirligi) | 23.062 | ×1.000 | 0.9759 |
| `margin` | 23.243 | ×1.007 | **0.9442** |

Marja og'irligining oraliq 23.8 bit — u **harakat qiladi**, lekin **noto'g'ri
tomonga**: top-1 uniform'dan 3.0 punkt yomon,
perplexity ham o'sadi. `var` esa **neytral**.

Kanal darajasida uchta og'irlik sinandi: Fisher taxmini (yutqazdi), KL dan hosil qilingani (neytral),
argmax marjasidan hosil qilingani (3 punktga yutqazdi). **Kanal darajasidagi taqsimot — tutqich
emas.** Tutqichlar: **valyuta** (nisbiy saqlash: qator-KL da 33×, 2 bitda perplexity ×1.00) va
**qator darajasidagi taqsimot** (99×, WP-13). Rad etishning foydasi shu: endi uchta o'lchangan
urinish va sabab bor.
To'liq hisobot: [docs/MARGIN_WEIGHT.md](docs/MARGIN_WEIGHT.md).

## Tub chegara: perplexity ko'r, top-1 ko'rmaydi (v0.24)

Sweep 4 bitdan pastga tushadi va perplexity ni yakuniy metrika sifatida qo'shadi.

| bit | saqlash | perplexity | baseline nisbatan | top-1 |
|---|---|---|---|---|
| 3 | amax | 144.87 | **×6.16** | 0.2461 |
| 3 | rel | 23.53 | **×1.00** | 0.9727 |
| 3 | alloc | 23.60 | **×1.00** | 0.9707 |
| 2 | amax | 2518.37 | **×107.06** | 0.0684 |
| 2 | rel | 23.47 | **×1.00** | 0.9355 |
| 2 | alloc | 23.53 | **×1.00** | 0.9434 |

Baseline perplexity `23.524`.

`amax` butunlay yiqiladi: 3 bitda ×6.16, 2 bitda
**×107** (2518 vs 23.5), top-1 `0.0684`
— model ishlamaydi. Nisbiy saqlash 2 bitda perplexityni **×1.00**
ushlab turadi (shovqin ichida), top-1 esa `0.9355` ga tushadi. Taqsimot
u yerda ham yutadi: `0.9434` vs `0.9355` —
6.5 % vs 5.7 % almashinuv (12 % kam).

Saboq: metrikalar bir xil obyekt emas. Perplexity taqsimotni kuzatadi va deyarli qimirlamaydi;
top-1 argmaxni kuzatadi va sezilarli qimirlaydi; `amax` ikkalasini ham buzadi, chunki kichik
elementlarda nisbiy xatoni ulkan qiladi — `δ²/(2p)` portlaydi. "Bu perplexitylarda 2 bit bepul"
deyish haqiqatning yarmi bo'lardi: taqsimot qoladi, qaror yo'qoladi.
To'liq hisobot: [docs/THREE_BITS.md](docs/THREE_BITS.md).

**Ikkinchi matn (WP-18b).** 2-bitli perplexity invariantiya ALICE da **takrorlandi** (663 token,
taqsimot *boshqa* matnda kalibrlangan): ppl ×1.006, `amax` u yerda
undan ham yomon (×221). Taqsimotning top-1 yutug'i 2 bitda
**takrorlanmadi** (`0.9231` vs `0.9276` — biroz
yomonroq, perplexity si esa bir oz yaxshiroq). 4 bitda o'tgan edi (WP-17), 2 bitda — yo'q: da'vo
chegarasi yozib qo'yildi va test bilan qulflandi.

**Chegara xaritasi (WP-18c).** `ALICE` da, matnlararo: 2 bitda taqsimot `−0.0045`, 3 bitda `−0.0075`
bilan **yomonroq**, 4 bitda `+0.0015` bilan **yaxshiroq**. Shuning uchun WP-17 dagi matnlararo da'vo
**4 bitda marginal** darajaga **pasaytiriladi**: pastda takrorlanmadi. O'z-o'zini kalibrlash yutug'i
(`0.9961` vs `0.9766`) o'z kuchida; `rel` ning 2-bitli perplexity invariantiya si hamma joyda
barqaror (`×1.003…×1.009`). Natijaning o'zi da'voni tuzatishga majbur qildi.

## Kalibrlash mustahkamligi: o'tadi (v0.23)

4 bitda taqsimot top-1 almashinuvini ikki baravar kamaytirgan edi (WP-16) — **o'zi kalibrlangan
qatorlarda**. Faqat o'z ma'lumotida yashaydigan yutuq — fit. Bu test shuni hal qiladi, 4 bitda,
uniform nisbiy saqlashga qarshi, bir xil byudjetda:

| holat | `rel` top-1 | **`alloc` top-1** | `rel` 2-yarim | **`alloc` 2-yarim** |
|---|---|---|---|---|
| self: 1-yarim → 2-yarim | 0.9785 | 0.9883 | 0.9766 | **0.9961** |
| cross: ALICE_LONG → ALICE | 0.9744 | 0.9759 | 0.9699 | **0.9759** |
| cross: ALICE → ALICE_LONG | 0.9785 | 0.9863 | 0.9766 | **0.9922** |

Kalibrlash — `ALICE_LONG` ning birinchi yarmi; ikkinchi yarmi **ushlab turilgan** va u
`0.9961` vs
`0.9766` bilan yutadi — butun
ketma-ketlikdan ham ko'proq, ya'ni bu fit emas. Boshqa matnda ham saqlanadi: `ALICE_LONG` da
kalibrlangan og'irliklar `ALICE` da yutadi
(`0.9759` vs
`0.9744`), teskari yo'nalishda ushlab turilgan
yarimda **1.5 punkt** (`0.9922` vs
`0.9766`).

Ochiq aytiladi: loss hamma holatda **durang** (barcha farqlar `0.005` dan kichik). Taqsimot
**barqarorlikni** sotib oladi — kamroq top-1 almashinuvi — lossni emas. Ikkala matn ham bir
kitobdan, byudjet bitta nuqta (4 bit); `ALICE` dagi cross-yo'nalish farqi ishonch chegarasida.
To'liq hisobot: [docs/CALIB_ROBUST.md](docs/CALIB_ROBUST.md).

**Sarlavha:** 4 bit + chegara 8 bit + `amax` dan **yaxshiroq** — yarim xotira, yaxshiroq
natija. Top-1 `0.9883` vs `0.9844`, loss `3.1570` vs `3.1588`. Lekin qator-KL **yomonroq**
(`1.218e-3` vs `6.446e-4`) — proksi va yakuniy metrika bir-biriga qarshi, ikkalasi ham yozilgan.

## Past byudjet: valyuta qayerda ajralib chiqadi (v0.22)

8 bitda model lossless, shuning uchun taqsimotga ko'rinadigan joy yo'q edi. Byudjetni tushirdik:

| bit | saqlash | loss | Δloss | top-1 | qator-KL |
|---|---|---|---|---|---|
| 8 | amax | 3.1588 | +0.0008 | 0.9844 | 6.45e-04 |
| 8 | rel | 3.1579 | -0.0001 | 1.0000 | 5.05e-06 |
| 8 | alloc | 3.1581 | +0.0001 | 1.0000 | 4.71e-06 |
| 6 | amax | 3.1717 | +0.0137 | 0.9453 | 1.12e-02 |
| 6 | rel | 3.1590 | +0.0010 | 0.9961 | 8.07e-05 |
| 6 | alloc | 3.1584 | +0.0004 | 0.9961 | 7.62e-05 |
| 4 | amax | 3.4312 | +0.2732 | 0.7402 | 2.45e-01 |
| 4 | rel | 3.1558 | -0.0022 | 0.9785 | 1.28e-03 |
| 4 | alloc | 3.1570 | -0.0011 | 0.9883 | 1.22e-03 |

`amax` (int8 oilasi) **yiqiladi**: 4 bitda Δloss **+0.2732**, top-1 **26 %** almashinadi, KL
`2.45e-1`. Nisbiy saqlash sekin buziladi: bir xil 4 bitda Δloss `−0.0022` (shovqin), top-1 `0.9785`,
KL `amax` dan **190×** past.

Taqsimot pastda **yutadi**: 4 bitda bir xil o'rtacha byudjetda top-1 almashinuvi **2.15 % → 1.17 %**
(1.8× kam), 6 bitda Δloss ikki baravar kamayadi (`+0.0004` vs `+0.0010`). 8 bitda esa `rel` ustiga
tushadi — 3.96 bitlik oraliq bashorati **aynan** (WP-15).

Yozib qo'yiladi: 4 bitda `alloc` va `rel` ning qator-KL si deyarli bir xil (`1.218e-3` vs `1.281e-3`),
lekin top-1 almashinuvi ikki baravar kam — **KL foydani kamaytirib ko'rsatadi**, yakuniy metrika
muhim. To'liq hisobot: [docs/LOW_BUDGET.md](docs/LOW_BUDGET.md).

## Span qoidasi: zarur, lekin yetarli emas (v0.21)

WP-14b qoidasi — butun-son bit taqsimoti faqat og'irliklar `log₂` oralig'i ~1 bitdan katta bo'lsa
harakat qiladi — to'rtta nishonda bashoratchi sifatida sinaldi.

| nishon | og'irlik | oraliq (bit) | bit qiymatlari | loss: uniform → taqsimlangan | foyda | top-1 |
|---|---|---|---|---|---|---|
| **qator** (WP-13) | `d²/(2p)` | **13.16** | ko'p | — | **KL 99×** | — |
| kalitlar | `Σ Var_p(q_.c)` | 3.96 | 3 | 3.157929 → 3.158071 | **-0.000142** | 1.0000 → 1.0000 |
| qiymatlar | `(Σ p·v)²` | 7.65 | 5 | 3.158077 → 3.158003 | +0.000074 | 1.0000 → 0.9980 |
| `c_fc` | `‖ustun‖₂` | 2.38 | 3 | 3.157986 → 3.157985 | +0.000002 | 1.0000 → 1.0000 |

**Oraliq — zarur:** kanalda 0.68 bit edi va taqsimot isbotlanadigan no-op bo'ldi; bu yerda hammasi
>1 bit va hammasi harakat qiladi. **Oraliq — yetarli emas:** kalitlarda 3.96 bit joy bor, lekin
taqsimot yutqazadi, chunki `Var_p(q)` — KL sezgirligi, loss sezgirligi emas. Qiymatlarda loss
yaxshilanadi, top-1 esa tushadi — ikkalasi ham yozildi. 8-bitli nisbiy saqlashda model allaqachon
besh xonagacha lossless, shuning uchun bu byudjetda bo'sh joy deyarli qolmagan.
To'liq hisobot: [docs/SPAN_RULE.md](docs/SPAN_RULE.md).

## Span qoidasi: taqsimot qayerda umuman yordam bera oladi (v0.20.1)

Yopiq sikl tuzatildi. Bitta o'lchov xatosi topildi va tuzatildi: birinchi Fisher og'irligi *kalit*
o'qini (`q[:CALIB]`) kesgan, holbuki faqat *qatorlar* kalibrlanadi — shu sababli og'irliklar
"keng" ko'rinib, taqsimot tasodifiy bo'lgan va yutqazgan. Kesim tuzatilgach og'irliklar tekis.

| daraja | og'irlik | `log₂` oraliq | bitta qiymatmi? | natija |
|---|---|---|---|---|
| kanal | `Σ_rows Var_p(q_.c)` | **0.68 bit** | ha (1) | taqsimot = uniform |
| qator | `d²/(2p)` | **13.2 bit** (p10 6.9) | yo'q | 99× (WP-13) |

Butun son bitga yaxlitlanadigan taqsimot faqat og'irliklarining `log₂` oralig'i ~1 bitdan katta
bo'lsa ishlaydi. Diqqat qatorida 13 bit joy bor; kanalda 0.7 bit — va taqsimot **isbotlanadigan
no-op** (uniform nisbiy 8 bilan bit-ma-bit bir xil). Bu — chegara qatorda ishlab, kanalda
ishlamasligining **tuzilmaviy** sababi.

Yopiq sikldan qolgan asosiy natija: bir xil 8 bitda nisbiy saqlash `amax`/int8 dan **33×** kam
qator-KL beradi va **bitta ham** top-1 tokenni o'zgartirmaydi (int8: 0.59 %, loss +0.0010).
To'liq hisobot: [docs/CLOSED_LOOP.md](docs/CLOSED_LOOP.md).

## Yopiq sikl: valyuta modeldan o'tadi (v0.20)

Qatorlar o'lchandi; keshda esa kalit/qiymat saqlanadi. Chegara valyutasi logitlargacha yetib boradimi?

**Ha, muhim joyda.** Bir xil 8 bitda *nisbiy* saqlash (`rel 8`) `amax` int8 dan **33× kam qator-KL**
beradi (5.05e-06 vs 1.70e-04) va **0** top-1 almashinuvi
(int8: 0.59 %).

| saqlash | bit | loss | Δloss | top-1 | qator-KL |
|---|---|---|---|---|---|
| `int8` (amax/254) | 8.00 | 3.1590 | +0.0010 | 0.9941 | 1.70e-04 |
| **`rel 8`** | 8.00 | 3.1579 | -0.0001 | **1.0000** | **5.05e-06** |
| `bound @ 8` (Fisher) | 8.00 | 3.1580 | -0.0000 | 0.9961 | 1.08e-05 |
| `bound @ 12` (Fisher) | 12.00 | 3.1580 | +0.0000 | **1.0000** | **4.11e-08** |

**Yo'q, kanal darajasida — va bu rad etilgan da'vo sifatida yozildi.** Fisher bo'yicha kanal
taqsimoti 8 bitda uniform nisbiy 8 dan yutqazadi: qator-KL 1.08e-05 vs
5.05e-06, top-1 0.9961 vs
1.0000. WP-13 dagi qator darajasidagi taqsimot 99× yutadi, chunki u **aynan
KL o'lchanadigan obyekt** ustida ishlaydi; kanal og'irligi boshqa obyekt va bu og'irlik to'g'ri
sezgirlik emas. Kalibrlash — birinchi 256 token, o'lchov — butun ketma-ketlik.
To'liq hisobot: [docs/CLOSED_LOOP.md](docs/CLOSED_LOOP.md).

## Chegara bo'yicha bitlar: ularni dum oladi (v0.19)

Bekzodjon chegarasi byudjetni *qanday sarflash* kerakligini ham aytadi. Masofani `b_i` bit nisbiy
aniqlikda saqlasak `δ_i ≤ d_i·2^-b_i`, demak xarajat `Σ c_i·2^(-2b_i)`, `c_i = d²/(2p)`.
`Σ b_i = B` ostida minimallashtirish — suv quyish, yopiq formasi bor:

```
b_i = ½·log2(c_i) + const,   const = B/n − mean(½·log2 c_i)
```

Bitlar `log(d²/p)` bo'yicha ketadi: qator **boshi** (`p → 1`) kam, **dumi** (`p → 0`) ko'p oladi —
`amax` masshtabi qiladigan ishning **teskarisi**.

| taqsimlash | o'rtacha bit | KL | p99 | bit@bosh | bit@dum |
|---|---|---|---|---|---|
| uniform 8 | 8.00 | 5.459e-01 | 2.46e+00 | 8.0 | 8.0 |
| uniform 16 | 16.00 | 3.629e-04 | 2.54e-03 | 16.0 | 16.0 |
| head protect (top 1 % → 16) | 8.08 | 5.455e-01 | 2.46e+00 | 16.0 | 8.1 |
| **chegara @ 8** | 8.00 | **5.522e-03** | 3.33e-02 | **5.5** | **13.1** |
| **chegara @ 12** | 12.00 | **5.370e-06** | 3.97e-05 | 15.3 | 20.2 |

Bir xil 8 bitda chegara taqsimoti uniform'dan **99× yaxshi**; `amax` evristikasi (top 1 % ga 16 bit)
esa **hech narsa bermaydi** — uniform 8 ustiga tushadi. 12 bit chegara 16 bit uniform'dan **68×**
yaxshi. 9 216 haqiqiy diqqat qatori, GPT-2, bir xil sharoit.

Halol: aralash aniqlikdagi KV — prior art (KIVI, KVQuant); da'vo — qoida va o'lchov. Chegaraning
absolyut qiymati 1e-30 dumda bo'sh — u **tartib** uchun, va eng yaxshi uchtalikda tartib aynan mos.
To'liq hisobot: [docs/BOUND_ALLOC.md](docs/BOUND_ALLOC.md).

## Bekzodjon chegarasi: kvantlangan qator aslida qancha turadi (v0.18)

Eski "har bir qiymat" chegarasi KV saqlashlarni **teskari** tartiblardi — repo buni aytgan, lekin
sababini ko'rsatmagan edi. Mana sabab, tuzatilgan chegara va uning 73 728 haqiqiy diqqat qatoridagi
o'lchovi.

**Teorema.** `p` — qator, `q` — saqlangan nusxasi, `delta_i = p_i - q_i`:

```
KL(p‖q) = Σ_i delta_i^2/(2 p_i) + O(delta^3)        (chiziqli had yo'qoladi: Σ delta_i = 0)
KL(p‖q) ≤ Σ_i delta_i^2/p_i                         agar |delta_i| ≤ p_i/2
```

Chiziqli had ikkala qator normallashgani uchun **nolga teng**. Qolgani **massa bilan tortilgan**:
massasi `p_i` bo'lgan elementdagi `delta` xatosi `delta^2/(2 p_i)` turadi. Demak kafolatning valyutasi
— `delta^2/p`, `delta` emas.

**Absolut chegara nega yolg'on gapirardi.** `|p_i - q_i| ≤ u` kafolati `KL ≤ u^2 Σ 1/(2p_i)` ni
va'da qiladi — bu `p_i -> 0` da cheksiz, ya'ni **hech narsa va'da qilmaydi**. Shuning uchun `int8`
`flat 8` dan 22× "qattiqroq" chegara e'lon qiladi, KL bo'yicha esa 1.5× yomonroq bo'ladi.

| saqlash | o'lchangan KL | chegara | nisbat | rank-korr | absolut chegara |
|---|---|---|---|---|---|
| `bztd16` qatorlar | 1.40e-07 | 1.52e-07 | 1.08 | 0.964 | nisbiy, ma'lumotsiz |
| `flat 8` kalitlar | 3.15e-05 | 3.15e-05 | 0.999 | 1.0000 | 1.178 |
| `int8` kalitlar | 4.79e-05 | 4.79e-05 | 1.000 | 1.0000 | 0.052 |
| `flat 7` kalitlar | 1.27e-04 | 1.27e-04 | 1.001 | 0.9999 | 2.355 |
| `bztd8` qatorlar (juda qo'pol) | 4.31e-03 | 9.38e-03 | 2.18 | 0.435 | — |

Chegara uchta kalit saqlashda KL ni **0.1 %** aniqlikda aytadi, qatorlarni **1.0000** bilan
tartiblaydi va beshta saqlashni **aynan o'lchangan tartibda** joylashtiradi. 16-bitli masofa
saqlashi eng yaxshi 8-bitli kalit saqlashidan **226×** yaxshiroq.

**Halol chegaralar.** Yetakchi had — klassik `KL = ½chi² + O(delta³)`, yangi deb da'vo qilinmaydi.
8-bitli pozit `d` uchun juda qo'pol (chegarasi 2.2× bo'sh), 16 bit kerak. Bitlar element bo'yicha
sanaladi: qator saqlashi ularni har bir ehtimolga sarflaydi, kalit saqlashi esa har bir kalit
qiymatiga. To'liq hisobot: [docs/BEKZODJON_BOUND.md](docs/BEKZODJON_BOUND.md).

## BZT-D: masofani saqla, keyin o'sha yerda hisobla (v0.17)

1 ga yaqin ehtimollik o'z ma'lumotini `1 - p` da olib yuradi. Qiymat-birinchi har qanday format
buni saqlash bosqichida yo'qotadi va hech qanday formula uni qaytara olmaydi. BZT-D masofani
saqlaydi; quyidagi arifmetika esa saqlashni ishlatib bo'ladigan qiladi.

**Taqdimot.** `f ∈ [0,1]`: `d = min(f, 1-f)`, `side = [f > 1/2]`, `f = side ? 1-d : d`
(`1 - d` — bayroqni almashtirish, aniq). Pozitning ishora biti `side` ni olib yuradi.

**Formulalar** (`side = 1` — `f = 1 - d`):

```
1 - f        = d                              bayroqni almashtirish, aniq
-log f       = -log1p(-d)                     (f = d: -log d)
logit f      = log((1-d)/d)                   bitta logarifm, ikkita emas
f/(1-f)      = (1-d)/d
f ∪ g        = 1 - d_f·d_g                    ikkalasi ham 1 ga yaqin
H(f,g)       = -[(1-d_f)·log1p(-d_g) + d_f·log(d_g)]
KL(f‖g)      = d_f·log(d_f/d_g) + (1-d_f)·[log1p(-d_f) - log1p(-d_g)]
JS(f,g)      = ½KL(f‖m) + ½KL(g‖m),   d_m = (d_f + d_g)/2   (umuman ayirishsiz)
```

KL qatori — teorema: o'ng tomonda na `p`, na `q` bor, demak `KL(p‖q) = KL(1-p‖1-q)` va hisoblash
uchun `log(1-d)` emas, `log1p(-d)` kerak.

**O'lchov: 32-bit saqlash va 32-bit arifmetika, 60 xonali aniq etalon.** Katak — median nisbiy
xato; qavsda 10 % dan ko'p xato qilgan qatorlar ulushi:

| vazifa | float32 + qiymat formasi | posit32 + qiymat formasi | **BZT-D32 + masofa formasi** |
|---|---|---|---|
| KL, `p,q → 1` | 1.0e+00 (68%) | 1.0e+00 (68%) | **2.5e-06 (0%)** |
| KL, `p,q → 0` | 2.6e+00 (68%) | 2.6e+00 (68%) | **2.5e-06 (0%)** |
| cross-entropy, `p,q → 1` | 1.0e+00 (68%) | 1.0e+00 (68%) | **2.1e-08 (0%)** |
| Jensen-Shannon, `p,q → 1` | 1.0e+00 (72%) | 1.0e+00 (72%) | **1.2e-05 (0%)** |
| `-log p`, `p → 1` | 1.0e+00 (64%) | 1.0e+00 (64%) | **2.9e-11 (0%)** |
| `logit p`, `p → 1` | inf (64%) | inf (64%) | **1.9e-08 (0%)** |
| `p/(1-p)`, `p → 1` | inf (64%) | inf (64%) | **7.3e-12 (0%)** |
| softmax loss, margin 0..120 | 0 (19%) | 0 (19%) | **0 (0%)** |
| softmax qatori / 8×64 KV / 4096 ketma-ketlik | 1.5e-6 / 1.1e-6 / 1.3e-7 (0 %) | 1.7e-6 / 8.1e-7 / 1.3e-7 (0 %) | 1.7e-6 / 8.1e-7 / 3.3e-8 (0 %) |
| o'rta oraliqdagi KL (nazorat) | 8.7e-05 (0%) | 9.5e-05 (0%) | 6.1e-05 (0%) |

**64 bit:** `float64` `1 - 2**-k` ni faqat `k = 53` gacha aniq saqlaydi. Undan keyin qiymat
yo'qoladi, faqat masofa qoladi: `f64+f` `k = 20..60` qatorlarining
20% ida qulaydi, **`bztd64+d` — 0 %**.

**Halol qism.** `bztd32` saqlash **qiymat-birinchi** formula bilan aynan float32 kabi
(`1.0e+00 (68%)`) — saqlashning o'zi hech narsa bermaydi, chunki `1-d` ni baribir
qiymat sifatida yasash kerak. Hissa — **juftlikda**. To'liq hisobot:
[docs/BZTD_ARITHMETIC.md](docs/BZTD_ARITHMETIC.md).

---

## Birinchi natija: softmax precision cliff

**Nima qildik:** softmax ehtimoliga har bir format nima qilishini, logit farqi formatning qadamidan oshganda o'lchadik
**Nima bo'ldi:** chegaradan pastda format p = 1.0 qaytaradi va gradient aynan nolga aylanadi; ma'lumotni faqat 1 - p qoldig'i olib yuradi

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

## Ikkinchi natija: kodek haqiqiy ma'lumotda qancha turadi

**Nima qildik:** BZT-2L ni olti haqiqiy obyektda zfp bilan uch xato talabida solishtirdik
**Nima bo'ldi:** hull kod zfp ning o'z o'lchangan eng yomon xatosida 45.9 % kam bit oladi va olti obyektning hammasida yutadi

BZT-2L — ota-repodagi telemetriya kodeki, bu yerga **o'zgartirilmasdan** ko'chirilgan
(`bztqdi/twolayer.py`, `bztqdi/container.py`) va olti haqiqiy obyektda o'lchangan: beshta SGP4
trayektoriyasi (ISS, GOES16, Moon, Parker, Voyager1) va NASA OMNI2 ning o'n yillik soatlik
yozuvi — ZFP 1.0.1 va oddiy lossless backendlarga qarshi.

Savol "qancha marta siqadi" emas, balki **"belgilangan xatoga yetish uchun necha bit kerak va
bu pulda qancha turadi"**:

| eng yomon xato | **BZT-2L** | ZFP 1.0.1 | float32+LZMA-6 | ZFP ga nisbatan | float64 ga nisbatan |
|---|---|---|---|---|---|
| span ning 1e-2 | **2.98** bit | 9.13 | 20.56 | **−67.3 %** | −95.3 % |
| span ning 1e-3 | **5.28** bit | 10.49 | 20.56 | **−49.7 %** | −91.8 % |
| span ning 1e-4 | **8.52** bit | 13.24 | 20.56 | **−35.6 %** | −86.7 % |
| 1e-8 (float32 darajasi) | 22.9 bit | — | 22.4 bit | tenglik | −64 % |

Olti obyekt bo'yicha mediana, **bir xil erishilgan xatoda** (`results/frontier.csv`).

| Narxi (12 yo'ldosh, 48 kanal, 1 Hz, `1e-3`) | USD/yil |
|---|---|
| float64 xom | 92.42 |
| float32 + LZMA-6 | 29.89 |
| uint16 + LZMA-6 | 18.30 |
| ZFP 1.0.1 | **15.16** |
| BZT-2L, Python enkoder (0.23 MB/s) | 16.00 |
| BZT-2L, 5 MB/s va undan tez | **7.6** (−49.6 % ZFP ga nisbatan) |

Oxirgi qator — eng halol qismi. Python etalon enkoder o'zining siqish tejamini qoplash uchun
**juda sekin**: zararsizlanish nuqtasi **0.257 MB/s**, etalon esa **0.231** — 1.11× yetmaydi.
1 MB/s da BZT-2L ZFP dan 36.9 % arzon; 5 MB/s dan keyin 49.6 %. Demak muhandislik maqsadi
kichik va aniq — va u **maqsad** sifatida yozilgan, erishilgan raqam sifatida emas.

Ledger nima taklif qiladi:

* **aniqlik tugmasi** — obyektga bitta `tol`, chegara kodlashda blok-blok tekshiriladi;
  yetib bo'lmaydigan `tol` esa jimgina buzilmaydi, **rad etiladi**;
* bir xil xatoda **ZFP dan 2× kam bayt**, float64 dan **12–21× kam**;
* sof Python da **99 MB/s dekodlash** — arxiv so'rovga tayyor qoladi;
* **bo'sh o'lchovlar narxlanadi, tashlanmaydi** — OMNI2 uzilishlari maskaga olinadi va maska
  narxi barcha kodeklarga teng qo'shiladi;
* **zararsizlanish nuqtasi bilan xarajat modeli** — "qancha arzon" savoli foizda ham, dollar
  va talab qilinadigan tezlikda ham javob oladi.

Yutuq bilan birga e'lon qilinadigan chegaralar: float32 darajasidagi aniqlikda yutuq 2 %
(ya'ni yo'q); OMNI2 kabi sekin o'zgaruvchan jadval ma'lumotida `float32+LZMA` BZT-2L dan 8 %
ichida va lossless; enkoder esa kompilyatsiya qilingan yadrogacha to'siq bo'lib qoladi.
Bitta raqibni o'lchash uchun alohida jarayonga chiqarishga to'g'ri keldi: `zfpy` 1.0.1
takroriy fixed-rate chaqiruvlarida va chiqishda segfault beradi, shuning uchun har bir ZFP
o'lchovi o'z child jarayonida yuradi (`zfp_worker.py`).

## Uchinchi natija: qiymat chekkaga yaqin bo'lganda BZT-R32

**Nima qildik:** o'n yetti ulush kanalida chekkagacha masofaning nechta biti saqlanishini o'lchadik
**Nima bo'ldi:** farq aynan chekkada ko'rinadi: qoldiqni saqlaydigan format masofani saqlaydi, kesadigan format yo'qotadi

O'sha olti haqiqiy obyektdan 17 ta kasr kanali olindi — orbital faza, `radius/rmax`,
`speed/vmax`, OMNI2 kunlik qamrov va janubiy-IMF ulushi — va "chekkagacha masofa
`u = min(f, 1−f)` dan necha bit saqlanib qoladi" o'lchandi:

| format | `u < 0.05` (8 kanal) | `u ≥ 0.05` (9 kanal) |
|---|---|---|
| bfloat16 (2 B) | 0.0 bit | 8.0 bit |
| binary32 (4 B) | 16.3 bit | **24.0 bit** |
| posit32 (4 B) | 20.3 bit | **28.9 bit** |
| **BZT-R32 (4 B)** | **24.0 bit** | 24.0 bit |
| binary64 (8 B) | 53.0 bit | 53.0 bit |

Chekkada BZT-R32 binary32 dan **+7.7 bit**, posit32 dan **+3.7 bit** ko'proq saqlaydi — o'sha
4 baytda (GOES16 radiusi: 14.3 → 25.6 bit). O'rtada esa hech narsa yutmaydi va **posit32
yutadi**: krossover `u ≈ 0.03` da **o'lchangan**. Bu "relokatsiya, qo'shimcha aniqlik emas".

*Hisobot: [`docs/BZTR32_BOUNDARY_REPORT.pdf`](docs/BZTR32_BOUNDARY_REPORT.pdf) · bit sxemasi:
[`docs/figures/bztr32_layout.png`](docs/figures/bztr32_layout.png) · o'lchov:
[`docs/figures/bztr32_boundary.png`](docs/figures/bztr32_boundary.png) · qaror xaritasi:
[`docs/figures/bztr32_decision_map.png`](docs/figures/bztr32_decision_map.png).*

---

*To'liq hisobot: [`docs/BZT_LEDGER_REPORT.pdf`](docs/BZT_LEDGER_REPORT.pdf) · oqim sxemasi:
[`docs/figures/bzt_pipeline.png`](docs/figures/bzt_pipeline.png) · tezlik/aniqlik:
[`docs/figures/bzt_rate_accuracy.png`](docs/figures/bzt_rate_accuracy.png) · zararsizlanish:
[`docs/figures/bzt_breakeven.png`](docs/figures/bzt_breakeven.png).*


---

## To'rtinchi natija: enkoder o'z tejamini qopladi

**Nima qildik:** `bztqdi/fast2l.py` yozdik — vektorlashtirilgan yo'l, qarorlar bir xil, har bir nomzodni qayta dekodlash olib tashlandi
**Nima bo'ldi:** enkoder zararsizlik chegarasidan o'tdi: 0.231 MB/s (chegara 0.257 MB/s) endi chegaradan tez, ya'ni kam bayt arzon ham

v0.2 da halol cheklov yozilgandi: Python enkoder 0.231 MB/s, zararsizlanish nuqtasi esa
0.257 MB/s — ya'ni BZT-2L kamroq bayt saqlaydi, lekin qimmatga tushadi. Bu chegara yopildi:
`bztqdi/fast2l.py` vektorlashtirilgan yo'li **3.04–3.89 MB/s** beradi (12–33× tez) va
**102/102 oqim bayt-aynan** etalon bilan bir xil.

| Ko'rsatkich | Oldin | Endi |
|---|---|---|
| Enkod tezligi | 0.21 MB/s | **3.28 MB/s** |
| Dekod tezligi | 99 MB/s | **119 MB/s** |
| 12 yo'ldosh, 1 Hz, 1e-3 | 16.00 $/yil | **8.20 $/yil** (ZFP 15.16 dan −45.9 %) |
| float64 ga nisbatan | −82.7 % | **−91.1 %** |

Halol narx: tez yo'l oqimni o'rtacha **+3.7 %** kattalashtiradi (ISS da +7.85 %, 4 obyektda
0.00 %). Hisobot: [`docs/STAGE_REPORT_v0.4.pdf`](docs/STAGE_REPORT_v0.4.pdf).

---

## Beshinchi natija: GPT-2 124M ichida o'lchov — bitta yutuq, bitta halol mag'lubiyat

**Nima qildik:** formatlarni haqiqiy GPT-2 forward pass ichida qo'llab, logitlarni solishtirdik
**Nima bo'ldi:** bitta format logitlarda yutadi, bittasi yutqazadi — ikkisi ham yozildi, mag'lubiyat README da qoldi

**Yutuq — KV-kesh.** Kalit/qiymatlar BZT-2L bilan 1e-2 toleransda: **11.93 bit/qiymat**,
float32 dan **2.68× kichik**, va model buni sezmaydi: NLL 3.1815 → 3.1817 (**+0.00026
nat/token**), top-1 javob o'zgarmadi. 1e-3 da: 14.94 bit/qiymat, ΔNLL +0.00124.

**Mag'lubiyat — attention xaritalari.** BZT-R32 bu yerda **yutmadi**: 36 xaritaning 13 tasida
u **aynan binary32**, eng yaxshisi 47 % yaxshi, eng yomoni 6 % yomon — **posit32 esa 4 baytda
7–20× yaxshiroq**. Ya'ni gipoteza rad etildi, yozma ravishda, ma'lumot bilan.

**Yadro (A1).** 10 mln qiymat: enkod **57.7 ms** (1.39 GB/s), dekod **38.9 ms**, bit-aynan.
Reja <50 ms edi — enkod yetilmadi, hisobotda shunday yozilgan.

*Hisobot: [`docs/AI_ATTENTION_REPORT.pdf`](docs/AI_ATTENTION_REPORT.pdf).*

---

## O'lchangan yutuq: har qatorda zfp dan 57.1 % kam bit, sozlash yana 4.6 % beradi

**Nima qildik:** har obyekt va talab uchun blok to'plamlari va backendlarni qidirdik, faqat dekodlangan xatosi talabga sig'adiganlarni qoldirdik
**Nima bo'ldi:** 18 qatorda 95.93 bit, zfp da 223.84: 57.1 % tejam, 18/18 qator 1.38x–7.35x, sozlashning o'zi 4.6 % (eng ko'p 28.3 %) berdi

Olti haqiqiy telemetriya obyekti, uchta xato talabi, o'n sakkiz qator. Har bir qator kodlanadi,
dekodlanadi va faqat **dekodlangan** eng yomon xato talabga sig'sa qabul qilinadi.

| | jami bit (18 qator) | zfp ga qarshi |
|---|---|---|
| zfp | 223.84 | — |
| hull kod, ledger standarti | 100.55 | 2.23x kam |
| **hull kod, sozlangan** | **95.93** | **2.33x kam, 57.1 % tejam** |

**18/18 qatorda yutamiz**, **1.38x – 7.35x**. Eng yaxshi qator — Voyager1: **1.91 bit**, zfp da
**14.00 bit** (86.4 % tejam), bir xil eng yomon xatoda.

**Sozlash — algoritm, tugma emas:** har obyekt va talab uchun uchta blok to'plami × konteyner
backendlari, maqsad — eng kichik oqim, shart — dekodlangan xato. **8/18 qatorda** kichik to'plam
(64…4096) tanlandi — har doim **sakrashli** kanallarda, chunki 512 qiymatli blok sakrashdan
o'tib, har bir qiymat uchun to'laydi. Foyda: jami **4.6 %**, o'rtacha **5.7 %**, eng ko'p
**28.3 %**. Backend hamma joyda `lzma6`.

**Tezlik, xuddi shunday aniqlikda:** encode median **0.924 s**, zfp **0.0003 s** — **2749x
sekin** (Python vs C). Decode **1.0 ms** vs **0.3 ms** — 3.1x. Zichlik bizniki, tezlik zfp niki.

*Hisobot: [`docs/TUNING_REPORT.pdf`](docs/TUNING_REPORT.pdf).*

---

## O'ninchi natija: KV-kesh yopildi, flat ning mahsulot da'vosi ham yopildi

**Nima qildik:** tuzatilgan o'lchovda olti kvantlash oilasini 6 bitda o'lchadik va flat v1 ni haqiqiy telemetriyada zfp bilan solishtirdik
**Nima bo'ldi:** int6 yutadi va u bizniki emas; flat 18 dan 5 qatorda yutadi, hull kod 18/18 — ikkala da'vo raqamlari bilan yopildi

Olti oila, ikki kontekst, tuzatilgan harness — va g'olib **bizniki emas**. 6 bitda har bir qator
6.06 bit sarflaydi:

| oila | KL (512 / 1024 token) |
|---|---|
| **int6, per-channel (63 daraja, sarlavhasiz)** | **1.27e-3 / 1.65e-3** |
| k5 / v7 | 2.50e-3 / 4.72e-3 |
| flat, blok 128 | 3.57e-3 / — |
| flat + 24 o'lchovli taqsimot | 4.42e-3 / — |
| k8 / v4 | 7.09e-3 / 8.70e-3 |
| k4 / v8 | 1.02e-2 / 2.18e-2 |
| flat, blok 128, clip 0.995 | 7.03e-2 / — |
| k3 / v9 | 5.71e-2 / 1.27e-1 |

Uch sabab, hammasi o'lchangan: blok sarlavhasi 0.31 bit/qiymat (6-bit byudjetning 5 %);
per-channel darajasi yetarli; va **assimetrik aniqlik ko'chmaydi** — qiymatlar marginal bitdan 3×
ko'proq foyda oladi, lekin kalitdan bit **olib tashlash** o'sha foydadan qimmat.

**Keyin format biz yutadigan joyda sinaldi.** Flat v1 zfp ga qarshi, zfp ning o'z o'lchangan eng
yomon xatosida, olti haqiqiy obyektda: flat **18 dan 5** qatorda yutadi (hammasi silliq orbital
obyektda, 1.63× gacha), sakrashli obyektlarda yutqazadi; **hull kod esa 18/18 da** zfp ni
1.4–4.3× yutadi. Bitta istisno yashirilmaydi: GOES16 da eng qat'iy talabda flat **8.71 bit**,
hull kod **9.45 bit** — hull ning 9-bit poli pastdan ko'rindi.

**Yo'lda topilgan nuqson:** `flat.encode_channel` NaN va inf ni qabul qilib, axlat kodlardi.
Endi rad etadi, testi bilan.

*Hisobot: [`docs/KV_BOUNDARY.pdf`](docs/KV_BOUNDARY.pdf).*

---

## To'qqizinchi natija: o'z o'lchovimiz xato edi — kalitlar to'landi, lekin ishlatilmadi

**Nima qildik:** uchdan-uchiga anomaliyadan keyin KV-kesh o'lchovini audit qildik
**Nima bo'ldi:** `kv_store` attention skorlaridan keyin chaqirilgan: kvantlangan kalitlar kodlangan, sanalgan va ishlatilmagan; v0.5–v0.8 ning barcha sifat raqamlari optimistik edi, jadvallar qayta chiqarildi

To'rt reliz davomida KV-kesh harnessi `kv_store` ni **attention skorlaridan keyin** chaqirgan.
Kalitlar kodlanib, baytlarda sanalib, keyin **ishlatilmagan**: v0.5–v0.8 dagi barcha sifat
raqamlari faqat value kvantlashini o'lchagan. Nuqson **anomaliya** bilan topildi — end-to-end
taqsimotchi o'n ikkita kalit guruhiga **aynan nol** foyda berdi — kodni o'qish bilan emas.

Tuzatilgan (512 token, 4 718 592 qiymat):

| saqlash | bit/qiymat | KL (e'lon → tuzatilgan) |
|---|---|---|
| int8 | 8.06 | 3.8e-5 → **7.68e-5** |
| int6 | 6.06 | 6.2e-4 → **1.27e-3** |
| hull 1e-2 | 10.96 | 1.87e-3 → **3.00e-3** |
| flat 1e-1 | 6.80 | 1.84e-3 → **2.24e-3** |
| flat 3e-2 | 8.53 | 2.34e-4 → **2.55e-4** |
| flat 3e-2 + qalloc | 8.50 | 2.34e-4 → **2.11e-4** |

Uch hukm o'zgardi: int6 ning 6-bit ustunligi **3.5×** (4.8× emas), eng yaxshi blok **128**
(192 emas), `qalloc` esa **kichik foyda** (17 %) — chunki u faqat kalitlarni taqsimlaydi.
To'rtta regressiya testi nuqsonni takrorlanmas qildi.

**Uch hujum:** (1) end-to-end taqsimotchi ham yiqildi (4.42e-3 vs 3.23e-3) — KL qatlamlar
bo'yicha **qo'shilmaydi** (nazariya −5.39e-3, o'lchov +1.19e-3). (2) "Kafolatni sotish" o'ldi:
int8 chegarasi qattiqroq, lekin eng yomon attention xatosi bizda **3.2× kichik** — qiymat
chegarasi oqibatni bashorat qilmaydi. (3) **Format v1 muzlatildi**: 20 test vektori + spetsifikasiyadan
yozilgan **mustaqil dekoder**.

*Hisobot: [`docs/HARNESS_FIX_REPORT.pdf`](docs/HARNESS_FIX_REPORT.pdf).*

---

## Sakkizinchi natija: yo'l xaritasi yopildi — 6 bajarildi, 2 qisman, 1 bajarilmadi, 6 ochiq, 9 to'silgan

**Nima qildik:** yo'l xaritasidagi 24 bandning har biriga holat va dalil berildi
**Nima bo'ldi:** 6 bajarildi, 2 qisman, 1 bajarilmadi, 6 ochiq, 9 to'silgan — bajarilmaganlari ham

`docs/ROADMAP_0.3.md` da 24 band bor edi. Endi hammasining holati va dalili yozilgan
(`docs/ROADMAP_CLOSURE.pdf`), shu jumladan muvaffaqiyatsizlari ham. Yopilishning o'zi ikkita
natija berdi:

**Nuqson topildi va tuzatildi (B3, fuzzing).** 100 000 deterministik mutatsiya: **0 halokat**,
eng yomon holat 0.6 ms, urug'dan qayta tiklanadi. Lekin eng muhimi: **flat buzilgan oqimlarning
74 % ini jimgina qabul qilardi** (yaxlitlik tekshiruvi yo'q), container 21 %, `fast2l` 3 %.
Endi `flat` da ixtiyoriy **CRC32** bor — kanaliga 4 bayt (0.06 bit/qiymat) — va test buni
qulflab turadi.

**Softmax retsepti chiqarildi (C1).** `bztqdi/stable.py`: m=130 da `log q` ni float32 da saqlash
qoldiqni **<1e-4 nisbiy** aniqlikda ushlab turadi, `1 - p` esa float32 da **aynan 0** beradi.

*Hisobot: [`docs/ROADMAP_CLOSURE.pdf`](docs/ROADMAP_CLOSURE.pdf).*

---

## Yettinchi natija: 6 bit maqsadi oldindan qo'yildi va bajarilmadi — uchta o'lchangan sabab

**Nima qildik:** 6 bitda int6 (6.06 bit, KL 6.2e-4) ni yutishni oldindan va'da qildik
**Nima bo'ldi:** maqsad bajarilmadi; uchta o'lchangan sabab yozildi, talqin o'zgartirilmadi

v0.6 da **int6 (6.06 bit, KL 6.2e-4)** ni 6 bitda yutish va'da qilingan edi. Natija (har qator —
6.0 ± 0.2 bitda to'liq forward):

| sozlama | bit/qiymat | KL |
|---|---|---|
| flat, blok 64 | 6.11 | 6.22e-3 |
| flat, blok 64, clip 0.995 | 6.07 | 7.18e-3 |
| flat, blok 128 | 6.14 | 3.92e-3 |
| **flat, blok 192** | **6.08** | **2.96e-3** |
| flat, blok 192, clip 0.995 | 6.01 | 1.93e-2 |
| flat, tensor taqsimoti | 5.99 | 2.85 |
| **int6** | **6.06** | **6.20e-4** |

**int6 hali ham 4.8× yaxshiroq.** Bu bosqich nima berdi:

1. **Blok o'lchami ishlaydi**: 64 → 192 bir xil bitda **2.1×** sifat yutug'i.
2. **Clipping zarar qiladi** — uchala blokda ham; endi `outlier_fraction()` chegara buzilgan
   qiymatlar ulushini **o'lchab** ko'rsatadi.
3. **Lokal hosila — taqsimotchi emas.** Sezgirlik bo'yicha chegara berish (55× tarqoq) KL ni
   2.85 (chegarasiz) va 2.54e-2 (chegara bilan) ga olib keldi: sezgirlik 1e-2 da o'lchanib,
   4× kengroq oraliqqa ekstrapolyatsiya qilinganda softmax chiziqli emas. Sabab tashxis qilindi,
   yechim (288 forward) — yo'l xaritasida.

*Hisobot: [`docs/SIX_BIT_REPORT.pdf`](docs/SIX_BIT_REPORT.pdf).*

---

## Oltinchi natija: o'z KV-kesh da'vomizni tuzatdik va uni hal qiladigan rejimni chiqardik

**Nima qildik:** KV-kesh da'vosini float32 emas, int8 per-channel bilan qayta o'lchadik
**Nima bo'ldi:** da'vo noto'g'ri raqibga qarshi to'g'ri edi: int8 ga qarshi hull kod ikkala o'qda ham yutqazadi; tuzatish banneri bilan rejim chiqarildi

v0.5 da "float32 dan 2.68× kichik" degan edik. To'g'ri — lekin **noto'g'ri raqibga** qarshi
o'lchangan. **int8** ga qarshi hull kodek ikki ko'rsatkichda ham yutqazadi:

| saqlash | bit/qiymat | KL |
|---|---|---|
| int8 | **8.06** | **3.8e-5** |
| hull (BZT-2L) 1e-2 | 10.96 | 1.87e-3 |
| **flat 1e-1** (yangi) | **6.80** | 1.84e-3 |
| **flat 3e-2** (yangi) | 8.53 | 2.34e-4 |
| **flat 1e-2** (yangi) | 10.09 | **2.11e-5** |

Sabab strukturaviy: hull kod 1 tomon + 5 eksponent + kamida 3 mantissa biti yozadi, shuning
uchun **~9 bitdan pastga tusholmaydi** (o'lchandi: tol 0.3 → 0.06 da ham 8.97 bit).

**Nima chiqardik:** `bztqdi/flat.py` — blok-bo'yicha min/max, toleransdan bit kengligi, haqiqiy
bitstrem, chegara blok bo'yicha bajariladi. Hull bilan bir xil KL ga **4 bit arzonroq** yetadi
va int8 dan farqli ravishda **oldindan va'da beradi**: `|x − x̂| ≤ tolerance`.

**Qayerda yutqazamiz:** 8 bitda int8 yaxshiroq. Bizning holat — kafolatlangan chegara va
4–12 bit uzluksiz sozlama.

**Rad etilgan gipoteza:** query statistikasi bo'yicha bit taqsimoti — 0.03 bit va nol sifat
o'zgarishi. Yozib qo'yildi.

*Hisobot: [`docs/KV_SQUEEZE_REPORT.pdf`](docs/KV_SQUEEZE_REPORT.pdf).*

---

## Qanday ishga tushirish

---

## Tezlik zarbasi: +6.9 % bit evaziga 26.7x tez, va baribir zfp dan 54.2 % zichroq

**Nima qildik:** qoldiq indekslarining LEB128 ini vektorlashtirdik (har qiymat uchun ikki marta
Python chaqiruvi — asosiy yuk shu edi), takroriy nomzodlarni keshladik, kenglik biseksiyasini
issiq startdan boshladik va qoldiq qidiruvini qisqartirdik; keyin `fast=True` yo'lini o'lchadik.

**Nima bo'ldi:** qidiruv **6.8x tez** va **bayt-baytiga bir xil oqim** beradi (60 sha256 hash test
bilan qulflandi). Uchdan-uchiga tez yo'l **26.7x tez**, evaziga **+6.9 % bit** (median +4.1 %):
jami **102.54 bit**, zfp da **223.84** — **54.2 % tejam, tez yo'lda ham**, **18/18 qator** 1.35x–
7.49x. Besh qatorda bit umuman o'zgarmaydi. zfp encode da baribir 100x tez — bu ham yozilgan.

*Hisobot: [`docs/SPEED_REPORT.pdf`](docs/SPEED_REPORT.pdf).*


```bash
pip install -r requirements.txt
pip install -r requirements-bench.txt            # ZFP + backendlar; ixtiyoriy, best-effort

python3 -m pytest experiments -q                 # 118 test, ~5 daqiqa (ledger ZFP ni chaqiradi)
python3 -m experiments.softmax_cliff.run         # results/*.json + results/*.csv
python3 -m experiments.softmax_cliff.charts      # docs/figures/*.png
python3 -m experiments.bzt_ledger.run            # ledger: 6 haqiqiy obyekt, ~2.5 daqiqa
python3 -m experiments.bzt_ledger.charts         # beshta ledger grafigi
python3 -m experiments.bztr32_boundary.run       # chegara tajribasi, ~1 s
python3 -m experiments.bztr32_boundary.charts    # bit sxemasi, o'lchov, qaror xaritasi
python3 -m experiments.bzt_fast.run              # bayt-aynanlik + tezlik + xarajat (~1 daq)
python3 -m experiments.bzt_fast.charts           # tezlik vs chegara, xarajat
python3 -m experiments.ai_attention.run          # GPT-2 KV-kesh + attention, ~3 daq
python3 -m experiments.ai_attention.charts       # KV-kesh, attention xaritalari
python3 -m experiments.kv_squeeze.run            # sifat/bit: kodek vs int8/int4/bf16
python3 -m experiments.kv_squeeze.charts         # sifat-bit grafigi
python3 -m experiments.kv_squeeze.sweep          # 6-bit grid: blok, clipping, taqsimot
python3 -m experiments.robustness.fuzz          # 100k mutatsiya, deterministik urug'
python3 -m experiments.kv_squeeze.bound          # kafolat vs o'lchangan eng yomon holat
python3 -m experiments.kv_squeeze.alloc_e2e      # 26 forward: taqsimot foyda beradimi?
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
  twolayer.py      BZT-2L kodek, ota-repodan o'zgartirilmasdan ko'chirilgan
  container.py     bir obyekt = bir konteyner (barcha kanal, keyin LZMA-6)
experiments/softmax_cliff/
  softmax.py       cliff joyi, qoldiq aniqligi, gradient collapse, sum-to-zero,
                   distillatsiya aniqligi, log-domen nazorati, tezlik
  run.py           -> results/*.json, results/*.csv
  charts.py        -> docs/figures/*.png
  results/         hisobotdagi har bir raqam, xom JSON va CSV
  tests/           27 test: nazariya, format shartnomasi, etalon, nazorat, regressiya
experiments/bzt_ledger/
  datasets.py      olti haqiqiy obyekt + SHA-256 inventar + bo'sh qiymat maskasi
  ledger.py        tezlik/aniqlik, MB/s, lossless va uint16 bazaviy chiziqlar
  zfp_worker.py    ZFP alohida jarayonda (zfpy 1.0.1 aks holda segfault beradi)
  cost.py          saqlash + trafik + o'lchangan CPU -> USD/yil va zararsizlanish tezligi
  run.py           -> results/{ledger,frontier,speed,cost,inventory}.{csv,json}
  charts.py        -> sxema, tezlik/aniqlik, Pareto, xarajat, zararsizlanish
  tests/           21 test: kodek chegarasi, interpolatsiya, xarajat algebrasi, izolyatsiya
experiments/bztr32_boundary/
  fractions.py     haqiqiy kasrlar + u = min(f, 1-f) + "u necha bit" metrikasi
  boundary.py      kanal bo'yicha o'lchov, bir-ulp chegara, qaror xaritasi
  run.py           -> results/{boundary,sweep}.{csv,json}
  charts.py        -> bit sxemasi, chegara egri chizig'i, qaror xaritasi
  tests/           17 test: kodek shartnomasi, bir-ulp qavat, qulflangan da'volar
data/              6 haqiqiy npz obyekt (2.1 MB) + kelib chiqishi, hash bilan qulflangan
docs/
  00_AUDIT_P0.md            inventar, da'vo/dalil registri, risk registri, vazifalar taxtasi
  SOFTMAX_CLIFF_REPORT.md   hisobot (manba)
  SOFTMAX_CLIFF_REPORT.pdf  hisobot (PDF, 8 bet, EN + UZ xulosa)
  BZT_LEDGER_REPORT.md      siqish/aniqlik/tezlik/xarajat ledgeri (manba)
  BZT_LEDGER_REPORT.pdf     ledger (EN, o'zbekcha xulosa bilan)
  BZTR32_BOUNDARY_REPORT.md/.pdf   BZT-R32 4 baytini qayerda oqlaydi
  STAGE_REPORT_v0.4.md/.pdf nima qildik, nima o'zgardi, qaysi tekshiruv isbotlaydi
  AI_ATTENTION_REPORT.md/.pdf  KV-kesh 2.68x, va attention'da halol mag'lubiyat
  KV_SQUEEZE_REPORT.md/.pdf    tuzatish: int8 hull kodekni yutadi, flat rejim hal qiladi
  SIX_BIT_REPORT.md/.pdf       bajarilmagan 6-bit maqsadi va tashxis
  ROADMAP_CLOSURE.md/.pdf      24 band: holat va dalil
  HARNESS_FIX_REPORT.md/.pdf   harness nuqsoni, tuzatilgan jadvallar, uch hujum
  FORMAT_V1.md                 bzt-flat-v1 spetsifikatsiyasi (20 vektor)
  KV_BOUNDARY.md/.pdf          6 bitda olti oila, va telemetriyada flat vs zfp
  TUNING_REPORT.md/.pdf        yutuq: zfp dan 57.1 % kam bit, qator-qator
  SPEED_REPORT.md/.pdf         tezlik zarbasi: 26.7x tez, qidiruv bayt-baytiga bir xil
  ROADMAP_0.3.md            qolgan ishlar, har birida qabul testi
  figures/                  o'nta o'lchangan grafik (har bir eksperimentga beshtadan)
  plan/                     dastur nizomi: master reja, vazifalar registri, shu brief
scripts/md2pdf.py           Markdown -> PDF
```

---

## Dastur holati

| Bosqich | Nima | Holat |
|---|---|---|
| P0 | repo auditi, da'vo/dalil registri, risk registri | **bajarildi** — `docs/00_AUDIT_P0.md` |
| P1 | formal sonli spetsifikatsiya, reference kodek | **qisman** — bu masala uchun yozilgan va testlangan |
| P2 | benchmark harness (baseline, versiya, seed) | **bajarildi** (ikkala tajriba uchun) |
| P3 | property/fuzz/differensial testlar, invariantlar | **qisman** — 48 test, fuzz va SMT qoldi |
| P4 | adaptiv koeffitsiyent optimizatori | qisman — tezlik/aniqlik frontiri unga kirish bo'ladi |
| P4b | BZT-2L ning kompilyatsiya qilingan enkoderi (chegara 0.26 MB/s) | boshlanmagan — aniq belgilangan keyingi qadam |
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
