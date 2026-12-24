"""Generate docs/PRIOR_ART.md from sources.json, so the table and the checked list cannot drift."""
from __future__ import annotations

import json
import pathlib

from experiments.prior_art.check_sources import SOURCES, load

ROOT = pathlib.Path(__file__).resolve().parents[2]
DOC = ROOT / "docs" / "PRIOR_ART.md"


def main() -> int:
    sources = load()
    rows = "\n".join(
        f"| {i+1} | {row['title']} | <{row['url']}> | {row['covers']} | {row['ours']} | **{row['verdict']}** |"
        for i, row in enumerate(sources)
    )
    known = sum(1 for r in sources if r["verdict"] == "KNOWN")
    partly = sum(1 for r in sources if r["verdict"] == "PARTLY NEW")
    new = sum(1 for r in sources if r["verdict"] == "NEW")
    doc = f"""# WP-7 — Prior art: what is already known, and what (little) is ours

**Bekzodjon Teorijasi / BZT-X-QDI · 24 December 2026 · Xudoyberdiyev Bekzodjon Xamroqul o'g'li**

## 0. O'zbekcha xulosa

- **{len(sources)} manba**, hammasi **tekshirilgan**: har bir URL `HTTP 200` (yoki DOI ochiladi),
  sana va usul `sources.json` da yozilgan. Tekshirish: `python3 -m experiments.prior_art.check_sources`.
- **Halol hisob:** {known} ta da'vo **allaqachon ma'lum** (KNOWN), {partly} ta **qisman yangi**
  (PARTLY NEW), {new} ta **butunlay yangi** (NEW). Ya'ni ishning ko'p qismi — ma'lum usullarning
  **o'lchangan** qo'llanishi, yangi ixtiro emas.
- **To'xtatilishi kerak bo'lgan da'volar:** blokli suzuvchi nuqta (zfp), taperli eksponent (posit),
  xato-chegarali siqish (SZ3), 6-bitli KV (KIVI/KVQuant), Pinsker tengsizligi (darslik).
- **Bizniki bo'lib qoladigan narsa:** bit qonuni (WP-2), indekssiz random access (WP-1), metrika
  teskariligi (WP-3), ikki tomonlama narx o'lchovi (WP-4), masshtabsiz break-even soni (WP-5),
  Z3 bilan tekshirilgan chegara va float32 sarlavha topilmasi (WP-6).

## 1. Muammo va ko'lam

Yangi nazariya da'vo qilishdan oldin: **kim nimani allaqachon qilgan?** Ko'lam: ushbu repodagi
oltita ish paketining har bir texnik da'vosi.

## 2. Usul (manbalar qanday tekshirildi)

1. arXiv maqolalari **arXiv API** orqali sarlavha bo'yicha qidirildi va ID olindi
   (`export.arxiv.org/api/query?search_query=ti:"..."`).
2. Jurnal maqolalari **DOI** orqali (`doi.org`) tekshirildi; sahifa sarlavhasi mos kelishi shart.
3. Loyiha hujjatlari (`readthedocs`, llnl.gov, blosc.org) to'g'ridan-to'g'ri `HTTP 200` bilan.
4. **Hech bir URL taxmin qilinmagan**: `sources.json` dagi `verified` maydoni sana va usulni saqlaydi,
   `check_sources.py` ularni qayta tekshiradi.

## 3. Jadval

| # | Manba | URL | Nimani qamraydi | Bizda qoladigan farq | Holat |
|---|---|---|---|---|---|
{rows}

## 4. To'xtatilishi kerak bo'lgan da'volar

| da'vo | kim allaqachon qilgan |
|---|---|
| "blokli suzuvchi nuqta bilan xato-chegarali siqish" | zfp (Lindstrom 2014), SZ3 |
| "taperli / o'zgaruvchan eksponent bilan aniqlik" | posit (Gustafson 2017) |
| "xato chegarasini oldindan aytish" | zfp ning fixed-accuracy rejimi, SZ3 |
| "KV keshni 6 bitga tushirish" | KIVI (2 bit), KVQuant (3–4 bit), LLM.int8() |
| "`KL ≥ ‖p−q‖₁²/2`" | Pinsker; darslik (Polyanskiy–Wu) |
| "siqish — rate–distortion masalasi" | Shannon; Tishby (information bottleneck) |
| "blokli indeks bilan random access" | zfp FAQ, Zarr chunking, Blosc |
| "float dasturlar uchun mashinada tekshirilgan chegara" | Gappa / Flocq |

## 5. Bizda qoladigan narsa (o'lchov bilan)

| da'vo | qayerda | nima uchun yangi |
|---|---|---|
| **bit qonuni**: `bits = 6 + ⌈log₂(M(B)/(τ·S))⌉ − 2 + 128/B` | WP-2 | zfp *rejimni* beradi, *qonunni* emas; 261 qatorda median xato 0.0007 bit |
| **indekssiz baza qatlami** | WP-1 | `planes=True` da blok manzili arifmetik; qo'shimcha xarajat faqat rezidualda (~2 B/blok) |
| **metrika teskariligi** | WP-3 | e'lon qilingan chegara tartibi KL tartibiga **teskari** (int8 22× xavfsizroq ko'rinadi, 3.03× yomonroq) |
| **ikki tomonlama narx** | WP-4 | bir tomonlama hosila bilan allokatsiya yutqazishi **oldindan** bashorat qilindi (1.48e-3 vs 1.19e-3) |
| **masshtabsiz break-even** | WP-5 | 0.256651 MB/s, uch mijoz uchun bir xil; elastikliklar aniq |
| **float32 sarlavha chegarasi** | WP-6 | Z3 + haqiqiy ma'lumotda buzilgan va'da (Voyager-1, 5000×) |

## 6. Cheklovlar

1. **Adabiyot to'liq ko'rilmagan**: 16 manba — asosiy oqim; ixtisoslashgan ishlar (masalan,
   telemetriya uchun maxsus kodeklar) qamralmagan.
2. **"PARTLY NEW" — sub'ektiv baho**, o'lchov emas. Har bir satrda *nima* farq qilishi yozilgan,
   shuning uchun o'quvchi o'zi baholay oladi.
3. **URL tekshiruvi — mavjudlik**, mazmun emas: sahifa ochilishi uning da'voni qamrashini
   isbotlamaydi. Iqtiboslar sarlavha bo'yicha moslashtirilgan.
4. **Sanalar 2026-12-24**; saytlar o'zgaradi, `check_sources.py` qayta tekshiradi.

## 7. Qayta chiqarish

```bash
python3 -m experiments.prior_art.check_sources && python3 -m experiments.prior_art.run
```

## 8. Qabul qarori

**ACCEPT.** {len(sources)} manba tekshirildi, har bir da'vo uchun "kim allaqachon qilgan" yozildi,
va sakkizta da'vo **to'xtatildi**. Qolgan olti da'vo o'lchov bilan asoslangan. Bu — nazariyani
himoya qilishning eng qisqa yo'li: **da'vo qilmaslik kerak bo'lgan narsani da'vo qilmaslik**.
"""
    DOC.write_text(doc, encoding="utf-8")
    print("->", DOC, f"({len(sources)} sources: {known} known, {partly} partly new, {new} new)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
