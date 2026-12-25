# Span qoidasi (WP-15): zarur, lekin yetarli emas

**Xudoyberdiyev Bekzodjon Xamroqul o'g'li · 24 December 2026 · v0.21**

## 0. O'zbekcha xulosa

WP-14b da topilgan qoida: **butun-son bit taqsimoti faqat og'irliklarining `log₂` oralig'i ~1 bitdan
katta bo'lsa harakat qila oladi.** Endi u **bashoratchi** sifatida to'rtta nishonda sinaldi.

| nishon | og'irlik | oraliq (bit) | bit qiymatlari | loss: uniform → taqsimlangan | foyda | top-1 |
|---|---|---|---|---|---|---|
| **qator** (WP-13) | `d²/(2p)` | **13.16** | ko'p | — | **KL 99×** | — |
| kalitlar | `Σ_rows Var_p(q_.c)` | 3.96 | 3 | 3.157929 → 3.158071 | **-0.000142** | 1.0000 → 1.0000 |
| qiymatlar | `(Σ_rows p·v)²` | 7.65 | 5 | 3.158077 → 3.158003 | +0.000074 | 1.0000 → 0.9980 |
| `c_fc` | `‖ustun‖₂` | 2.38 | 3 | 3.157986 → 3.157985 | +0.000002 | 1.0000 → 1.0000 |

**Xulosa (qoida aniqlashtirildi):**

1. **Oraliq — zarur shart.** Kanal darajasida oraliq 0.68 bit edi → taqsimot **isbotlanadigan
   no-op** (WP-14b). Bu yerda uchala nishonda oraliq > 1 bit → taqsimot **harakat qiladi**
   (no-op emas, bit qiymatlari ko'payadi).
2. **Oraliq — yetarli emas.** Kalitlarda 3.96 bit joy bor, lekin taqsimot **yutqazadi**
   (`-0.000142`): `Var_p(q)` — **KL** sezgirligi, **loss** sezgirligi emas.
   Loss butun quyi oqim yakobiani orqali o'tadi.
3. **Qiymatlarda aralash natija:** loss `+0.000074` ga yaxshilanadi, lekin
   top-1 `0.9980` ga tushadi — bir metrikada yutib, boshqasida
   yutqazish. Yashirilmaydi.
4. **`c_fc` da deyarli nol** (`+0.000002`).

## 1. Nega foyda shunchalik kichik

8-bitli **nisbiy** saqlashda model allaqachon deyarli **lossless**: barcha variantlar baseline
loss `3.1580` dan `1e-3` nisbiy chegarada farq qiladi. Ya'ni bu byudjetda
**bo'sh joy deyarli qolmagan**. Taqsimotning katta foydasi (99×) **qator-KL** da o'lchangan —
u yerda obyektning o'zi KL, va masshtab 13 bit.

## 2. Halol chegaralar

- `c_fc` og'irligi `‖ustun‖₂` — **evristika**, hosil qilinmagan (gradient olinmagan).
- Qiymat og'irligi `(Σ p·v)²` — nisbiy xatoning chiziqli qoldig'i; to'liq yakobian emas.
- Bitta model, 512 token, bitta matn; loss farqlari `1e-4` darajasida, ya'ni **shovqinga yaqin**.
- Asosiy xulosa shu sababli **ehtiyotkor**: "oraliq > 1 bit ⇒ harakat bor" (o'lchandi),
  "oraliq > 1 bit ⇒ foyda bor" (**rad etildi**).

## 3. Qayta chiqarish

```bash
python3 -m experiments.span_rule.run        # ~6 daqiqa, 3 nishon
python3 -m pytest experiments/span_rule -q  # 6 test
```
