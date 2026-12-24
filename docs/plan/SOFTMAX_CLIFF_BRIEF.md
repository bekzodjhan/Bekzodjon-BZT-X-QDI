# MASTER PROMPT — BZT-R32 vs Softmax Collapse / Precision Cliff (2026)

**Maqsad:** DeepMind (Barron et al., 2026) topgan Softmax Collapse va Softmax Cancellation muammolariga BZT-R32 ni qo‘llab, o‘lchanadigan, deterministik, ochiq natija chiqarish.

**Sana:** 2026-12-23  
**Asos:** https://github.com/bekzodjhan/Bekzodjon-Teoriyasi (bench/, bztx/, impl/)  
**Litsenziya:** MIT (repodagi kabi)

---

## 1. Nima qilish kerak (aniq vazifa)

Softmax / Cross-Entropy dagi **precision cliff** zonasida (`1 − p` juda kichik bo‘lganda) quyidagi formatlarni solishtirish:

| Format     | Bytes | Izoh                          |
|------------|-------|-------------------------------|
| float64    | 8     | Reference (gold)              |
| float32    | 4     | IEEE binary32                 |
| **BZT-R32**| 4     | Repodagi hull + residual      |
| posit32    | 4     | Posit Standard 2022, es=2     |

**Asosiy savol:**  
Logit margin oshganda (cliff yaqinida va undan keyin) target gradient va `1 − p` qanchalik aniq saqlanadi? BZT-R32 float32 ni yengadimi?

### Majburiy o‘lchovlar

1. **Precision cliff joylashuvi**
   - bf16 / fp32 / fp64 uchun nazariy cliff (≈5.5 / 16.6 / 36.7)
   - Har bir formatda `1 − p` relative error vs margin grafigi

2. **Target gradient collapse**
   - Margin = 0 … 40 oralig‘ida target gradient (`q_t − 1`) qachon nolga aylanadi
   - Gradientlar yig‘indisi (sum-to-zero) buzilishi

3. **Cross-entropy residual**
   - `p → 1` bo‘lganda loss va gradient aniqligi (1e5–1e6 sample)

4. **Softmax Cancellation** (distillation)
   - Student ≈ Teacher logitlari bo‘lganda soxta residual gradient miqdori

5. **Throughput va xotira**
   - Encode/decode tezligi (Python reference yetarli, C bo‘lsa yaxshi)

6. **Halol xulosa**
   - Qayerda BZT-R32 aniq yutadi
   - Qayerda teng yoki yutqazadi
   - Softmax Collapse ni to‘liq “tuzatadimi” yoki faqat residual saqlashni yaxshilaydimi

---

## 2. Repodan foydalanish (mavjud kod)

Quyidagilar **to‘g‘ridan-to‘g‘ri foydali**:

- `bench/formats.py` — BZT-R32, float32, float64, posit encode/decode
- `bench/tasks.py` — allaqachon AI residual, telemetry, guidance tasklari bor
- `bench/run.py` + `bench/charts.py` — natija + grafik chiqarish
- `bztx/bzt_float.py` — lossless + lossy float codec
- `bztx/thresholds.py` — threshold / cliff bilan bog‘liq
- `impl/symbolic.py`, `notation.py` — kerak bo‘lsa

**Yangi kod yozish kerak bo‘lgan joylar:**
- Softmax / log-softmax / cross-entropy ni har bir formatda hisoblash (log1p / softplus versiyalari bilan solishtirish)
- Margin bo‘yicha sweep (0 → 40)
- Gradient sum-to-zero tekshiruvi
- DeepMind paper dagi “fixed” versiya bilan solishtirish (ixtiyoriy, lekin kuchli)

---

## 3. Chiqish talablari

1. **Kod**
   - `experiments/softmax_cliff/` papkasi
   - To‘liq deterministik (seed yo‘q yoki fixed)
   - `pytest` testlari (≥10 ta)
   - `python -m experiments.softmax_cliff.run` → JSON + CSV + PNG

2. **PDF hisobot** (ingliz + o‘zbek qisqa xulosa)
   - 1-bet executive summary
   - Jadvallar (cliff joylashuvi, relative error, gradient collapse)
   - Grafiklar
   - “BZT-R32 Softmax Collapse ni tuzatadimi?” savoliga aniq javob
   - Cheklovlar (Python reference, GPU yo‘q va h.k.)

3. **README**
   - Qanday ishga tushirish
   - Asosiy raqamlar
   - DeepMind paper bilan bog‘liqlik

4. **Litsenziya** — MIT

---

## 4. Ish tartibi (tavsiya)

1. `bench/` dagi mavjud BZT-R32 ni o‘qib chiqing.
2. Softmax cliff uchun alohida experiment yozing (margin sweep).
3. Avval float32 vs float64 ni tekshiring (cliff haqiqatan borligini tasdiqlang).
4. Keyin BZT-R32 ni qo‘shing.
5. Natijani PDF + repo ga joylang.
6. Xulosa: “BZT-R32 residual saqlashda float32 dan N marta aniqroq, lekin Softmax kernelini o‘zi tuzatmaydi / tuzatadi” — qaysi biri chiqsa, shuni yozing.

---

## 5. Muvaffaqiyat mezonlari

- [ ] Deterministik, qayta ishlab chiqariladigan
- [ ] float32 da cliff tasdiqlandi
- [ ] BZT-R32 `1−p` da aniq ustunlik ko‘rsatdi (yoki ko‘rsatmadi — ikkalasi ham natija)
- [ ] Gradient sum-to-zero o‘lchandi
- [ ] PDF + ochiq kod
- [ ] Hech qanday umumiy “X% yaxshiroq” da’vo yo‘q — faqat o‘lchangan raqamlar

---

**Eslatma:**  
Agar BZT-R32 Softmax Collapse ni to‘liq tuzatmasa ham, `1−p` residualini float32 dan ancha aniqroq saqlashi allaqachon foydali natija (repodagi bench buni ko‘rsatgan). Shu yo‘nalishda chuqurroq o‘lchash — hozirgi eng to‘g‘ri keyingi qadam.
