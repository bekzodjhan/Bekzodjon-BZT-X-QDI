# Pastdarajali byudjet (WP-16): valyuta qayerda ajralib chiqadi

**Xudoyberdiyev Bekzodjon Xamroqul o'g'li · 24 December 2026 · v0.22**

## 0. O'zbekcha xulosa

8 bitda model **lossless** (WP-14b) — shuning uchun taqsimotning kuchi ko'rinmasdi. Byudjetni
tushirdik: **8 → 6 → 4 bit**.

| bit | saqlash | loss | Δloss | top-1 moslik | qator-KL |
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

Baseline loss `3.1580`.

1. **`amax` yiqiladi.** 4 bitda: Δloss **+0.2732**, top-1 **0.7402** (26 % almashinuv!), KL
   `2.45e-1`. 6 bitda ham `+0.0137`, 5.5 % almashinuv. `amax` — bu **int8 oilasi**, va u past
   byudjetda ishlamaydi.
2. **`rel` (nisbiy) sekin buziladi.** 4 bitda ham Δloss `−0.0022` (amalda nol), top-1 `0.9785`,
   KL `1.28e-3` — `amax` dan **190×** yaxshi KL.
3. **`alloc` 4 bitda **yutadi**.** Bir xil o'rtacha byudjetda top-1 `0.9883` vs `0.9785`:
   almashinuv **1.17 % vs 2.15 %** — **1.8× kam**. 6 bitda Δloss `+0.0004` vs `+0.0010`
   (**2.5×** yaxshi).
4. **8 bitda `alloc` ≈ `rel`** — oraliq 3.96 bit, joy yo'q (WP-15 bashorati **tasdiqlandi**).

## 1. Nima uchun aynan shunday

- `amax` absolut masshtab: kichik elementlarda nisbiy xato ulkan → KL `δ²/(2p)` portlaydi.
- `rel` har bir elementga nisbiy aniqlik beradi — bu chegara valyutasi bilan bir xil shakl.
- `alloc` esa o'sha valyutani **kanallar bo'yicha** taqsimlaydi: `Var_p(q_.c)` katta kanal ko'proq
  bit oladi. Past byudjetda farq ko'rinadi, yuqorida — yo'q.

## 2. Muhim kuzatuv: KL proksisi kamaytirib ko'rsatadi

4 bitda `alloc` va `rel` ning qator-KL si deyarli bir xil (`1.218e-3` vs `1.281e-3`, 5 % farq), lekin
**top-1 almashinuvi ikki baravar kam**. Ya'ni KL — foydani **kamaytirib** ko'rsatadigan proksi;
yakuniy metrika (top-1, loss) muhimroq. Bu ham yozib qo'yiladi.

## 3. Halol chegaralar

- 4 bitda `rel` ning Δloss i **manfiy** (`−0.0022`) — bu shovqin, yaxshilanish emas; 512 tokenli
  bitta matnda loss farqi `1e-3` atrofida.
- Bitta model, bitta matn, kalibrlash birinchi 256 token.
- `alloc` ning afzalligi **top-1 da 1.8×**, loss da 2.5× (6 bit) — katta emas, lekin izchil.

## 4. Qayta chiqarish

```bash
python3 -m experiments.low_budget.run        # ~7 daqiqa, 3 byudjet × 3 saqlash
python3 -m pytest experiments/low_budget -q  # 7 test
```
