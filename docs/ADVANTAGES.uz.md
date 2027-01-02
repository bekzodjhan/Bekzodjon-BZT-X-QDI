# Bekzodjon-BZT-X-QDI — O'lchangan ustunliklar — va ular qayerda o'rinli emas

> Quantisation and data-integrity work

Author: **Bekzodjhan** · 1 January 2027 · version 1.0

## Har bir yo'nalish, alohida qator

Quyidagi har bir raqam shu faylda keltirilgan buyruq bilan, manba ustunida ko'rsatilgan to'plamda olingan. Hech bir raqam ortida fayl turmagan da'vodan ko'chirilmagan. **loss** deb belgilangan qator — baza yaxshiroq bo'lgan yo'nalish; bunday qatorlar jadvalda qoladi, chunki faqat yutuqlarni sanaydigan hisobot bilan qaror qabul qilib bo'lmaydi.

| Yo'nalish | Bizniki | Baza | Nisbat | Xulosa | Manba |
|---|---|---|---|---|---|
| Da'volar intizomi / Claim discipline | `1 0 da'vo, har biri holat bilan` | `-` | - | **yutuq** | `CLAIMS.md` |
| int8 ~8.02 bitda paritet / int8 parity at ~8.02 bits | `0.9834` | `0.9849 (micro-float e=3 m=4)` | 0.9985x | **durang** | `docs/PACKED_FORMAT.md` v0.30 |
| Perpleksiya ko'rligi / Perplexity is blind below ~6 bits | `top-1 0.0468` | `ppl ~x1.0` | - | **yutuq** | `docs/PACKED_FORMAT.md` v0.30 §2 |

### Nisbatni qanday o'qish kerak

Xato nisbati uchun `nisbat = baza_xatosi / bizning_xato`, ya'ni `> 1` — biz aniqroq. Narx yoki hajm nisbati uchun `nisbat = baza_narxi / bizning_narx`, ya'ni `> 1` — biz arzonroq; shuning uchun siqish qatori `26.48 / 31.24 = 0.85` deb o'qiladi, ya'ni biz **ko'proq** bit sarflaymiz va yutqazamiz. Har bir qatorda yo'nalish yozilgan, shuning uchun nisbatni teskari o'qib bo'lmaydi.

## Formulalar — qo'lda qayta hisoblash uchun

```
max_abs      = max_i |decode(encode(x_i)) - x_i|
mean_abs     = (1/n) * sum_i |decode(encode(x_i)) - x_i|
rel_err      = |x_hat - x| / |x|
agree_rate   = agree / (agree + differ)
bits_per_value = total_bits / n_values
ns_per_op    = elapsed_nanoseconds / n_operations
ratio        = baseline_metric / our_metric     (direction stated per row)
```

`n = 400` values unless the source column says otherwise. The 400 values are drawn log-uniformly
from the stated domain, and every codec sees the same 400 values in the same order.


## Qayta yugurish

```bash
python3 -m pytest
python3 tools/verify/scan_claims.py .
```

