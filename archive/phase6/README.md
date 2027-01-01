# Phase 6 — takum32 sweep harness (reproducibility fix, audit 2026-12-31)

The numbers in `../PHASE6_RESULTS.md` were produced by this harness. During the final audit the
original binary was found to live only in `/tmp` and was lost when the sandbox cleaned it, so the
measurement was not reproducible from the archive. This file restores it.

```bash
git clone --depth 1 https://github.com/takum-arithmetic/libtakum
cd libtakum && ./configure && make -j4 && cd ..
gcc -O2 -std=c11 -o takum_sweep takum_sweep.c -I libtakum libtakum/libtakum.a -lm
./takum_sweep          # ~6.5 min on one core
```

Expected output (2026-12-31): 2 147 483 648 distinct positive values, range 2^-255 … 2^255,
510 octaves, global u = 2^-21, u on [1,2) = 2^-28, M = 2^24, u*M = 8, eta = 0.0863.
