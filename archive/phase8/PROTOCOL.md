# Common measurement protocol (all directions, all formats)

**Author of record** Bekzodjhon · **Version** 1.0 · 2026-12-31
Every number produced under this programme obeys the following, so that results from different
directions are comparable and re-runnable.

1. **Determinism.** Every generator is seeded; the seed is printed with the result. No wall-clock,
   no `random` without a seed, no thread scheduling in the measured path.
2. **Exactness of the instrument.** Error and guarantee checks use integers or `Fraction`; a float
   appears only when a value is *reported*, never when it is *decided*.
3. **Equal conditions.** Same data, same N, same error bound, same entropy coder, same machine,
   same interpreter. A comparison that changes two things at once is not reported.
4. **Guarantee verified, not assumed.** For every coder the claimed bound is checked on **every**
   value; the maximum observed error is reported next to the bound.
5. **Both directions reported.** Bytes/value, max error, and the gap to the best baseline. A loss is
   a result; it is printed as prominently as a win.
6. **Environment recorded.** AMD EPYC 9B14, 4 vCPU, 15 GB, Debian, Python 3.13.15, numpy 2.6.0,
   no GPU. Entropy coder: `lzma` (stdlib), preset 9, identical for all arms.
7. **No claim beyond the measurement.** A win over float32 at one error bound is not a win at every
   error bound; the bound is part of the claim.
