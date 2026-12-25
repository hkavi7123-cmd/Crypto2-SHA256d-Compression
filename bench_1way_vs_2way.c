#include <stdio.h>
#include <stdint.h>
#include <intrin.h>
#include <windows.h>

void zero_spill_2way_core(
    const uint32_t midstate[8],
    uint32_t W0, uint32_t W1, uint32_t W2,
    uint32_t start_nonce,
    uint32_t count,
    uint8_t *out_digests
);

void zero_spill_1way_core(
    const uint32_t midstate[8],
    uint32_t W0, uint32_t W1, uint32_t W2,
    uint32_t start_nonce,
    uint32_t count,
    uint8_t *out_digests
);

int main() {
    /* Pin to an E-core (e.g. core 8) */
    SetThreadAffinityMask(GetCurrentThread(), (DWORD_PTR)1 << 8);

    uint32_t midstate[8] = {
        0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
        0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19
    };
    uint32_t W0 = 0x12345678, W1 = 0x9abcdef0, W2 = 0x0fedcba9;
    uint32_t N = 10000000; /* 10 million nonces */

    /* Warm-up */
    zero_spill_1way_core(midstate, W0, W1, W2, 0, 100000, NULL);
    zero_spill_2way_core(midstate, W0, W1, W2, 0, 100000, NULL);

    /* Test 1-way */
    uint64_t t0 = __rdtsc();
    LARGE_INTEGER q0, q1, freq;
    QueryPerformanceFrequency(&freq);
    QueryPerformanceCounter(&q0);
    zero_spill_1way_core(midstate, W0, W1, W2, 0, N, NULL);
    QueryPerformanceCounter(&q1);
    uint64_t t1 = __rdtsc();

    double sec_1way = (double)(q1.QuadPart - q0.QuadPart) / freq.QuadPart;
    double mhs_1way = (double)N / sec_1way / 1e6;
    double cyc_1way = (double)(t1 - t0) / N;
    printf("1-way: %.2f MH/s, %.1f cyc/hash, %.3f sec\n", mhs_1way, cyc_1way, sec_1way);

    /* Test 2-way */
    t0 = __rdtsc();
    QueryPerformanceCounter(&q0);
    zero_spill_2way_core(midstate, W0, W1, W2, 0, N, NULL);
    QueryPerformanceCounter(&q1);
    t1 = __rdtsc();

    double sec_2way = (double)(q1.QuadPart - q0.QuadPart) / freq.QuadPart;
    double mhs_2way = (double)N / sec_2way / 1e6;
    double cyc_2way = (double)(t1 - t0) / N;
    printf("2-way: %.2f MH/s, %.1f cyc/hash, %.3f sec\n", mhs_2way, cyc_2way, sec_2way);

    return 0;
}
