# Bayt jadvali (WP-24): haqiqiy bit hisobi va fayl narxi

**Xudoyberdiyev Bekzodjon Xamroqul o'g'li · 24 December 2026 · v0.29, v0.31 da yopildi**

## 0. Ikki tuzatish (muhim, birinchi o'rinda)

**Birinchi tuzatish.** Oldingi hisobotlarda "4 bit" deb atalgan saqlash aslida **5 bit** edi:
`store_relative_signed(x, b)` har oktavada `2^b` sath beradi **va alohida belgi** — ya'ni `b + 1`
bit. Shuning uchun:

> **WP-13 … WP-23 dagi barcha "b bit" — mantissa bitlari; to'liq kenglik `b + 1`.**

**Ikkinchi tuzatish.** O'sha to'liq kengliklarda ham har elementning **eksponentasi** bepul
hisoblangan: `store_relative` qiymatni `(2^b + idx) / 2^b * 2^e` ko'rinishida tiklaydi va `e` ni
hech kim yozmagan. Posit o'z rejimi va eksponentasini so'z ichida to'laydi, prefiks kod ham bepul
emas. Ya'ni "4 bitli saqlash" aslida `belgi + mantissa + eksponenta`.

`experiments/byte_table/packed_rel.py` saqlashni **haqiqiy baytlarga** yozadi va qayta o'qiydi:

```
har 64-element vektorga:  8 bit bazaviy eksponenta + 3 bit eksponenta kengligi E
har elementga:            1 belgi + E eksponenta siljishi + (b + 1) mantissa
```

`idx == 2^b` — yaxlitlashning oxirgi nuqtasi; uni mantissada saqlash elementga bitta bit turadi va
tiklashni `store_relative_signed` bilan **bit-bir xil** qiladi. Shu sabab perplexity va top-1
ustunlari taqqoslanadigan bo'lib qoladi: faqat o'lcham ustuni o'zgaradi.

| format | bitlar |
|---|---|
| `float16` | 1 belgi + 10 mantissa + 5 eksponenta = **16** |
| `amax` int8 | 1 belgi + 7 sath, har kanalga bitta fp16 masshtab = **8.02** |
| `rel` B, model | `1 + b` + har 64-element vektorga bitta fp16 masshtab = **b + 1.25** |
| `rel` B, fayl | `1 + (b + 1) + 5` + sarlavha (11 bit / 64) ≈ **b + 7** |
| `token` B, model | shu, `b_t` probe og'irligidan, pol 2 = **mean(b_t) + 1.25** |

## 1. Mahsulot jadvali (ALICE, 663 token, baseline ppl 23.074)

| format | bit/element | bayt | fp16 ga nisbatan | perplexity | nisbat | top-1 | qanday |
|---|---|---|---|---|---|---|---|
| `amax 8 total` | 8.02 | 1.003 | 50.2 % | 23.105 | ×1.001 | 0.9849 | arifmetika |
| `rel 8 total` | 8.25 | 1.031 | 51.6 % | 23.077 | ×1.000 | 0.9940 | arifmetika |
| `rel 5 total` | 5.25 | 0.656 | 32.8 % | 23.066 | ×1.000 | 0.9744 | arifmetika |
| `token 5 total` | 5.25 | 0.656 | 32.8 % | 23.068 | ×1.000 | 0.9894 | arifmetika |
| `rel 4 total` | 4.25 | 0.531 | 26.6 % | 23.193 | ×1.005 | 0.9653 | arifmetika |
| `token 4 total` | 4.25 | 0.531 | 26.6 % | 23.162 | ×1.004 | 0.9578 | arifmetika |
| `rel 4 total` packed | **10.25** | 1.281 | 64.1 % | 23.193 | ×1.005 | 0.9653 | fayl |
| `rel 5 total` packed | **11.25** | 1.406 | 70.3 % | 23.066 | ×1.000 | 0.9744 | fayl |
| `rel 8 total` packed | **14.25** | 1.781 | 89.1 % | 23.077 | ×1.000 | 0.9940 | fayl |

"Fayl" ustuni — `len(buf) * 8 / elementlar`, o'lchangan eksponenta kengligi barcha qatlamlarda
`E = 5`. "Arifmetika" ustuni — model: eksponenta bepul, shuning uchun u fayl o'lchami emas.

## 2. To'rt xulosa

1. **Eksponenta — elementga olti bit, va hech kim uni to'lamagan.** Faylda nisbiy saqlash
   `b + 7` bit turadi: 4-bitli 10.25, 5-bitli 11.25, 8-bitli 14.25.
2. **Saqlash formati sifatida nisbiy saqlash int8 dan yutqazadi.** int8 — 8.02 bit, top-1
   `0.9849`; `rel` ga `0.9653` uchun 10.25 bit kerak. int8 da eksponenta maydoni yo'q, ya'ni uning
   arifmetik kengligi — fayl kengligi. Ikkala ustun ham entropiya kodlashsiz, taqqoslash simmetrik.
3. **Nima saqlanadi — chegara, mahsulot emas.** WP-24 ning "5.25 bit int8 dan yaxshi" sarlavhasi
   bekor; unga qurilgan har qanday xotira da'vosi ham. Valyuta teng *modellashtirilgan* bitda KL da
   yutadi — bu chegara haqidagi gap.
4. **"4 bit" oynasi 5.25 bit oynasi edi.** Model qatorlariga to'g'ri; faylga aloqasi yo'q, chunki
   har bir packed qator 10 bitdan qimmat.

## 3. Amaliy tavsiya (yangilangan)

```
fp16    → 2.00 B/element,                              top-1 1.0000
int8    → 1.00 B (8.02 bit),                           top-1 0.9849   # eng arzon oqilona variant
rel 8   → 1.03 B (52 %) model / 1.78 B (89 %) fayl,    top-1 0.9940
token 5 → 0.66 B (33 %) model,                         top-1 0.9894
rel 4   → 0.53 B (27 %) model / 1.28 B (64 %) fayl,    top-1 0.9653
```

Ya'ni **xotira bo'yicha int8 dan arzon ishlaydigan nisbiy saqlash yo'q**; nisbiy saqlashning
qiymati — bir xil *modellashtirilgan* bitda kamroq KL, ya'ni nazariy chegara, mahsulot emas.

## 4. Halol chegaralar

- Bitta model, bitta ketma-ketlik (ALICE), bitta probe; ALICE_LONG da raqamlar biroz boshqacha
  (WP-20: +0.2 punkt).
- Bit hisobi **amortizatsiyalangan masshtabni** o'z ichiga oladi (vektor uchun bitta fp16); real
  fayl sarlavhasi ham qo'shildi (11 bit / 64 element).
- Entropiya kodlash **qo'llanilmagan**: ikkala tomonda ham xom, qat'iy kenglikli oqim. LZMA yoki
  brotli ikkalasini ham kichraytiradi; bu jadval o'sha bosqichsiz taqqoslaydi, chunki int8 ning
  kengligi ham aynan sakkiz bit.
- `E = 5` — o'lchangan qiymat, tanlangan parametr emas: kalit vektorlarida eksponenta siljishi
  32 oktavagacha yetadi. Boshqa ma'lumotda kenglik boshqacha bo'ladi, shuning uchun format uni
  har vektor uchun sarlavhada yozadi.
- Perplexity hamma qatorda `×1.000…×1.005` — farq **qaror barqarorligida**, ehtimollikda emas.

## 5. Qayta chiqarish

```bash
# 548 MB og'irliklar, repoda yo'q
mkdir -p data/gpt2 && for f in model.safetensors vocab.json merges.txt; do
  curl -sSL -o data/gpt2/$f https://huggingface.co/gpt2/resolve/main/$f; done
python3 -m experiments.byte_table.run       # 9 qator, bitta fayl: results/byte_table.json
python3 -m pytest experiments/byte_table -q # 10 test
```

Bitta natija fayli — bitta ishlab chiqaruvchi: 5-bitli qatorlar ham `run.py` ichida, alohida
`add_5bit` skripti yo'q.
