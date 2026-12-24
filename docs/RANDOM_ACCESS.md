# WP-1 — Random access: the hull code gets it, and it costs 0.13 % of the bits

**Bekzodjon Teorijasi / BZT-X-QDI · 24 December 2026 · Xudoyberdiyev Bekzodjon Xamroqul o'g'li**

## 0. O'zbekcha xulosa

- **Muammo:** `docs/BZT_LEDGER_REPORT.md` §5, 5-band — "random access yo'q". Endi bor.
- **Baza qatlami indeks talab qilmaydi:** blokning bitlari sarlavhadan (`n`, `block`, `bits`,
  `planes`) hisoblanadi. Bu — formatning xossasi, qo'shimcha bayt emas.
- **Qoldiq qatlami indeks talab qiladi:** v2 da qoldiqlar blok bo'yicha guruhlanadi, har chunk
  oldiga uzunlik varinti qo'yiladi. Narx: **+2 bayt/blok**, jami **+0.134 % bit** (102 kanal),
  **4 qatorda esa v2 kichikroq** (blok-nisbiy indekslar qisqaroq varint beradi).
- **Aniqlik:** 102 oqim × barcha bloklar va 68 flat oqimi — **bitta ham farq yo'q**
  (`np.array_equal`, bayt emas, qiymat darajasida).
- **Foyda o'lchandi, yashirilmadi:** uzun kanalda (`n ≥ 20 000`) blok o'qish to'liq dekodning
  **17.8 %** i; qisqa kanalda (`n < 2 000`) **106.6 %** — ya'ni sekinroq, chunki blok soni 1–2.
- **Donadorlik narxi:** OMNI2 da blok 128 → 8192 orasida **0.98 bit/qiymat** (15.00 → 14.02),
  evaziga o'qiladigan oqim **1.0 % → 9.4 %**. Bir bit — o'n barobar nozik kirish.

## 1. Muammo va ko'lam

Arxiv o'quvchisi bitta namunani so'raydi va butun obyektni ochishga majbur bo'ladi: `BZT_LEDGER_REPORT`
§5 buni kodekning arxivda ishlatilmasligining sababi deb yozgan. Bu ish paketi shu bandni yopadi:
format o'zgarmaydi (v1 muzlatilgan), **v2 qo'shiladi**, va v1 uchun ham blok o'qish yo'li beriladi.

Ko'lam: `bztqdi/twolayer.py` (hull kod) va `bztqdi/flat.py` (flat rejim). Konteyner (`container.py`)
bu ish paketida o'zgarmaydi — u v1 oqimlarini o'raydi va shunday qoladi.

## 2. Ta'riflar, taxminlar, birliklar

| Atama | Ma'nosi |
|---|---|
| `n` | kanaldagi qiymatlar soni |
| `block` | blok o'lchami (qiymatda), sarlavhada saqlanadi |
| `nblocks` | `ceil(n / block)` |
| `width` | `1 + 5 + mbits` — tomon biti + eksponent + mantissa, bitda |
| `touched` | bitta blokni qaytarish uchun o'qilishi shart bo'lgan baytlar / oqim uzunligi |
| `reader_ratio` | `BlockReader.block(i)` vaqti / to'liq dekod vaqti (median, barcha bloklar) |

Taxminlar: oqim xotirada (fayl I/O o'lchanmagan); `planes=True` — v1 standart tartibi; o'lchov
bitta mashinada, Python 3.x, numpy (versiyalar CI da qulflangan).

## 3. Teorema yoki model

**Lemma 1 (baza qatlami).** `planes=True` bo'lsa, `i`-blokning bitlari `width` ta uzluksiz
oraliqda yotadi: har `p ∈ [0, width)` uchun `[p·n + i·block, p·n + i·block + min(block, n−i·block))`.
Demak blokni o'qish uchun `width · ceil(block/8)` bayt yetarli va indeks shart emas.
*Isbot:* `_pack_bits` tekis massivni avval `(width, n)` matritsaga yoyadi, keyin tekislaydi;
shuning uchun har bir bit-tekislik uzunligi `n`, va blok — har tekislikda uzluksiz kesim. ∎

**Lemma 2 (indeks narxi).** v2 da qo'shimcha baytlar `Σ_i varint(|chunk_i|) + Σ_i varint(count_i)`
ga teng, ya'ni `≤ 2·nblocks` agar chunk uzunligi va soni 127 dan kichik bo'lsa. O'lchovda
`+2.00` bayt/blok (median) — lemma bilan mos.

**Chegara (PROOF GAP).** v1 uchun blok o'qish `O(nres)` — saralangan varint ro'yxatini boshidan
yurish kerak, chunki indeks yo'q. Buni `O(1)` ga tushirish uchun format o'zgarishi kerak (v2 —
aynan shu). v2 da esa chunk chegarasi indeksdan olinadi, ya'ni `O(chunk)`.

## 4. Kod

| Fayl | Nima |
|---|---|
| `bztqdi/blockindex.py` | `parse`, `BlockReader`, `decode_block`, `encode_indexed`, `decode_indexed`, `flat_decode_block` |
| `experiments/random_access/run.py` | o'lchov skripti (102 kanal + 68 flat oqimi) |
| `experiments/random_access/tests/test_random_access.py` | 15 test |

Etalon yo'l: `decode_block(blob, i)` — har chaqiruvda sarlavhani qayta o'qiydi (v1 da qoldiq
ro'yxatini ham). Arxiv yo'li: `BlockReader(blob)` — bir marta o'qiydi, keyin `reader.block(i)`.
Ikkalasi ham to'liq dekod bilan **bayt-bir xil** natija beradi (test bilan qulflangan).

## 5. Testlar

`python3 -m pytest experiments/random_access -q` → **15 passed**. Qulflangan da'volar:

| Test | Da'vo |
|---|---|
| `test_v1_bytes_are_unchanged` | indeks o'chiq rejim v1 baytlarini yozadi (60 sha256 hash) |
| `test_v2_values_equal_v1` | v2 va v1 qiymatlari aynan bir xil (3 obyekt) |
| `test_every_block_read_matches_full_decode` | har blok, v1 va v2, to'liq dekodning kesimi bilan aynan |
| `test_flat_block_read_matches_full_decode` | flat ham blok-bo'yicha aynan (64 va 128) |
| `test_broken_index_raises` | buzilgan uzunlik, buzilgan `count`, chetdan tashqari ofset → `ValueError` |
| `test_block_index_out_of_range_raises` | `-1` va `nblocks` → `ValueError` |
| `test_truncated_stream_raises` | kesilgan oqim va buzuq MAGIC → `ValueError` |
| `test_crc_catches_a_corrupted_base_byte` | `verify_crc=True` va to'liq dekod bit buzilishini rad etadi |
| `test_index_cost_is_pinned` | `+2` bayt/blok, `+0.134 %` bit |
| `test_access_granularity_costs_bits` | OMNI2: 128 → 1.0 % o'qish, 8192 → 9.4 %; narx 0.98 bit |
| `test_long_stream_read_is_cheaper_than_full_decode` | `n ≥ 20 000` da o'qish < 50 % va oqim < 15 % |

## 6. Baseline bilan taqqoslash, xom raqamlar

**Narx (102 kanal, 6 obyekt × 3 talab):**

| ko'rsatkich | qiymat | fayl |
|---|---|---|
| v1 jami bit/qiymat | 1338.090 | `results/random_access.csv` |
| v2 jami bit/qiymat | 1339.887 | o'sha |
| indeks narxi | **+0.134 %** | `results/summary.json` |
| indeks bayt/blok (median) | **+2.00** | o'sha |
| v2 kichikroq bo'lgan qatorlar | 4 / 102 | `results/random_access.csv` |

**Tezlik (oqim uzunligi bo'yicha):**

| guruh | qatorlar | `reader_ratio` (median) | `touched` v2 (median) |
|---|---|---|---|
| `n ≥ 20 000` | 12 | **17.8 %** | 18.7 % |
| `2 000 ≤ n < 20 000` | 36 | 75.0 % | 82.2 % |
| `n < 2 000` | 54 | **106.6 %** (sekinroq) | 66.6 % |

**Donadorlik narxi (real ma'lumot, `tol = 1e-3`, `bits = 14`):**

| object | channel | block | blocks | v1 bits | v2 bits | index B/block | stream read | read time |
|---|---|---|---|---|---|---|---|---|
| OMNI2 | V_sw | 128 | 680 | 15.00 | 15.13 | +2.00 | 1.0 % | 3.1 % |
| OMNI2 | V_sw | 512 | 170 | 14.25 | 14.29 | +2.00 | 0.8 % | 6.0 % |
| OMNI2 | V_sw | 2048 | 43 | 14.07 | 14.08 | +2.00 | 2.4 % | 7.2 % |
| OMNI2 | V_sw | 8192 | 11 | 14.02 | 14.02 | +2.00 | 9.4 % | 4.9 % |
| ISS | X | 128 | 68 | 15.05 | 15.18 | +2.00 | 2.3 % | 32.1 % |
| ISS | X | 512 | 17 | 14.29 | 14.33 | +2.00 | 6.1 % | 43.7 % |
| ISS | X | 2048 | 5 | 14.12 | 14.13 | +2.00 | 23.6 % | 57.1 % |
| ISS | X | 8192 | 2 | 14.07 | 14.08 | +2.00 | 94.4 % | 80.1 % |
| GOES16 | X | 128 | 12 | 15.32 | 15.46 | +2.00 | 9.4 % | 75.6 % |
| GOES16 | X | 512 | 3 | 14.52 | 14.56 | +2.00 | 35.0 % | 109.6 % |
| GOES16 | X | 2048 | 1 | 14.35 | 14.36 | +2.00 | 139.2 % | 126.6 % |
| GOES16 | X | 8192 | 1 | 14.35 | 14.36 | +2.00 | 555.0 % | 114.5 % |

**flat:** indeks kerak emas — blok allaqachon uzluksiz. 68 oqimda o'qish to'liq dekodning
**16.0 %** i (median), eng yomon **23.0 %**.

## 7. Cheklovlar — qayerda tugaydi

1. **Blok soni 1–2 bo'lsa random access ma'nosiz.** Qidiruv zichlik uchun katta blok tanlaydi
   (median `nblocks = 2`), shuning uchun 54 qatorda o'qish to'liq dekoddan **sekinroq**.
2. **Donadorlik bitga tushadi:** OMNI2 da 128 va 8192 orasida 0.98 bit/qiymat.
3. **CRC butun oqimniki.** `verify_crc=True` butun oqimni o'qiydi — ya'ni tejam yo'qoladi.
   Blok o'qish sukut bo'yicha CRC tekshirmaydi; bu hujjatlashtirilgan, yashirilmagan.
4. **Konteyner v2 ni hali yozmaydi.** `container.py` v1 oqimlarini o'raydi; v2 konteynerga
   ulash — keyingi ish.
5. **Xotira:** `BlockReader` v1 da butun qoldiq jadvalini xotirada saqlaydi (`12·nres` bayt).

## 8. Qayta chiqarish

```bash
python3 -m experiments.random_access.run && python3 -m pytest experiments/random_access -q
```

## 9. Qabul qarori

**ACCEPT, bir shart bilan:** format darajasida random access bajarildi (narx +0.13 % bit,
aniqlik 100 %), lekin **tezlik yutug'i faqat uzun oqimlarda** (`n ≥ 20 000` da 5.6× tez).
Qisqa kanallarda u sekinroq — shuning uchun `BlockReader` ni faqat `nblocks ≥ 8` bo'lganda
ishlatish tavsiya etiladi; bu shart hujjatda va testda yozilgan.
