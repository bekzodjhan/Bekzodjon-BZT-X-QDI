# WP-6 — The bound, machine-checked (and the hypothesis Z3 made me add)

**Bekzodjon Teorijasi / BZT-X-QDI · 24 December 2026 · Xudoyberdiyev Bekzodjon Xamroqul o'g'li**

## 0. O'zbekcha xulosa

- **Z3 isbotladi:** `n = 2^bits − 1` **butun** bo'lsa, `0 ≤ y ≤ n` va `c = round(y)` uchun
  `0 ≤ c ≤ n` va `|c/n − y/n| ≤ 1/(2n)` — ya'ni `|x − x̂| ≤ span/(2n)`. `unsat`, `unknown` emas.
- **Gipoteza yuk ko'taradi:** `n` butunligini olib tashlasam, Z3 **qarshi misol** topdi:
  `n = 3/2, y = 3/2, c = 2` → `c > n`. Teorema shartsiz **noto'g'ri**.
- **Taper (hull) lemma ham isbotlandi:** `k ∈ 1..32`, `m ∈ {2,3,7,15,31}` uchun `unsat`.
- **Kodning o'zida xato topildi:** flat sarlavhasi `lo, hi` ni **float32** saqlaydi. Shuning uchun
  e'lon qilingan `tol·span` chegarasi **har doim ham to'g'ri emas**. Repo ichidagi haqiqiy blok:
  Voyager-1 `VY`, `lo = −16.4`, `span = 5.36e-5`, `tol = 1e-4` → `tol·span = 5.4e-9`,
  haqiqiy xato **2.7e-5** (5000× katta).
- **Tuzatish:** chegara `tol·span + header_slack(lo,hi)`. Yangi funksiyalar
  `flat.header_slack`, `flat.stated_bound`, `flat.bound_reachable`. Endi da'vo **to'g'ri**:
  barcha 6 obyekt × 3 τ × hamma blokda o'lchov chegaradan chiqmaydi (test).

## 1. Muammo va ko'lam

`bztqdi/flat.py` docstringi "`|x − x_hat| ≤ tolerance`" deb va'da qiladi. Savol: bu **isbotlangan**
mi yoki o'lchovga ishonchmi? Ko'lam: flat va hull kodlarining yaxlitlash qadami; float32 sarlavha
ta'siri; CI.

## 2. Ta'riflar, taxminlar, birliklar

| Belgi | Ma'nosi |
|---|---|
| `lo, hi` | blok min/max; `span = hi − lo > 0` |
| `n = 2^bits − 1` | darajalar soni (**butun**, `n ≥ 1`) |
| `y = (x − lo)/span · n` | normallashtirilgan kod |
| `c` | `y` ning eng yaqin butun soni |
| `header_slack` | `max(|f32(lo) − lo|, |f32(hi) − hi|)` |

Birlik: `x, lo, hi, span` — qiymat birligida; `y, n, c` — o'lchamsiz; `tol` — nisbiy (span ga).

**Farazlar (isbot shularga tayanadi):** (H1) `span > 0`; (H2) `n` butun va `n ≥ 1`;
(H3) `x ∈ [lo, hi]`; (H4) yaxlitlash eng yaqin butunga (ties up).

## 3. Lemma va teorema

**Teorema 1 (flat yaxlitlash chegarasi).** (H1)–(H4) da:
(i) `0 ≤ c ≤ n`; (ii) `|c/n − y/n| ≤ 1/(2n)`.

*Isbot (Z3, `unsat`).* `c ≤ y + 1/2 < c + 1` va `c ∈ ℤ` berilgan. `c ≤ y + 1/2` va `y ≤ n` bilan
`c ≤ n + 1/2`; `c` butun bo'lgani uchun `c ≤ n` (H2 shu yerda ishlatiladi). `y ≥ 0` bilan
`c > y − 1/2 ≥ −1/2`; `c` butun → `c ≥ 0`. `|c − y| ≤ 1/2` ni `n` ga bo'lib (ii). ∎

**Qarshi misol (H2 siz).** Z3 modeli: `n = 12337/2`, `y = n`, `c = 6169 > n`.
Ya'ni `n` haqiqiy son bo'lsa, teorema **yolg'on**. `encode_channel` `n = 2**bits − 1` ni ishlatadi,
shuning uchun H2 amalda bajariladi — lekin uni yozib qo'yish shart.

**Teorema 2 (hull taper).** `d ∈ [2^-k, 2^-(k-1))`, `f = d·2^k − 1 ∈ [0,1)`, `q = round(f·2^m)`.
U holda `|d̂ − d| ≤ d·2^-(m+1)`.
*Isbot (Z3, `k ∈ 1..32`, `m ∈ {2,3,7,15,31}` uchun `unsat`).* Teorema 1 ni `y = f·2^m` ga
qo'llaymiz: `|q/2^m − f| ≤ 2^-(m+1)`; ikkala tomonni `2^-k` ga ko'paytirib, `d = (1+f)·2^-k ≥ 2^-k`
ekanini ishlatamiz. ∎ *(To'liq oila uchun `k, m` chekli to'plamda tekshirilgan — cheksiz emas.)*

**Natija (kodning haqiqiy chegarasi).**
`|x − x̂| ≤ span/(2n) + header_slack`. Ikkinchi had **float32 sarlavhadan**: `lo, hi` `f4` da
saqlanadi, ya'ni `header_slack ≤ 2^-24·max(|lo|,|hi|)`.

**PROOF GAP (WP-9 da tuzatildi).** Bu bo'limning dastlabki varianti ikki narsani noto'g'ri
aytgan edi; ikkalasi ham `docs/HEADER_PRECISION.md` da o'lchandi va tuzatildi:

1. **Birliklar.** `encode_channel(tol)` — **absolyut** (`bits = log2(span/tol)`); "va'da"
   sifatida `tol·span` (nisbiy) ko'rsatilgan edi. Voyager `VY` blokida farq **1.9e4×**, va
   shu sababli blok "5000× buzilgan" ko'rinadi — aslida u `tol = 1e-4` ni bajaradi.
2. **Konstanta.** Header haddi `|δlo| + |δ(hi−lo)|`, `max(|δlo|,|δhi|)` emas. Eski ifoda
   teorema emas: qarama-qarshi yumaloqlashda **3× gacha** kam ko'rsatadi (korpusda 50% blok,
   maks. 2.72×), garchi o'lchovda hech qachon buzilmagan bo'lsa ham.

`stated_bound` endi aniq chegarani qaytaradi; `bound_reachable` **absolyut** `tol` bo'yicha
javob beradi. Float32 semantikasi bo'yicha formal (mashinada) isbot hali yo'q — bu ochiq qoladi
(`SYNTHESIS` §7.5), lekin endi *noto'g'ri* chegara emas, balki *isbotsiz to'g'ri* chegara.

## 4. Kod

| Fayl | Nima |
|---|---|
| `proofs/round_bound.py` | Z3: Teorema 1, qarshi misol, Teorema 2 oilasi, yolg'on da'vo testi |
| `bztqdi/flat.py` | `header_slack`, `stated_bound`, `bound_reachable` |
| `experiments/formal/tests/test_formal.py` | 6 test (Z3 + kod) |
| `.github/workflows/ci.yml` | `python -m proofs.round_bound` qadami |

## 5. Testlar

`python3 -m pytest experiments/formal -q` → **6 passed**. `python3 -m proofs.round_bound` → **PROOF OK**.

| Test | Da'vo |
|---|---|
| `test_z3_proof_passes` | hamma da'vo `unsat`, yolg'on da'vo `sat` |
| `test_integrality_hypothesis_is_load_bearing` | H2 siz `sat` + qarshi misol |
| `test_taper_lemma_is_proved` | hull taper `unsat` |
| `test_codec_meets_the_stated_bound_on_every_block` | 6 obyekt × 3 τ × hamma blok |
| `test_naive_bound_fails_on_a_real_block` | Voyager-1 `VY` bloki: `tol·span` yolg'on |
| `test_header_slack_is_what_the_header_costs` | doimiy blok: 0 bit, xato = sarlavha |

## 6. Baseline bilan taqqoslash, xom raqamlar

| holat | `lo` | `span` | `tol·span` | haqiqiy xato | `stated_bound` |
|---|---|---|---|---|---|
| sintetik, ofsetsiz | 0 | 1 | 9.95e-4 | 4.79e-4 | 5.0e-4 |
| sintetik, `lo = 1e6` | 1e6 | 1 | 9.85e-4 | **9.96e-3** | 6.3e-2 |
| Voyager-1 `VY` @1e-4 | −16.4 | 5.36e-5 | 5.36e-9 | **2.71e-5** | 2.77e-5 |

Uchinchi qator — repo ichidagi haqiqiy ma'lumot; `bound_reachable(...) = False`.

## 7. Cheklovlar — qayerda tugaydi

1. **`header_slack` isbotsiz** (PROOF GAP) — endi aniq ifoda + korpus sanoqi, lekin float32
   semantikasi bo'yicha mashina isboti yo'q.
2. **Teorema 2 chekli `k, m` to'plamida** tekshirilgan, umumiy holda emas.
3. **NaN/inf** kirmaydi: `encode_channel` ularni rad etadi (`test_flat_refuses_non_finite_values`).
4. **`clip < 1`** rejimida chegara faqat `clip` ulushi uchun — u boshqa da'vo.
5. **`B > 255`** `uint8 count` tufayli rad etiladi — format chegarasi, isbot emas.
6. **Float64 ichki arifmetika** `O(2^-53)` — baholangan, isbotlanmagan.

## 8. Qayta chiqarish

```bash
pip install z3-solver && python -m proofs.round_bound && python -m pytest experiments/formal -q
```

## 9. Qabul qarori

**ACCEPT with a correction.** Teorema 1 va 2 Z3 da isbotlandi; H2 (n butun) qarshi misol bilan
asoslandi; kodning da'vosi tuzatildi (`tol·span` → `tol·span + header_slack`) va yangi chegara
o'lchovda buzilmaydi. **Bir da'vo RAD ETILDI:** "`|x − x̂| ≤ tol·span` har doim" — float32
sarlavha tufayli noto'g'ri; u testda qarshi misol sifatida qulflandi.
