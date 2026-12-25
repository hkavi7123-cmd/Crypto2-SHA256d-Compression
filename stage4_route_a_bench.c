#define _CRT_SECURE_NO_WARNINGS 1
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <inttypes.h>
#include <time.h>

#if defined(_WIN32) || defined(_WIN64)
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#endif

/* Kogge-Stone Parallel Prefix Add */
static inline uint32_t kogge_stone_add(uint32_t x, uint32_t y) {
    uint32_t g = x & y;
    uint32_t p = x ^ y;
    
    g |= p & (g << 1); p &= (p << 1);
    g |= p & (g << 2); p &= (p << 2);
    g |= p & (g << 4); p &= (p << 4);
    g |= p & (g << 8); p &= (p << 8);
    g |= p & (g << 16); p &= (p << 16);
    
    return x ^ y ^ (g << 1);
}

/* 3:2 Carry-Save Reduction */
static inline void csa_3to2(uint32_t a, uint32_t b, uint32_t c, uint32_t *s, uint32_t *cout) {
    *s = a ^ b ^ c;
    *cout = (((a & b) | (b & c) | (a & c)) << 1);
}

/* 5:2 Carry-Save Reduction */
static inline uint32_t csa_5to2(uint32_t a, uint32_t b, uint32_t c, uint32_t d, uint32_t e) {
    uint32_t s1, c1, s2, c2, s3, c3;
    csa_3to2(a, b, c, &s1, &c1);
    csa_3to2(s1, c1, d, &s2, &c2);
    csa_3to2(s2, c2, e, &s3, &c3);
    return s3 + c3;
}

int main(void) {
    const int TRIALS = 50000000;
    printf("=================================================================\n");
    printf("ROUTE A: C BENCHMARK — HARDWARE ALU VS CARRY-PREFIX & CSA (50M ops)\n");
    printf("=================================================================\n");
    
    uint32_t x = 0x12345678, y = 0x9abcdef0, z1 = 0x13579bdf, z2 = 0x2468ace0, z3 = 0xfedcba98;
    
    /* Benchmark 1: Native 32-bit addition */
    LARGE_INTEGER freq, t0, t1;
    QueryPerformanceFrequency(&freq);
    
    QueryPerformanceCounter(&t0);
    uint32_t accum_native = 0;
    for (int i = 0; i < TRIALS; ++i) {
        accum_native ^= (x + y + z1 + z2 + z3 + i);
    }
    QueryPerformanceCounter(&t1);
    double sec_native = (double)(t1.QuadPart - t0.QuadPart) / (double)freq.QuadPart;
    double mops_native = (double)TRIALS / sec_native / 1e6;
    printf("Native 5-operand ADD (4 ALU adds):   %7.3f sec  (%7.2f Mops/s)\n", sec_native, mops_native);
    
    /* Benchmark 2: 5:2 CSA reduction */
    QueryPerformanceCounter(&t0);
    uint32_t accum_csa = 0;
    for (int i = 0; i < TRIALS; ++i) {
        accum_csa ^= csa_5to2(x, y, z1, z2, z3 + i);
    }
    QueryPerformanceCounter(&t1);
    double sec_csa = (double)(t1.QuadPart - t0.QuadPart) / (double)freq.QuadPart;
    double mops_csa = (double)TRIALS / sec_csa / 1e6;
    printf("Fused 5:2 CSA (3 CSA stages + 1 add): %7.3f sec  (%7.2f Mops/s) [Speedup vs native: %.2fx]\n", 
           sec_csa, mops_csa, sec_native / sec_csa);
    
    /* Benchmark 3: Kogge-Stone 2-operand add */
    QueryPerformanceCounter(&t0);
    volatile uint32_t accum_ks = 0;
    for (int i = 0; i < TRIALS; ++i) {
        accum_ks = accum_ks ^ kogge_stone_add(x + (uint32_t)i, y ^ (uint32_t)accum_ks);
    }
    QueryPerformanceCounter(&t1);
    double sec_ks = (double)(t1.QuadPart - t0.QuadPart) / (double)freq.QuadPart;
    double mops_ks = (double)TRIALS / sec_ks / 1e6;
    printf("Kogge-Stone 2-operand Parallel Prefix: %7.3f sec  (%7.2f Mops/s) [Speedup vs native: %.4fx]\n", 
           sec_ks, mops_ks, (sec_native / 4.0) / sec_ks);

    printf("\nAccumulator checks: Native=0x%08x, CSA=0x%08x, KS=0x%08x (Match: %s)\n", 
           accum_native, accum_csa, accum_ks, accum_native == accum_csa ? "YES" : "NO");
    return 0;
}
