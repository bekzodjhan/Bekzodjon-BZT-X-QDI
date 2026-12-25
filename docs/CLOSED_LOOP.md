# Closed loop (WP-14): the currency survives the model — and one claim does not

**Xudoyberdiyev Bekzodjon Xamroqul o'g'li · 24 December 2026 · v0.20**

## 0. O'zbekcha xulosa

Hozirgacha hamma o'lchov **diqqat qatorida** edi. Keshda esa **kalit/qiymat** saqlanadi. Savol:
chegaradan chiqqan valyuta model **logitlariga** yetib boradimi?

- **Ha, eng muhim joyda.** Bir xil 8 bitda **nisbiy saqlash** (`rel 8`) `amax`/int8 dan
  **33× kamroq qator-KL** beradi (`5.05e-6` vs `1.70e-4`) va **0 ta top-1 almashinuvi**
  (int8: 0.59 %). Ya'ni "nisbiy — to'g'ri valyuta" degan xulosa modeldan o'tdi.
- **Yo'q, kanal darajasida.** Fisher og'irligi bo'yicha kanal-bitlar taqsimoti (`bound @ 8`)
  uniform nisbiy 8 dan **yutqazdi** (`1.08e-5` vs `5.05e-6`, top-1 0.9961 vs 1.0000).
  Bu **rad etilgan da'vo** — yashirmaymiz: qator darajasidagi taqsimot (WP-13) 99× yutadi,
  kanal darajasida bu og'irlik bilan yutmaydi.
- `bound @ 12` eng aniq (`4.11e-8`, top-1 1.0000), lekin 50 % ko'proq bit bilan.

## 1. Protokol

- Model: repo ichidagi GPT-2, 512 token, `kv_store` ilgagi orqali kvantlangan kesh **haqiqatan**
  ishlatiladi (skorlar undan keyin hisoblanadi).
- **Kalibrlash** — ketma-ketlikning birinchi yarmi (256 token); o'lchov — butun ketma-ketlik.
  Ya'ni taqsimot o'zi baholanadigan qatorlarni **ko'rmagan**.
- Kanaldagi og'irlik: `weight_j = Σ_rows p_j(1−p_j)·q_j²` (Fisher), so'ng
  `b_i = ½log₂(weight) + const` — WP-13 dagi suv quyish formasi, endi **kanallar** bo'yicha.
- Metrikalar: keyingi-token CE loss, top-1 mosligi, qator-KL (chegara valyutasi).

## 2. Natija

| saqlash | o'rtacha bit | loss | Δloss | top-1 moslik | qator-KL |
|---|---|---|---|---|---|
| `int8` (amax/254) | 8.00 | 3.1590 | +0.0010 | 0.9941 | 1.697e-04 |
| **`rel 8`** (nisbiy) | 8.00 | 3.1579 | -0.0001 | **1.0000** | **5.053e-06** |
| `bound @ 8` (Fisher) | 8.00 | 3.1580 | -0.0000 | 0.9961 | 1.084e-05 |
| `bound @ 12` (Fisher) | 12.00 | 3.1580 | +0.0000 | **1.0000** | **4.114e-08** |

Baseline loss `3.1580`.

**O'qish.** `int8` hamma metrikada eng yomon: loss `+0.0010`, 0.59 % top-1 almashinuvi, KL
`1.7e-4`. `rel 8` — **bir xil 8 bit** — KL bo'yicha 33× yaxshi va top-1 ni **umuman buzmaydi**.
Ya'ni `amax` masshtabi pulni **noto'g'ri valyutada** sarflaydi; bu endi model darajasida ham
ko'rindi.

## 3. Rad etilgan da'vo (halol)

`bound @ 8` (kanal bo'yicha Fisher taqsimoti) **uniform nisbiy 8 dan yutqazdi**:

```
row-KL  1.084e-5  vs  5.053e-6      (2.1× yomon)
top-1   0.9961    vs  1.0000        (0.39 % qo'shimcha almashinuv)
```

Sabab (taxmin): Fisher og'irligi `p_j(1−p_j)q_j²` — bu **qator** ning skorga nisbatan
sezgirligi, lekin kanal xatosi ko'p qatorlarga **boshqacha** ta'sir qiladi; 8 bitda `b_min = 4`
chegarasi ko'p kanalni 4 bitga tushirib, yutqazishni keltiradi. WP-13 da taqsimot **aynan KL
o'lchanadigan obyekt** (qator elementi) ustida edi — o'sha yerda 99× yutdi. Kanal darajasi uchun
**to'g'ri sezgirlik** hali topilmagan. Bu — keyingi ish, da'vo emas.

## 4. Qayta chiqarish

```bash
python3 -m experiments.closed_loop.run        # ~5 daqiqa
python3 -m pytest experiments/closed_loop -q  # 6 test
```
