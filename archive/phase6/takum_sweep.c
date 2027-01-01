/* Phase 6 harness — sweep every positive takum32 code through the reference implementation.
 *
 * Build:  git clone --depth 1 https://github.com/takum-arithmetic/libtakum
 *         cd libtakum && ./configure && make -j4
 *         gcc -O2 -std=c11 -o takum_sweep takum_sweep.c -I libtakum libtakum/libtakum.a -lm
 * Run:    ./takum_sweep          (~6.5 min, one core)
 *
 * Reported: distinct finite values, range, global u, u on [1,2) and [2^32,2^33), exact integers,
 * M (prefix of exactly representable integers), eta, and the distance from the global frontier.
 */
#include <stdio.h>
#include <stdint.h>
#include <math.h>
#include <string.h>
#include "takum.h"

#define MAXINT (1u << 25)
static unsigned char seen[MAXINT];

int main(void) {
    memset(seen, 0, sizeof seen);
    double prev = 0.0, maxu = 0.0, umax_at = 0.0;
    double vmin_pos = 0.0, vmax = 0.0;
    uint64_t distinct = 0, ints = 0, have = 0;
    double u_1 = 0.0;     uint64_t n_1 = 0;
    double u_big = 0.0;   uint64_t n_big = 0;

    for (uint64_t c = 0; c < 0x80000000ULL; ++c) {
        double v = takum32_to_float64((takum32)c);
        if (!isfinite(v)) continue;
        if (!have) { have = 1; distinct = 1; prev = v; continue; }
        if (v > prev) {
            distinct++;
            if (prev > 0) {
                double gap = (v - prev) / (2.0 * prev);
                if (gap > maxu) { maxu = gap; umax_at = prev; }
                if (prev >= 1.0 && prev < 2.0) { if (gap > u_1) u_1 = gap; n_1++; }
                if (prev >= 4294967296.0 && prev < 8589934592.0) { if (gap > u_big) u_big = gap; n_big++; }
            }
            prev = v;
        }
        if (v > 0 && (vmin_pos == 0.0 || v < vmin_pos)) vmin_pos = v;
        if (v > vmax) vmax = v;
        if (v >= 1.0 && v < (double)MAXINT && v == floor(v)) {
            unsigned long k = (unsigned long)v;
            if (!seen[k]) { seen[k] = 1; ints++; }
        }
    }
    uint64_t M = 0;
    while (M + 1 < MAXINT && seen[M + 1]) M++;

    double dE = log2(vmax) - log2(vmin_pos);
    double N = 2.0 * (double)distinct + 1.0;
    double eta = (dE * log(2.0) / (2.0 * maxu)) / N;
    double u_frontier = dE * log(2.0) / (2.0 * N);

    printf("takum32 - full positive sweep, reference implementation libtakum\n");
    printf("  distinct finite values (positive) : %llu\n", (unsigned long long)distinct);
    printf("  total finite codes incl. sign     : %.0f of 2^32 = %.4f%%\n", N, 100.0 * N / 4294967296.0);
    printf("  smallest positive value           : %.6e  (2^%.2f)\n", vmin_pos, log2(vmin_pos));
    printf("  largest value                     : %.6e  (2^%.2f)\n", vmax, log2(vmax));
    printf("  octaves covered                   : %.2f\n", dE);
    printf("  global u = max rel. half-gap      : %.6e = 2^-%.3f  (at %.4e)\n", maxu, -log2(maxu), umax_at);
    printf("  u on [1,2)                        : %.6e = 2^-%.3f   (%llu codes)\n", u_1, -log2(u_1), (unsigned long long)n_1);
    printf("  u on [2^32,2^33)                  : %.6e = 2^-%.3f   (%llu codes)\n", u_big, -log2(u_big), (unsigned long long)n_big);
    printf("  integers exact / prefix M         : %llu / %llu = 2^%.3f\n", (unsigned long long)ints,
           (unsigned long long)M, log2((double)M));
    printf("  u * M                             : %.3f\n", maxu * (double)M);
    printf("  eta (pure relative, global u)     : %.4f  -> headroom %.4f bits\n", eta, -log2(eta));
    printf("  best possible global u for this N : %.6e = 2^-%.3f  (frontier)\n", u_frontier, -log2(u_frontier));
    printf("  distance from frontier            : %.3f bits\n", log2(maxu / u_frontier));
    return 0;
}
