# The Bekzodjon bound: what a quantised attention row actually costs

> **Note (2026-12-27).** The leading term is the classical second-order (χ²) expansion of the KL divergence. It is applied and measured here, not newly discovered.

**Xudoyberdiyev Bekzodjon Xamroqul o'g'li nomi bilan · 24 December 2026 · v0.18**

## 0. O'zbekcha xulosa

- **Formula.** `p` — diqqat qatori, `q` — saqlangan nusxasi, `δ_i = p_i − q_i`. U holda

  ```
  KL(p‖q) = Σ_i δ_i²/(2 p_i) + O(δ³)          (chiziqli had yo'qoladi)
  KL(p‖q) ≤ Σ_i δ_i²/p_i      agar |δ_i| ≤ p_i/2
  ```

  Chiziqli had `Σ δ_i = 0` (ikkala qator ham normallashgan) tufayli **yo'qoladi**. Ya'ni har bir
  qiymatning xatosi emas, **xatoning kvadrati, massa `p_i` ga bo'lingan** holda qo'shiladi.
- **Nega eski chegara tartibni teskari qo'yardi.** Absolut chegara (`|p_i − q_i| ≤ u`) `u²·Σ 1/(2p_i)`
  ni va'da qiladi — bu `p_i → 0` da cheksiz, ya'ni **umuman KL va'da bera olmaydi**. Shuning uchun
  `int8` (0.0524) `flat 8` dan (1.178) 22× "xavfsizroq" ko'rinadi, aslida esa KL bo'yicha **1.5×
  yomonroq**.
- **O'lchov (73 728 haqiqiy diqqat qatori, GPT-2, 512 token).** Yangi chegara KL ni **0.1 %**
  aniqlikda oldindan aytadi va qatorlarni **1.0000** rank-korrelyatsiya bilan tartiblaydi; beshta
  saqlashni ham **aynan o'lchangan tartibda** joylashtiradi.
- **Eng aniq saqlash:** `bztd16` (qatorning 16-bitli masofa saqlashi) — `3.15e-5` o'rniga
  **1.40e-7**, ya'ni **226×** yaxshiroq.
- **Halol chegaralar:** yetakchi had — klassik `KL = ½χ² + O(δ³)` (yangi matematika deb da'vo
  qilinmaydi, `docs/PRIOR_ART.md`); 8-bitli pozit `d` uchun juda qo'pol (`4.3e-3`, chegarasi 2.2×
  bo'sh); qator va kalit saqlashlarining bit hisobi bir xil emas.

## 1. Teorema va isbot

`p_i = 1 − d_i`, `q_i = 1 − d'_i`, `δ_i = d'_i − d_i = p_i − q_i`, `t_i = δ_i/p_i`:

```
KL(p‖q) = Σ_i p_i·log(p_i/q_i) = Σ_i p_i·[−log(1 − t_i)]
        = Σ_i p_i·[t_i + t_i²/2 + t_i³/3 + …]
        = Σ_i δ_i  +  Σ_i δ_i²/(2p_i)  +  Σ_i δ_i³/(3p_i²) + …
```

`Σ_i δ_i = Σ p_i − Σ q_i = 0` — **chiziqli had aynan nolga teng**. Qolgani kvadratik. `−log(1−t) ≤ t/(1−t)`
(`0 ≤ t < 1`) va `−log(1−t) = log(1+|t|) ≤ |t|` (`t < 0`) dan `|δ_i| ≤ p_i/2` shartida
`KL ≤ Σ δ_i²/p_i`. ∎

**Massa og'irligi.** Xato `δ` massasi `p_i` bo'lgan elementda `δ²/(2p_i)` turadi: kichik `p_i` da
xato **qimmat**, katta `p_i` da **arzon**. Bu — "absolut xato" tilidan "nisbiy xato" tiliga o'tishning
butun sababi.

## 2. O'lchov: 73 728 qator, beshta saqlash

Katak: o'rtacha KL, chegara bashorati, bashorat/nisbat, qatorlar bo'yicha rank-korrelyatsiya,
saqlash e'lon qila oladigan absolut chegara.

| saqlash | o'lchangan KL | chegara (bashorat) | nisbat | rank-korr | e'lon qilingan absolut chegara |
|---|---|---|---|---|---|
| `bztd16` — 16-bit distance store of the row | 1.402e-07 | 1.518e-07 | 1.082 | 0.9642 | — |
| `flat 8` — keys, tol·span | 3.152e-05 | 3.150e-05 | 0.999 | 1.0000 | 1.1781 |
| `int8` — keys, amax/254 | 4.792e-05 | 4.794e-05 | 1.000 | 1.0000 | 0.0524 |
| `flat 7` — keys, tol·span | 1.269e-04 | 1.269e-04 | 1.001 | 0.9999 | 2.3555 |
| `bztd8` — 8-bit distance store of the row | 4.312e-03 | 9.381e-03 | 2.175 | 0.4347 | — |

**Tartib:** o'lchangan KL bo'yicha `bztd16 < flat 8 < int8 < flat 7 < bztd8`;
chegara bo'yicha **aynan shu tartib** (`order_agrees: true`). Absolut chegara bo'yicha esa
`int8 (0.0524) < flat 8 (1.178) < flat 7 (2.355)` — ya'ni **int8 eng xavfsiz ko'rinadi, aslida
flat 8 dan yomonroq**. Bu — tuzatilgan da'vo: eski "3.10× / 3.03×" raqamlari o'rniga endi
**chegara va o'lchov bir xil tartibda**.

## 3. Nima uchun `bztd16` yutadi

Diqqat qatorida massa bitta elementda: `p_max ≈ 1`, ya'ni `d_max = 1 − p_max` kichik. Masofa
saqlashi `d_max` ni **nisbiy** aniqlikda saqlaydi, shuning uchun uning hissasi
`δ²/(2p_max) ≈ (ρ·d)²/2 → 0`. Qiymat saqlashi esa `p_max` ni absolut aniqlikda saqlaydi va
`δ ≈ u` qoladi: `u²/2` — bu **yo'qolmaydi**. Butun farq shu bitta hadda.

## 4. Halol chegaralar

- **Yetakchi had yangi emas.** `KL = ½χ² + O(δ³)` klassik; bizning hissamiz — normalizatsiya
  tufayli chiziqli hadning yo'qolishi, massa og'irligi, nisbiy-masofa shakli va **o'lchov**.
- **8 bit masofa uchun juda qo'pol:** `bztd8` KL bo'yicha eng yomon (4.3e-3), chegarasi 2.2× bo'sh
  (`|δ| ≤ p/2` sharti 0 % qatorda bajariladi). 16 bit kerak.
- **Bit hisobi teng emas:** kalit saqlashlar har bir *kalit elementiga* 8 bit beradi, qator saqlashi
  har bir *ehtimolga* 16 bit. Taqqoslash "qatorning KL si" darajasida, bit/element darajasida emas.
- **Model:** GPT-2 (repo ichidagi), 512 token, 12 qatlam × 12 bosh; boshqa modelda raqamlar
  siljishi mumkin, tartib esa chegara bilan birga o'lchanadi.

## 5. Qayta chiqarish

```bash
python3 -m experiments.kv_bound.run        # ~6 daqiqa (GPT-2 forward)
python3 -m pytest experiments/kv_bound -q  # 7 test
```
