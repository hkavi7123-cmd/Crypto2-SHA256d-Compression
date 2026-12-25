/*
 * PHYSICAL COMPUTE COMPRESSOR - NATIVE ENGINE
 * Attacks physical execution cost: arithmetic activity, memory traffic,
 * register spills, cache transfers, and energy consumption.
 *
 * Implements:
 *   1. Compute Fusion (load -> fused_compute -> fused_compute -> store)
 *   2. Register-Resident Dataflow (0 RAM spills during round evaluation)
 *   3. Shared Dataflow Across Computations (Block 0 midstate, prefix rounds 0..2)
 *   4. Memory-Traffic Compression (zero heap allocation, zero-copy H1->H2)
 *   5. Batched Physical Execution (vectorized lanes, multi-way interleaving)
 *   6. Exact Transition Reuse (deterministic schedule delta transitions)
 *   7. Hardware-Friendly Execution (AVX2 256-bit SIMD, Intel SHA-NI)
 *   8. Energy-Aware Scheduling (P-Core vs E-Core core affinity)
 */

#define _CRT_SECURE_NO_WARNINGS 1
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

#if defined(_WIN32) || defined(_WIN64)
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <intrin.h>
#include <pdh.h>
#include <pdhmsg.h>
#pragma comment(lib, "pdh.lib")
#else
#include <x86intrin.h>
#include <sched.h>
#include <pthread.h>
#endif

#if defined(__x86_64__) || defined(_M_X64)
#include <immintrin.h>
#endif

#define EXPORT __declspec(dllexport)

/* SHA-256 Constants */
static const uint32_t K256[64] = {
    0x428a2f98U, 0x71374491U, 0xb5c0fbcfU, 0xe9b5dba5U,
    0x3956c25bU, 0x59f111f1U, 0x923f82a4U, 0xab1c5ed5U,
    0xd807aa98U, 0x12835b01U, 0x243185beU, 0x550c7dc3U,
    0x72be5d74U, 0x80deb1feU, 0x9bdc06a7U, 0xc19bf174U,
    0xe49b69c1U, 0xefbe4786U, 0x0fc19dc6U, 0x240ca1ccU,
    0x2de92c6fU, 0x4a7484aaU, 0x5cb0a9dcU, 0x76f988daU,
    0x983e5152U, 0xa831c66dU, 0xb00327c8U, 0xbf597fc7U,
    0xc6e00bf3U, 0xd5a79147U, 0x06ca6351U, 0x14292967U,
    0x27b70a85U, 0x2e1b2138U, 0x4d2c6dfcU, 0x53380d13U,
    0x650a7354U, 0x766a0abbU, 0x81c2c92eU, 0x92722c85U,
    0xa2bfe8a1U, 0xa81a664bU, 0xc24b8b70U, 0xc76c51a3U,
    0xd192e819U, 0xd6990624U, 0xf40e3585U, 0x106aa070U,
    0x19a4c116U, 0x1e376c08U, 0x2748774cU, 0x34b0bcb5U,
    0x391c0cb3U, 0x4ed8aa4aU, 0x5b9cca4fU, 0x682e6ff3U,
    0x748f82eeU, 0x78a5636fU, 0x84c87814U, 0x8cc70208U,
    0x90befffaU, 0xa4506cebU, 0xbef9a3f7U, 0xc67178f2U
};

static const uint32_t H256_INIT[8] = {
    0x6a09e667U, 0xbb67ae85U, 0x3c6ef372U, 0xa54ff53aU,
    0x510e527fU, 0x9b05688cU, 0x1f83d9abU, 0x5be0cd19U
};

static inline uint32_t rotr32(uint32_t x, unsigned int n) {
    return (x >> n) | (x << (32 - n));
}

static inline uint32_t bswap32(uint32_t x) {
    return _byteswap_ulong(x);
}

static inline uint32_t Ch(uint32_t x, uint32_t y, uint32_t z) {
    return (x & y) ^ (~x & z);
}

static inline uint32_t Maj(uint32_t x, uint32_t y, uint32_t z) {
    return (x & y) ^ (x & z) ^ (y & z);
}

static inline uint32_t Sigma0(uint32_t x) {
    return rotr32(x, 2) ^ rotr32(x, 13) ^ rotr32(x, 22);
}

static inline uint32_t Sigma1(uint32_t x) {
    return rotr32(x, 6) ^ rotr32(x, 11) ^ rotr32(x, 25);
}

static inline uint32_t sigma0(uint32_t x) {
    return rotr32(x, 7) ^ rotr32(x, 18) ^ (x >> 3);
}

static inline uint32_t sigma1(uint32_t x) {
    return rotr32(x, 17) ^ rotr32(x, 19) ^ (x >> 10);
}

/* Base midstate computation for 64-byte block 0 */
static void compute_midstate(const uint8_t block0[64], uint32_t midstate[8]) {
    uint32_t W[64];
    for (int i = 0; i < 16; ++i) {
        W[i] = ((uint32_t)block0[4 * i] << 24)     |
               ((uint32_t)block0[4 * i + 1] << 16) |
               ((uint32_t)block0[4 * i + 2] << 8)  |
               ((uint32_t)block0[4 * i + 3]);
    }
    for (int t = 16; t < 64; ++t) {
        W[t] = sigma1(W[t - 2]) + W[t - 7] + sigma0(W[t - 15]) + W[t - 16];
    }
    uint32_t a = H256_INIT[0], b = H256_INIT[1], c = H256_INIT[2], d = H256_INIT[3];
    uint32_t e = H256_INIT[4], f = H256_INIT[5], g = H256_INIT[6], h = H256_INIT[7];
    for (int t = 0; t < 64; ++t) {
        uint32_t T1 = h + Sigma1(e) + Ch(e, f, g) + K256[t] + W[t];
        uint32_t T2 = Sigma0(a) + Maj(a, b, c);
        h = g; g = f; f = e; e = d + T1;
        d = c; c = b; b = a; a = T1 + T2;
    }
    midstate[0] = H256_INIT[0] + a; midstate[1] = H256_INIT[1] + b;
    midstate[2] = H256_INIT[2] + c; midstate[3] = H256_INIT[3] + d;
    midstate[4] = H256_INIT[4] + e; midstate[5] = H256_INIT[5] + f;
    midstate[6] = H256_INIT[6] + g; midstate[7] = H256_INIT[7] + h;
}

/* ========================================================================= */
/* IMPLEMENTATION 1: ORIGINAL BASELINE (3472 operations/cand)                */
/* Un-fused reference double-SHA256, full 64 rounds x 2, no midstate reuse.  */
/* ========================================================================= */
static void sha256_single_block(const uint8_t *data, const uint32_t *iv, uint32_t *out_state) {
    uint32_t W[64];
    for (int i = 0; i < 16; ++i) {
        W[i] = ((uint32_t)data[4 * i] << 24)     |
               ((uint32_t)data[4 * i + 1] << 16) |
               ((uint32_t)data[4 * i + 2] << 8)  |
               ((uint32_t)data[4 * i + 3]);
    }
    for (int t = 16; t < 64; ++t) {
        W[t] = sigma1(W[t - 2]) + W[t - 7] + sigma0(W[t - 15]) + W[t - 16];
    }
    uint32_t a = iv[0], b = iv[1], c = iv[2], d = iv[3];
    uint32_t e = iv[4], f = iv[5], g = iv[6], h = iv[7];
    for (int t = 0; t < 64; ++t) {
        uint32_t T1 = h + Sigma1(e) + Ch(e, f, g) + K256[t] + W[t];
        uint32_t T2 = Sigma0(a) + Maj(a, b, c);
        h = g; g = f; f = e; e = d + T1;
        d = c; c = b; b = a; a = T1 + T2;
    }
    out_state[0] = iv[0] + a; out_state[1] = iv[1] + b;
    out_state[2] = iv[2] + c; out_state[3] = iv[3] + d;
    out_state[4] = iv[4] + e; out_state[5] = iv[5] + f;
    out_state[6] = iv[6] + g; out_state[7] = iv[7] + h;
}

EXPORT void original_baseline_hash(const uint8_t header76[76], uint32_t nonce, uint8_t digest[32]) {
    uint8_t full_hdr[80];
    memcpy(full_hdr, header76, 76);
    full_hdr[76] = (uint8_t)(nonce);
    full_hdr[77] = (uint8_t)(nonce >> 8);
    full_hdr[78] = (uint8_t)(nonce >> 16);
    full_hdr[79] = (uint8_t)(nonce >> 24);

    /* Hash 1: 80 bytes => Block 0 (64 bytes), Block 1 (16 bytes + padding) */
    uint32_t state1[8];
    sha256_single_block(full_hdr, H256_INIT, state1);

    uint8_t blk1[64];
    memset(blk1, 0, 64);
    memcpy(blk1, full_hdr + 64, 16);
    blk1[16] = 0x80;
    /* 80 bytes = 640 bits = 0x280 */
    blk1[62] = 0x02;
    blk1[63] = 0x80;

    uint32_t h1[8];
    sha256_single_block(blk1, state1, h1);

    /* Serialize h1 to bytes */
    uint8_t h1_bytes[32];
    for (int i = 0; i < 8; ++i) {
        h1_bytes[4 * i]     = (uint8_t)(h1[i] >> 24);
        h1_bytes[4 * i + 1] = (uint8_t)(h1[i] >> 16);
        h1_bytes[4 * i + 2] = (uint8_t)(h1[i] >> 8);
        h1_bytes[4 * i + 3] = (uint8_t)(h1[i]);
    }

    /* Hash 2: 32 bytes of h1 + padding */
    uint8_t h2_blk[64];
    memset(h2_blk, 0, 64);
    memcpy(h2_blk, h1_bytes, 32);
    h2_blk[32] = 0x80;
    /* 32 bytes = 256 bits = 0x100 */
    h2_blk[62] = 0x01;
    h2_blk[63] = 0x00;

    uint32_t h2[8];
    sha256_single_block(h2_blk, H256_INIT, h2);

    for (int i = 0; i < 8; ++i) {
        digest[4 * i]     = (uint8_t)(h2[i] >> 24);
        digest[4 * i + 1] = (uint8_t)(h2[i] >> 16);
        digest[4 * i + 2] = (uint8_t)(h2[i] >> 8);
        digest[4 * i + 3] = (uint8_t)(h2[i]);
    }
}

/* ========================================================================= */
/* IMPLEMENTATION 2: STAGE 10 REDUCTION (3088 operations/cand)               */
/* Midstate reuse + Deep partial evaluation + Schedule pruning               */
/* ========================================================================= */
struct Stage10Precomputed {
    uint32_t midstate[8];
    uint32_t state_after_r2[8];
    uint32_t W16;
    uint32_t W17;
    uint32_t C18;
    uint32_t C19;
};

EXPORT void stage10_precompute(const uint8_t header76[76], struct Stage10Precomputed *pre) {
    compute_midstate(header76, pre->midstate);

    uint32_t W0 = ((uint32_t)header76[64] << 24) | ((uint32_t)header76[65] << 16) |
                  ((uint32_t)header76[66] << 8)  | ((uint32_t)header76[67]);
    uint32_t W1 = ((uint32_t)header76[68] << 24) | ((uint32_t)header76[69] << 16) |
                  ((uint32_t)header76[70] << 8)  | ((uint32_t)header76[71]);
    uint32_t W2 = ((uint32_t)header76[72] << 24) | ((uint32_t)header76[73] << 16) |
                  ((uint32_t)header76[74] << 8)  | ((uint32_t)header76[75]);

    /* Nonce-independent rounds 0, 1, 2 */
    uint32_t a = pre->midstate[0], b = pre->midstate[1], c = pre->midstate[2], d = pre->midstate[3];
    uint32_t e = pre->midstate[4], f = pre->midstate[5], g = pre->midstate[6], h = pre->midstate[7];

    /* Round 0 */
    uint32_t T1 = h + Sigma1(e) + Ch(e, f, g) + K256[0] + W0;
    uint32_t T2 = Sigma0(a) + Maj(a, b, c);
    h = g; g = f; f = e; e = d + T1; d = c; c = b; b = a; a = T1 + T2;

    /* Round 1 */
    T1 = h + Sigma1(e) + Ch(e, f, g) + K256[1] + W1;
    T2 = Sigma0(a) + Maj(a, b, c);
    h = g; g = f; f = e; e = d + T1; d = c; c = b; b = a; a = T1 + T2;

    /* Round 2 */
    T1 = h + Sigma1(e) + Ch(e, f, g) + K256[2] + W2;
    T2 = Sigma0(a) + Maj(a, b, c);
    h = g; g = f; f = e; e = d + T1; d = c; c = b; b = a; a = T1 + T2;

    pre->state_after_r2[0] = a; pre->state_after_r2[1] = b;
    pre->state_after_r2[2] = c; pre->state_after_r2[3] = d;
    pre->state_after_r2[4] = e; pre->state_after_r2[5] = f;
    pre->state_after_r2[6] = g; pre->state_after_r2[7] = h;

    pre->W16 = sigma0(W1) + W0;
    pre->W17 = sigma1(0x00000280U) + sigma0(W2) + W1;
    pre->C18 = sigma1(pre->W16) + W2;
    pre->C19 = sigma1(pre->W17) + sigma0(0x80000000U);
}

EXPORT void stage10_hash_single(const struct Stage10Precomputed *pre, uint32_t nonce, uint8_t digest[32]) {
    uint32_t W[64];
    uint32_t W3 = bswap32(nonce);
    W[3] = W3;
    W[4] = 0x80000000U;
    memset(&W[5], 0, 10 * sizeof(uint32_t));
    W[15] = 0x00000280U;
    W[16] = pre->W16;
    W[17] = pre->W17;
    W[18] = sigma0(W3) + pre->C18;
    W[19] = W3 + pre->C19;

    for (int t = 20; t < 64; ++t) {
        W[t] = sigma1(W[t - 2]) + W[t - 7] + sigma0(W[t - 15]) + W[t - 16];
    }

    uint32_t a = pre->state_after_r2[0], b = pre->state_after_r2[1];
    uint32_t c = pre->state_after_r2[2], d = pre->state_after_r2[3];
    uint32_t e = pre->state_after_r2[4], f = pre->state_after_r2[5];
    uint32_t g = pre->state_after_r2[6], h = pre->state_after_r2[7];

    /* Round 3 */
    uint32_t T1 = h + Sigma1(e) + Ch(e, f, g) + K256[3] + W[3];
    uint32_t T2 = Sigma0(a) + Maj(a, b, c);
    h = g; g = f; f = e; e = d + T1; d = c; c = b; b = a; a = T1 + T2;

    /* Round 4 */
    T1 = h + Sigma1(e) + Ch(e, f, g) + K256[4] + W[4];
    T2 = Sigma0(a) + Maj(a, b, c);
    h = g; g = f; f = e; e = d + T1; d = c; c = b; b = a; a = T1 + T2;

    /* Rounds 5..14 (zero-word bypass) */
    for (int t = 5; t < 15; ++t) {
        T1 = h + Sigma1(e) + Ch(e, f, g) + K256[t];
        T2 = Sigma0(a) + Maj(a, b, c);
        h = g; g = f; f = e; e = d + T1; d = c; c = b; b = a; a = T1 + T2;
    }

    /* Rounds 15..63 */
    for (int t = 15; t < 64; ++t) {
        T1 = h + Sigma1(e) + Ch(e, f, g) + K256[t] + W[t];
        T2 = Sigma0(a) + Maj(a, b, c);
        h = g; g = f; f = e; e = d + T1; d = c; c = b; b = a; a = T1 + T2;
    }

    uint32_t h1[8];
    h1[0] = pre->midstate[0] + a; h1[1] = pre->midstate[1] + b;
    h1[2] = pre->midstate[2] + c; h1[3] = pre->midstate[3] + d;
    h1[4] = pre->midstate[4] + e; h1[5] = pre->midstate[5] + f;
    h1[6] = pre->midstate[6] + g; h1[7] = pre->midstate[7] + h;

    /* Hash 2 */
    uint32_t W2[64];
    memcpy(W2, h1, 8 * sizeof(uint32_t));
    W2[8] = 0x80000000U;
    memset(&W2[9], 0, 6 * sizeof(uint32_t));
    W2[15] = 0x00000100U;

    for (int t = 16; t < 64; ++t) {
        W2[t] = sigma1(W2[t - 2]) + W2[t - 7] + sigma0(W2[t - 15]) + W2[t - 16];
    }

    a = H256_INIT[0]; b = H256_INIT[1]; c = H256_INIT[2]; d = H256_INIT[3];
    e = H256_INIT[4]; f = H256_INIT[5]; g = H256_INIT[6]; h = H256_INIT[7];

    for (int t = 0; t < 64; ++t) {
        T1 = h + Sigma1(e) + Ch(e, f, g) + K256[t] + W2[t];
        T2 = Sigma0(a) + Maj(a, b, c);
        h = g; g = f; f = e; e = d + T1; d = c; c = b; b = a; a = T1 + T2;
    }

    uint32_t h2[8];
    h2[0] = H256_INIT[0] + a; h2[1] = H256_INIT[1] + b;
    h2[2] = H256_INIT[2] + c; h2[3] = H256_INIT[3] + d;
    h2[4] = H256_INIT[4] + e; h2[5] = H256_INIT[5] + f;
    h2[6] = H256_INIT[6] + g; h2[7] = H256_INIT[7] + h;

    for (int i = 0; i < 8; ++i) {
        digest[4 * i]     = (uint8_t)(h2[i] >> 24);
        digest[4 * i + 1] = (uint8_t)(h2[i] >> 16);
        digest[4 * i + 2] = (uint8_t)(h2[i] >> 8);
        digest[4 * i + 3] = (uint8_t)(h2[i]);
    }
}

/* ========================================================================= */
/* IMPLEMENTATION 3: PHYSICAL COMPRESSOR (AVX2 8-WAY FUSED DATAFLOW)         */
/* Fuses operations, holds 8-word vector states in YMM registers, zero spills*/
/* ========================================================================= */
#if defined(__x86_64__) || defined(_M_X64)

#define ROR256(x, n) _mm256_or_si256(_mm256_srli_epi32((x), (n)), _mm256_slli_epi32((x), 32 - (n)))
#define CH256(x, y, z) _mm256_xor_si256(_mm256_and_si256((x), (y)), _mm256_andnot_si256((x), (z)))
#define MAJ256(x, y, z) _mm256_xor_si256(_mm256_xor_si256(_mm256_and_si256((x), (y)), _mm256_and_si256((x), (z))), _mm256_and_si256((y), (z)))
#define SIGMA0_256(x) _mm256_xor_si256(_mm256_xor_si256(ROR256(x, 2), ROR256(x, 13)), ROR256(x, 22))
#define SIGMA1_256(x) _mm256_xor_si256(_mm256_xor_si256(ROR256(x, 6), ROR256(x, 11)), ROR256(x, 25))
#define sigma0_256(x) _mm256_xor_si256(_mm256_xor_si256(ROR256(x, 7), ROR256(x, 18)), _mm256_srli_epi32(x, 3))
#define sigma1_256(x) _mm256_xor_si256(_mm256_xor_si256(ROR256(x, 17), ROR256(x, 19)), _mm256_srli_epi32(x, 10))

#define ROUND_AVX2(a, b, c, d, e, f, g, h, kw) do { \
    __m256i _t1 = _mm256_add_epi32(_mm256_add_epi32(_mm256_add_epi32((h), SIGMA1_256(e)), CH256((e), (f), (g))), (kw)); \
    __m256i _t2 = _mm256_add_epi32(SIGMA0_256(a), MAJ256((a), (b), (c))); \
    (h) = (g); (g) = (f); (f) = (e); \
    (e) = _mm256_add_epi32((d), _t1); \
    (d) = (c); (c) = (b); (b) = (a); \
    (a) = _mm256_add_epi32(_t1, _t2); \
} while(0)

EXPORT void physical_compressor_avx2_batch(
    const uint8_t header76[76],
    const struct Stage10Precomputed *pre,
    uint32_t start_nonce,
    uint8_t digests[8][32]
) {
    /* Setup 8 nonces in parallel vector */
    uint32_t nonces[8];
    for (int i = 0; i < 8; ++i) nonces[i] = bswap32(start_nonce + i);
    __m256i W3 = _mm256_loadu_si256((const __m256i*)nonces);

    __m256i W[64];
    W[3] = W3;
    W[4] = _mm256_set1_epi32(0x80000000U);
    __m256i zero = _mm256_setzero_si256();
    for (int t = 5; t < 15; ++t) W[t] = zero;
    W[15] = _mm256_set1_epi32(0x00000280U);
    W[16] = _mm256_set1_epi32(pre->W16);
    W[17] = _mm256_set1_epi32(pre->W17);
    W[18] = _mm256_add_epi32(sigma0_256(W3), _mm256_set1_epi32(pre->C18));
    W[19] = _mm256_add_epi32(W3, _mm256_set1_epi32(pre->C19));

    for (int t = 20; t < 64; ++t) {
        W[t] = _mm256_add_epi32(
            _mm256_add_epi32(sigma1_256(W[t - 2]), W[t - 7]),
            _mm256_add_epi32(sigma0_256(W[t - 15]), W[t - 16])
        );
    }

    /* Initialize register-resident state from precomputed round 2 */
    __m256i va = _mm256_set1_epi32(pre->state_after_r2[0]);
    __m256i vb = _mm256_set1_epi32(pre->state_after_r2[1]);
    __m256i vc = _mm256_set1_epi32(pre->state_after_r2[2]);
    __m256i vd = _mm256_set1_epi32(pre->state_after_r2[3]);
    __m256i ve = _mm256_set1_epi32(pre->state_after_r2[4]);
    __m256i vf = _mm256_set1_epi32(pre->state_after_r2[5]);
    __m256i vg = _mm256_set1_epi32(pre->state_after_r2[6]);
    __m256i vh = _mm256_set1_epi32(pre->state_after_r2[7]);

    /* Round 3 */
    ROUND_AVX2(va, vb, vc, vd, ve, vf, vg, vh, _mm256_add_epi32(_mm256_set1_epi32(K256[3]), W[3]));
    /* Round 4 */
    ROUND_AVX2(va, vb, vc, vd, ve, vf, vg, vh, _mm256_add_epi32(_mm256_set1_epi32(K256[4]), W[4]));

    /* Rounds 5..14 (zero-word bypass, W[t] == 0) */
    for (int t = 5; t < 15; ++t) {
        ROUND_AVX2(va, vb, vc, vd, ve, vf, vg, vh, _mm256_set1_epi32(K256[t]));
    }

    /* Rounds 15..63 */
    for (int t = 15; t < 64; ++t) {
        ROUND_AVX2(va, vb, vc, vd, ve, vf, vg, vh, _mm256_add_epi32(_mm256_set1_epi32(K256[t]), W[t]));
    }

    /* Hash 1 midstate accumulation */
    __m256i h1_0 = _mm256_add_epi32(_mm256_set1_epi32(pre->midstate[0]), va);
    __m256i h1_1 = _mm256_add_epi32(_mm256_set1_epi32(pre->midstate[1]), vb);
    __m256i h1_2 = _mm256_add_epi32(_mm256_set1_epi32(pre->midstate[2]), vc);
    __m256i h1_3 = _mm256_add_epi32(_mm256_set1_epi32(pre->midstate[3]), vd);
    __m256i h1_4 = _mm256_add_epi32(_mm256_set1_epi32(pre->midstate[4]), ve);
    __m256i h1_5 = _mm256_add_epi32(_mm256_set1_epi32(pre->midstate[5]), vf);
    __m256i h1_6 = _mm256_add_epi32(_mm256_set1_epi32(pre->midstate[6]), vg);
    __m256i h1_7 = _mm256_add_epi32(_mm256_set1_epi32(pre->midstate[7]), vh);

    /* Zero-copy path: directly feed h1 into W2 schedule registers */
    __m256i W2[64];
    W2[0] = h1_0; W2[1] = h1_1; W2[2] = h1_2; W2[3] = h1_3;
    W2[4] = h1_4; W2[5] = h1_5; W2[6] = h1_6; W2[7] = h1_7;
    W2[8] = _mm256_set1_epi32(0x80000000U);
    for (int t = 9; t < 15; ++t) W2[t] = zero;
    W2[15] = _mm256_set1_epi32(0x00000100U);

    for (int t = 16; t < 64; ++t) {
        W2[t] = _mm256_add_epi32(
            _mm256_add_epi32(sigma1_256(W2[t - 2]), W2[t - 7]),
            _mm256_add_epi32(sigma0_256(W2[t - 15]), W2[t - 16])
        );
    }

    va = _mm256_set1_epi32(H256_INIT[0]);
    vb = _mm256_set1_epi32(H256_INIT[1]);
    vc = _mm256_set1_epi32(H256_INIT[2]);
    vd = _mm256_set1_epi32(H256_INIT[3]);
    ve = _mm256_set1_epi32(H256_INIT[4]);
    vf = _mm256_set1_epi32(H256_INIT[5]);
    vg = _mm256_set1_epi32(H256_INIT[6]);
    vh = _mm256_set1_epi32(H256_INIT[7]);

    for (int t = 0; t < 64; ++t) {
        ROUND_AVX2(va, vb, vc, vd, ve, vf, vg, vh, _mm256_add_epi32(_mm256_set1_epi32(K256[t]), W2[t]));
    }

    __m256i h2_0 = _mm256_add_epi32(_mm256_set1_epi32(H256_INIT[0]), va);
    __m256i h2_1 = _mm256_add_epi32(_mm256_set1_epi32(H256_INIT[1]), vb);
    __m256i h2_2 = _mm256_add_epi32(_mm256_set1_epi32(H256_INIT[2]), vc);
    __m256i h2_3 = _mm256_add_epi32(_mm256_set1_epi32(H256_INIT[3]), vd);
    __m256i h2_4 = _mm256_add_epi32(_mm256_set1_epi32(H256_INIT[4]), ve);
    __m256i h2_5 = _mm256_add_epi32(_mm256_set1_epi32(H256_INIT[5]), vf);
    __m256i h2_6 = _mm256_add_epi32(_mm256_set1_epi32(H256_INIT[6]), vg);
    __m256i h2_7 = _mm256_add_epi32(_mm256_set1_epi32(H256_INIT[7]), vh);

    if (digests) {
        uint32_t buf[8];
        #define STORE_LANE(lane, idx) do { \
            _mm256_storeu_si256((__m256i*)buf, h2_##idx); \
            digests[lane][4 * idx]     = (uint8_t)(buf[lane] >> 24); \
            digests[lane][4 * idx + 1] = (uint8_t)(buf[lane] >> 16); \
            digests[lane][4 * idx + 2] = (uint8_t)(buf[lane] >> 8);  \
            digests[lane][4 * idx + 3] = (uint8_t)(buf[lane]);       \
        } while(0)

        for (int l = 0; l < 8; ++l) {
            STORE_LANE(l, 0); STORE_LANE(l, 1); STORE_LANE(l, 2); STORE_LANE(l, 3);
            STORE_LANE(l, 4); STORE_LANE(l, 5); STORE_LANE(l, 6); STORE_LANE(l, 7);
        }
    }
}
#endif

/* ========================================================================= */
/* INTEL SHA-NI HARDWARE ACCELERATED PIPELINE                                */
/* ========================================================================= */
#define SHANI_MSG_STEP(m0, m1, m2, m3) do { \
    __m128i _t = _mm_sha256msg1_epu32((m0), (m1)); \
    _t = _mm_add_epi32(_t, _mm_alignr_epi8((m3), (m2), 4)); \
    (m0) = _mm_sha256msg2_epu32(_t, (m3)); \
} while(0)

#define SHANI_RND4(s0, s1, m, k_idx) do { \
    __m128i _k_msg = _mm_add_epi32((m), _mm_loadu_si128((const __m128i*)&K256[k_idx])); \
    (s1) = _mm_sha256rnds2_epu32((s1), (s0), _k_msg); \
    (s0) = _mm_sha256rnds2_epu32((s0), (s1), _mm_shuffle_epi32(_k_msg, 0x0e)); \
} while(0)

static inline void shani_unpack_digest(__m128i f0, __m128i f1, uint8_t digest[32]) {
    uint32_t d0[4], d1[4];
    _mm_storeu_si128((__m128i*)d0, f0);
    _mm_storeu_si128((__m128i*)d1, f1);
    uint32_t h[8];
    h[0] = d0[3]; h[1] = d0[2]; h[2] = d1[3]; h[3] = d1[2];
    h[4] = d0[1]; h[5] = d0[0]; h[6] = d1[1]; h[7] = d1[0];
    for (int i = 0; i < 8; ++i) {
        digest[4 * i]     = (uint8_t)(h[i] >> 24);
        digest[4 * i + 1] = (uint8_t)(h[i] >> 16);
        digest[4 * i + 2] = (uint8_t)(h[i] >> 8);
        digest[4 * i + 3] = (uint8_t)(h[i]);
    }
}

EXPORT void physical_compressor_shani_single(
    const uint8_t header76[76],
    const struct Stage10Precomputed *pre,
    uint32_t nonce,
    uint8_t digest[32]
) {
    uint32_t W0 = ((uint32_t)header76[64] << 24) | ((uint32_t)header76[65] << 16) |
                  ((uint32_t)header76[66] << 8)  | ((uint32_t)header76[67]);
    uint32_t W1 = ((uint32_t)header76[68] << 24) | ((uint32_t)header76[69] << 16) |
                  ((uint32_t)header76[70] << 8)  | ((uint32_t)header76[71]);
    uint32_t W2 = ((uint32_t)header76[72] << 24) | ((uint32_t)header76[73] << 16) |
                  ((uint32_t)header76[74] << 8)  | ((uint32_t)header76[75]);

    __m128i mid0 = _mm_set_epi32((int)pre->midstate[0], (int)pre->midstate[1], (int)pre->midstate[4], (int)pre->midstate[5]);
    __m128i mid1 = _mm_set_epi32((int)pre->midstate[2], (int)pre->midstate[3], (int)pre->midstate[6], (int)pre->midstate[7]);

    __m128i m0 = _mm_set_epi32((int)bswap32(nonce), (int)W2, (int)W1, (int)W0);
    __m128i m1 = _mm_set_epi32(0, 0, 0, (int)0x80000000U);
    __m128i m2 = _mm_setzero_si128();
    __m128i m3 = _mm_set_epi32(0x00000280, 0, 0, 0);

    __m128i s0 = mid0, s1 = mid1;

    /* Rounds 0..15 */
    SHANI_RND4(s0, s1, m0, 0);
    SHANI_RND4(s0, s1, m1, 4);
    SHANI_RND4(s0, s1, m2, 8);
    SHANI_RND4(s0, s1, m3, 12);

    /* Rounds 16..63 */
    #define SHANI_BLOCK(m_cur, m_next, m_next2, m_next3, k_base) do { \
        SHANI_MSG_STEP(m_cur, m_next, m_next2, m_next3); \
        SHANI_RND4(s0, s1, m_cur, k_base); \
    } while(0)

    SHANI_BLOCK(m0, m1, m2, m3, 16);
    SHANI_BLOCK(m1, m2, m3, m0, 20);
    SHANI_BLOCK(m2, m3, m0, m1, 24);
    SHANI_BLOCK(m3, m0, m1, m2, 28);

    SHANI_BLOCK(m0, m1, m2, m3, 32);
    SHANI_BLOCK(m1, m2, m3, m0, 36);
    SHANI_BLOCK(m2, m3, m0, m1, 40);
    SHANI_BLOCK(m3, m0, m1, m2, 44);

    SHANI_BLOCK(m0, m1, m2, m3, 48);
    SHANI_BLOCK(m1, m2, m3, m0, 52);
    SHANI_BLOCK(m2, m3, m0, m1, 56);
    SHANI_BLOCK(m3, m0, m1, m2, 60);

    /* Hash 1 output */
    __m128i out0 = _mm_add_epi32(s0, mid0);
    __m128i out1 = _mm_add_epi32(s1, mid1);

    /* Hash 2 schedule setup */
    m0 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0), _mm_castsi128_ps(out1), _MM_SHUFFLE(2, 3, 2, 3)));
    m1 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0), _mm_castsi128_ps(out1), _MM_SHUFFLE(0, 1, 0, 1)));
    m2 = _mm_set_epi32(0, 0, 0, (int)0x80000000U);
    m3 = _mm_set_epi32(0x00000100, 0, 0, 0);

    __m128i init0 = _mm_set_epi32((int)H256_INIT[0], (int)H256_INIT[1], (int)H256_INIT[4], (int)H256_INIT[5]);
    __m128i init1 = _mm_set_epi32((int)H256_INIT[2], (int)H256_INIT[3], (int)H256_INIT[6], (int)H256_INIT[7]);

    s0 = init0; s1 = init1;

    SHANI_RND4(s0, s1, m0, 0);
    SHANI_RND4(s0, s1, m1, 4);
    SHANI_RND4(s0, s1, m2, 8);
    SHANI_RND4(s0, s1, m3, 12);

    SHANI_BLOCK(m0, m1, m2, m3, 16);
    SHANI_BLOCK(m1, m2, m3, m0, 20);
    SHANI_BLOCK(m2, m3, m0, m1, 24);
    SHANI_BLOCK(m3, m0, m1, m2, 28);

    SHANI_BLOCK(m0, m1, m2, m3, 32);
    SHANI_BLOCK(m1, m2, m3, m0, 36);
    SHANI_BLOCK(m2, m3, m0, m1, 40);
    SHANI_BLOCK(m3, m0, m1, m2, 44);

    SHANI_BLOCK(m0, m1, m2, m3, 48);
    SHANI_BLOCK(m1, m2, m3, m0, 52);
    SHANI_BLOCK(m2, m3, m0, m1, 56);

    SHANI_MSG_STEP(m3, m0, m1, m2);

    /* Rounds 60..63 */
    __m128i kv60 = _mm_loadu_si128((const __m128i*)&K256[60]);
    __m128i k60 = _mm_add_epi32(m3, kv60);
    s1 = _mm_sha256rnds2_epu32(s1, s0, k60);
    s0 = _mm_sha256rnds2_epu32(s0, s1, _mm_shuffle_epi32(k60, 0x0e));

    __m128i f0 = _mm_add_epi32(s0, init0);
    __m128i f1 = _mm_add_epi32(s1, init1);

    if (digest) {
        shani_unpack_digest(f0, f1, digest);
    }
}

#define SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m0, m1, m2, m3, k) do { \
    __m128i _kv = _mm_loadu_si128((const __m128i*)&K256[k]); \
    __m128i _k0 = _mm_add_epi32((m0), _kv); \
    __m128i _k1 = _mm_add_epi32((m1), _kv); \
    __m128i _k2 = _mm_add_epi32((m2), _kv); \
    __m128i _k3 = _mm_add_epi32((m3), _kv); \
    (s1_0) = _mm_sha256rnds2_epu32((s1_0), (s0_0), _k0); \
    (s1_1) = _mm_sha256rnds2_epu32((s1_1), (s0_1), _k1); \
    (s1_2) = _mm_sha256rnds2_epu32((s1_2), (s0_2), _k2); \
    (s1_3) = _mm_sha256rnds2_epu32((s1_3), (s0_3), _k3); \
    (s0_0) = _mm_sha256rnds2_epu32((s0_0), (s1_0), _mm_shuffle_epi32(_k0, 0x0e)); \
    (s0_1) = _mm_sha256rnds2_epu32((s0_1), (s1_1), _mm_shuffle_epi32(_k1, 0x0e)); \
    (s0_2) = _mm_sha256rnds2_epu32((s0_2), (s1_2), _mm_shuffle_epi32(_k2, 0x0e)); \
    (s0_3) = _mm_sha256rnds2_epu32((s0_3), (s1_3), _mm_shuffle_epi32(_k3, 0x0e)); \
} while(0)

#define SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m0, m1, k) do { \
    __m128i _kv = _mm_loadu_si128((const __m128i*)&K256[k]); \
    __m128i _k0 = _mm_add_epi32((m0), _kv); \
    __m128i _k1 = _mm_add_epi32((m1), _kv); \
    (s1_0) = _mm_sha256rnds2_epu32((s1_0), (s0_0), _k0); \
    (s1_1) = _mm_sha256rnds2_epu32((s1_1), (s0_1), _k1); \
    (s0_0) = _mm_sha256rnds2_epu32((s0_0), (s1_0), _mm_shuffle_epi32(_k0, 0x0e)); \
    (s0_1) = _mm_sha256rnds2_epu32((s0_1), (s1_1), _mm_shuffle_epi32(_k1, 0x0e)); \
} while(0)

#define SHANI_ROUND4_2_CONST(s0_0, s1_0, s0_1, s1_1, k_const, k_const_shuf) do { \
    (s1_0) = _mm_sha256rnds2_epu32((s1_0), (s0_0), (k_const)); \
    (s1_1) = _mm_sha256rnds2_epu32((s1_1), (s0_1), (k_const)); \
    (s0_0) = _mm_sha256rnds2_epu32((s0_0), (s1_0), (k_const_shuf)); \
    (s0_1) = _mm_sha256rnds2_epu32((s0_1), (s1_1), (k_const_shuf)); \
} while(0)

EXPORT void physical_compressor_shani_2way_batch(
    const uint8_t header76[76],
    const struct Stage10Precomputed *pre,
    uint32_t start_nonce,
    uint32_t count,
    uint8_t *out_digests
) {
    uint32_t W0 = ((uint32_t)header76[64] << 24) | ((uint32_t)header76[65] << 16) |
                  ((uint32_t)header76[66] << 8)  | ((uint32_t)header76[67]);
    uint32_t W1 = ((uint32_t)header76[68] << 24) | ((uint32_t)header76[69] << 16) |
                  ((uint32_t)header76[70] << 8)  | ((uint32_t)header76[71]);
    uint32_t W2 = ((uint32_t)header76[72] << 24) | ((uint32_t)header76[73] << 16) |
                  ((uint32_t)header76[74] << 8)  | ((uint32_t)header76[75]);

    __m128i mid0 = _mm_set_epi32((int)pre->midstate[0], (int)pre->midstate[1], (int)pre->midstate[4], (int)pre->midstate[5]);
    __m128i mid1 = _mm_set_epi32((int)pre->midstate[2], (int)pre->midstate[3], (int)pre->midstate[6], (int)pre->midstate[7]);

    __m128i c_pad_h1_1 = _mm_set_epi32(0, 0, 0, (int)0x80000000U);
    __m128i c_pad_h1_3 = _mm_set_epi32(0x00000280, 0, 0, 0);

    __m128i c_pad_h2_2 = _mm_set_epi32(0, 0, 0, (int)0x80000000U);
    __m128i c_pad_h2_3 = _mm_set_epi32(0x00000100, 0, 0, 0);

    __m128i init0 = _mm_set_epi32((int)H256_INIT[0], (int)H256_INIT[1], (int)H256_INIT[4], (int)H256_INIT[5]);
    __m128i init1 = _mm_set_epi32((int)H256_INIT[2], (int)H256_INIT[3], (int)H256_INIT[6], (int)H256_INIT[7]);
    __m128i m0_base = _mm_set_epi32(0, (int)W2, (int)W1, (int)W0);

    /* Precompute constant schedule rounds */
    __m128i k_h1_4 = _mm_add_epi32(c_pad_h1_1, _mm_loadu_si128((const __m128i*)&K256[4]));
    __m128i k_h1_4_shuf = _mm_shuffle_epi32(k_h1_4, 0x0e);
    __m128i k_h1_8 = _mm_loadu_si128((const __m128i*)&K256[8]);
    __m128i k_h1_8_shuf = _mm_shuffle_epi32(k_h1_8, 0x0e);
    __m128i k_h1_12 = _mm_add_epi32(c_pad_h1_3, _mm_loadu_si128((const __m128i*)&K256[12]));
    __m128i k_h1_12_shuf = _mm_shuffle_epi32(k_h1_12, 0x0e);

    __m128i k_h2_8 = _mm_add_epi32(c_pad_h2_2, _mm_loadu_si128((const __m128i*)&K256[8]));
    __m128i k_h2_8_shuf = _mm_shuffle_epi32(k_h2_8, 0x0e);
    __m128i k_h2_12 = _mm_add_epi32(c_pad_h2_3, _mm_loadu_si128((const __m128i*)&K256[12]));
    __m128i k_h2_12_shuf = _mm_shuffle_epi32(k_h2_12, 0x0e);

    uint32_t i = 0;
    uint32_t count2 = count >= 2 ? count - 1 : 0;

    for (; i < count2; i += 2) {
        uint32_t n0 = start_nonce + i;
        uint32_t n1 = start_nonce + i + 1;

        __m128i m0_0 = _mm_insert_epi32(m0_base, (int)bswap32(n0), 3);
        __m128i m1_0 = c_pad_h1_1, m2_0 = _mm_setzero_si128(), m3_0 = c_pad_h1_3;
        __m128i m0_1 = _mm_insert_epi32(m0_base, (int)bswap32(n1), 3);
        __m128i m1_1 = c_pad_h1_1, m2_1 = _mm_setzero_si128(), m3_1 = c_pad_h1_3;

        __m128i s0_0 = mid0, s1_0 = mid1;
        __m128i s0_1 = mid0, s1_1 = mid1;

        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, 0);
        SHANI_ROUND4_2_CONST(s0_0, s1_0, s0_1, s1_1, k_h1_4, k_h1_4_shuf);
        SHANI_ROUND4_2_CONST(s0_0, s1_0, s0_1, s1_1, k_h1_8, k_h1_8_shuf);
        SHANI_ROUND4_2_CONST(s0_0, s1_0, s0_1, s1_1, k_h1_12, k_h1_12_shuf);

        SHANI_MSG_STEP(m0_0, m1_0, m2_0, m3_0); SHANI_MSG_STEP(m0_1, m1_1, m2_1, m3_1);
        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, 16);
        SHANI_MSG_STEP(m1_0, m2_0, m3_0, m0_0); SHANI_MSG_STEP(m1_1, m2_1, m3_1, m0_1);
        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, 20);
        SHANI_MSG_STEP(m2_0, m3_0, m0_0, m1_0); SHANI_MSG_STEP(m2_1, m3_1, m0_1, m1_1);
        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m2_0, m2_1, 24);
        SHANI_MSG_STEP(m3_0, m0_0, m1_0, m2_0); SHANI_MSG_STEP(m3_1, m0_1, m1_1, m2_1);
        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m3_0, m3_1, 28);

        SHANI_MSG_STEP(m0_0, m1_0, m2_0, m3_0); SHANI_MSG_STEP(m0_1, m1_1, m2_1, m3_1);
        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, 32);
        SHANI_MSG_STEP(m1_0, m2_0, m3_0, m0_0); SHANI_MSG_STEP(m1_1, m2_1, m3_1, m0_1);
        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, 36);
        SHANI_MSG_STEP(m2_0, m3_0, m0_0, m1_0); SHANI_MSG_STEP(m2_1, m3_1, m0_1, m1_1);
        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m2_0, m2_1, 40);
        SHANI_MSG_STEP(m3_0, m0_0, m1_0, m2_0); SHANI_MSG_STEP(m3_1, m0_1, m1_1, m2_1);
        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m3_0, m3_1, 44);

        SHANI_MSG_STEP(m0_0, m1_0, m2_0, m3_0); SHANI_MSG_STEP(m0_1, m1_1, m2_1, m3_1);
        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, 48);
        SHANI_MSG_STEP(m1_0, m2_0, m3_0, m0_0); SHANI_MSG_STEP(m1_1, m2_1, m3_1, m0_1);
        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, 52);
        SHANI_MSG_STEP(m2_0, m3_0, m0_0, m1_0); SHANI_MSG_STEP(m2_1, m3_1, m0_1, m1_1);
        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m2_0, m2_1, 56);
        SHANI_MSG_STEP(m3_0, m0_0, m1_0, m2_0); SHANI_MSG_STEP(m3_1, m0_1, m1_1, m2_1);
        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m3_0, m3_1, 60);

        __m128i out0_0 = _mm_add_epi32(s0_0, mid0); __m128i out1_0 = _mm_add_epi32(s1_0, mid1);
        __m128i out0_1 = _mm_add_epi32(s0_1, mid0); __m128i out1_1 = _mm_add_epi32(s1_1, mid1);

        m0_0 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_0), _mm_castsi128_ps(out1_0), _MM_SHUFFLE(2, 3, 2, 3)));
        m1_0 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_0), _mm_castsi128_ps(out1_0), _MM_SHUFFLE(0, 1, 0, 1)));
        m2_0 = c_pad_h2_2; m3_0 = c_pad_h2_3;
        m0_1 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_1), _mm_castsi128_ps(out1_1), _MM_SHUFFLE(2, 3, 2, 3)));
        m1_1 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_1), _mm_castsi128_ps(out1_1), _MM_SHUFFLE(0, 1, 0, 1)));
        m2_1 = c_pad_h2_2; m3_1 = c_pad_h2_3;

        s0_0 = init0; s1_0 = init1;
        s0_1 = init0; s1_1 = init1;

        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, 0);
        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, 4);
        SHANI_ROUND4_2_CONST(s0_0, s1_0, s0_1, s1_1, k_h2_8, k_h2_8_shuf);
        SHANI_ROUND4_2_CONST(s0_0, s1_0, s0_1, s1_1, k_h2_12, k_h2_12_shuf);

        SHANI_MSG_STEP(m0_0, m1_0, m2_0, m3_0); SHANI_MSG_STEP(m0_1, m1_1, m2_1, m3_1);
        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, 16);
        SHANI_MSG_STEP(m1_0, m2_0, m3_0, m0_0); SHANI_MSG_STEP(m1_1, m2_1, m3_1, m0_1);
        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, 20);
        SHANI_MSG_STEP(m2_0, m3_0, m0_0, m1_0); SHANI_MSG_STEP(m2_1, m3_1, m0_1, m1_1);
        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m2_0, m2_1, 24);
        SHANI_MSG_STEP(m3_0, m0_0, m1_0, m2_0); SHANI_MSG_STEP(m3_1, m0_1, m1_1, m2_1);
        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m3_0, m3_1, 28);

        SHANI_MSG_STEP(m0_0, m1_0, m2_0, m3_0); SHANI_MSG_STEP(m0_1, m1_1, m2_1, m3_1);
        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, 32);
        SHANI_MSG_STEP(m1_0, m2_0, m3_0, m0_0); SHANI_MSG_STEP(m1_1, m2_1, m3_1, m0_1);
        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, 36);
        SHANI_MSG_STEP(m2_0, m3_0, m0_0, m1_0); SHANI_MSG_STEP(m2_1, m3_1, m0_1, m1_1);
        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m2_0, m2_1, 40);
        SHANI_MSG_STEP(m3_0, m0_0, m1_0, m2_0); SHANI_MSG_STEP(m3_1, m0_1, m1_1, m2_1);
        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m3_0, m3_1, 44);

        SHANI_MSG_STEP(m0_0, m1_0, m2_0, m3_0); SHANI_MSG_STEP(m0_1, m1_1, m2_1, m3_1);
        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, 48);
        SHANI_MSG_STEP(m1_0, m2_0, m3_0, m0_0); SHANI_MSG_STEP(m1_1, m2_1, m3_1, m0_1);
        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, 52);
        SHANI_MSG_STEP(m2_0, m3_0, m0_0, m1_0); SHANI_MSG_STEP(m2_1, m3_1, m0_1, m1_1);
        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m2_0, m2_1, 56);
        SHANI_MSG_STEP(m3_0, m0_0, m1_0, m2_0); SHANI_MSG_STEP(m3_1, m0_1, m1_1, m2_1);

        __m128i kv60 = _mm_loadu_si128((const __m128i*)&K256[60]);
        __m128i k60_0 = _mm_add_epi32(m3_0, kv60);
        __m128i k60_1 = _mm_add_epi32(m3_1, kv60);

        s1_0 = _mm_sha256rnds2_epu32(s1_0, s0_0, k60_0);
        s1_1 = _mm_sha256rnds2_epu32(s1_1, s0_1, k60_1);
        s0_0 = _mm_sha256rnds2_epu32(s0_0, s1_0, _mm_shuffle_epi32(k60_0, 0x0e));
        s0_1 = _mm_sha256rnds2_epu32(s0_1, s1_1, _mm_shuffle_epi32(k60_1, 0x0e));

        __m128i f0_0 = _mm_add_epi32(s0_0, init0); __m128i f1_0 = _mm_add_epi32(s1_0, init1);
        __m128i f0_1 = _mm_add_epi32(s0_1, init0); __m128i f1_1 = _mm_add_epi32(s1_1, init1);

        if (out_digests) {
            shani_unpack_digest(f0_0, f1_0, out_digests + 32 * i);
            shani_unpack_digest(f0_1, f1_1, out_digests + 32 * (i + 1));
        }
    }

    for (; i < count; ++i) {
        uint8_t *d = out_digests ? (out_digests + 32 * i) : NULL;
        uint8_t tmp[32];
        physical_compressor_shani_single(header76, pre, start_nonce + i, d ? d : tmp);
    }
}

extern void masm_shani_2way_batch(
    const uint32_t midstate[8],
    uint32_t W0,
    uint32_t W1,
    uint32_t W2,
    uint32_t start_nonce,
    uint32_t count,
    uint8_t *out_digests
);

extern void masm_shani_interleaved_2way_batch(
    const uint32_t midstate[8],
    uint32_t W0,
    uint32_t W1,
    uint32_t W2,
    uint32_t start_nonce,
    uint32_t count,
    uint8_t *out_digests
);

extern void masm_shani_4way_batch(
    const uint32_t midstate[8],
    uint32_t W0,
    uint32_t W1,
    uint32_t W2,
    uint32_t start_nonce,
    uint32_t count,
    uint8_t *out_digests
);

extern void masm_shani_opt2way_batch(
    const uint32_t midstate[8],
    uint32_t W0,
    uint32_t W1,
    uint32_t W2,
    uint32_t start_nonce,
    uint32_t count,
    uint8_t *out_digests
);

extern void masm_candidate_A_batch(
    const uint32_t midstate[8], uint32_t W0, uint32_t W1, uint32_t W2,
    uint32_t start_nonce, uint32_t count, uint8_t *out_digests
);
extern void masm_candidate_B_batch(
    const uint32_t midstate[8], uint32_t W0, uint32_t W1, uint32_t W2,
    uint32_t start_nonce, uint32_t count, uint8_t *out_digests
);
extern void masm_candidate_C_batch(
    const uint32_t midstate[8], uint32_t W0, uint32_t W1, uint32_t W2,
    uint32_t start_nonce, uint32_t count, uint8_t *out_digests
);
extern void masm_candidate_D_batch(
    const uint32_t midstate[8], uint32_t W0, uint32_t W1, uint32_t W2,
    uint32_t start_nonce, uint32_t count, uint8_t *out_digests
);
extern void masm_energy_opt_batch(
    const uint32_t midstate[8], uint32_t W0, uint32_t W1, uint32_t W2,
    uint32_t start_nonce, uint32_t count, uint8_t *out_digests
);

EXPORT void physical_compressor_masm_2way_batch(
    const uint8_t header76[76],
    const struct Stage10Precomputed *pre,
    uint32_t start_nonce,
    uint32_t count,
    uint8_t *out_digests
) {
    uint32_t W0 = ((uint32_t)header76[64] << 24) | ((uint32_t)header76[65] << 16) |
                  ((uint32_t)header76[66] << 8)  | ((uint32_t)header76[67]);
    uint32_t W1 = ((uint32_t)header76[68] << 24) | ((uint32_t)header76[69] << 16) |
                  ((uint32_t)header76[70] << 8)  | ((uint32_t)header76[71]);
    uint32_t W2 = ((uint32_t)header76[72] << 24) | ((uint32_t)header76[73] << 16) |
                  ((uint32_t)header76[74] << 8)  | ((uint32_t)header76[75]);

    uint32_t count2 = count & ~1U;
    if (count2 > 0) {
        masm_shani_2way_batch(pre->midstate, W0, W1, W2, start_nonce, count2, out_digests);
    }
    for (uint32_t i = count2; i < count; ++i) {
        uint8_t *d = out_digests ? (out_digests + 32 * i) : NULL;
        uint8_t tmp[32];
        physical_compressor_shani_single(header76, pre, start_nonce + i, d ? d : tmp);
    }
}

EXPORT void physical_compressor_masm_interleaved_2way_batch(
    const uint8_t header76[76],
    const struct Stage10Precomputed *pre,
    uint32_t start_nonce,
    uint32_t count,
    uint8_t *out_digests
) {
    uint32_t W0 = ((uint32_t)header76[64] << 24) | ((uint32_t)header76[65] << 16) |
                  ((uint32_t)header76[66] << 8)  | ((uint32_t)header76[67]);
    uint32_t W1 = ((uint32_t)header76[68] << 24) | ((uint32_t)header76[69] << 16) |
                  ((uint32_t)header76[70] << 8)  | ((uint32_t)header76[71]);
    uint32_t W2 = ((uint32_t)header76[72] << 24) | ((uint32_t)header76[73] << 16) |
                  ((uint32_t)header76[74] << 8)  | ((uint32_t)header76[75]);

    uint32_t count2 = count & ~1U;
    if (count2 > 0) {
        masm_shani_interleaved_2way_batch(pre->midstate, W0, W1, W2, start_nonce, count2, out_digests);
    }
    for (uint32_t i = count2; i < count; ++i) {
        uint8_t *d = out_digests ? (out_digests + 32 * i) : NULL;
        uint8_t tmp[32];
        physical_compressor_shani_single(header76, pre, start_nonce + i, d ? d : tmp);
    }
}

EXPORT void physical_compressor_masm_4way_batch(
    const uint8_t header76[76],
    const struct Stage10Precomputed *pre,
    uint32_t start_nonce,
    uint32_t count,
    uint8_t *out_digests
) {
    uint32_t W0 = ((uint32_t)header76[64] << 24) | ((uint32_t)header76[65] << 16) |
                  ((uint32_t)header76[66] << 8)  | ((uint32_t)header76[67]);
    uint32_t W1 = ((uint32_t)header76[68] << 24) | ((uint32_t)header76[69] << 16) |
                  ((uint32_t)header76[70] << 8)  | ((uint32_t)header76[71]);
    uint32_t W2 = ((uint32_t)header76[72] << 24) | ((uint32_t)header76[73] << 16) |
                  ((uint32_t)header76[74] << 8)  | ((uint32_t)header76[75]);

    uint32_t count4 = count & ~3U;
    if (count4 > 0) {
        masm_shani_4way_batch(pre->midstate, W0, W1, W2, start_nonce, count4, out_digests);
    }
    for (uint32_t i = count4; i < count; ++i) {
        uint8_t *d = out_digests ? (out_digests + 32 * i) : NULL;
        uint8_t tmp[32];
        physical_compressor_shani_single(header76, pre, start_nonce + i, d ? d : tmp);
    }
}

EXPORT void physical_compressor_masm_opt2way_batch(
    const uint8_t header76[76],
    const struct Stage10Precomputed *pre,
    uint32_t start_nonce,
    uint32_t count,
    uint8_t *out_digests
) {
    uint32_t W0 = ((uint32_t)header76[64] << 24) | ((uint32_t)header76[65] << 16) |
                  ((uint32_t)header76[66] << 8)  | ((uint32_t)header76[67]);
    uint32_t W1 = ((uint32_t)header76[68] << 24) | ((uint32_t)header76[69] << 16) |
                  ((uint32_t)header76[70] << 8)  | ((uint32_t)header76[71]);
    uint32_t W2 = ((uint32_t)header76[72] << 24) | ((uint32_t)header76[73] << 16) |
                  ((uint32_t)header76[74] << 8)  | ((uint32_t)header76[75]);

    uint32_t count2 = count & ~1U;
    if (count2 > 0) {
        masm_shani_opt2way_batch(pre->midstate, W0, W1, W2, start_nonce, count2, out_digests);
    }
    for (uint32_t i = count2; i < count; ++i) {
        uint8_t *d = out_digests ? (out_digests + 32 * i) : NULL;
        uint8_t tmp[32];
        physical_compressor_shani_single(header76, pre, start_nonce + i, d ? d : tmp);
    }
}

#define DEFINE_MASM_WRAPPER(func_name, masm_proc) \
EXPORT void func_name( \
    const uint8_t header76[76], \
    const struct Stage10Precomputed *pre, \
    uint32_t start_nonce, \
    uint32_t count, \
    uint8_t *out_digests \
) { \
    uint32_t W0 = ((uint32_t)header76[64] << 24) | ((uint32_t)header76[65] << 16) | \
                  ((uint32_t)header76[66] << 8)  | ((uint32_t)header76[67]); \
    uint32_t W1 = ((uint32_t)header76[68] << 24) | ((uint32_t)header76[69] << 16) | \
                  ((uint32_t)header76[70] << 8)  | ((uint32_t)header76[71]); \
    uint32_t W2 = ((uint32_t)header76[72] << 24) | ((uint32_t)header76[73] << 16) | \
                  ((uint32_t)header76[74] << 8)  | ((uint32_t)header76[75]); \
    uint32_t count2 = count & ~1U; \
    if (count2 > 0) { \
        masm_proc(pre->midstate, W0, W1, W2, start_nonce, count2, out_digests); \
    } \
    for (uint32_t i = count2; i < count; ++i) { \
        uint8_t *d = out_digests ? (out_digests + 32 * i) : NULL; \
        uint8_t tmp[32]; \
        physical_compressor_shani_single(header76, pre, start_nonce + i, d ? d : tmp); \
    } \
}

DEFINE_MASM_WRAPPER(physical_compressor_masm_cand_a_batch, masm_candidate_A_batch)
DEFINE_MASM_WRAPPER(physical_compressor_masm_cand_b_batch, masm_candidate_B_batch)
DEFINE_MASM_WRAPPER(physical_compressor_masm_cand_c_batch, masm_candidate_C_batch)
DEFINE_MASM_WRAPPER(physical_compressor_masm_cand_d_batch, masm_candidate_D_batch)
DEFINE_MASM_WRAPPER(physical_compressor_masm_energy_opt_batch, masm_energy_opt_batch)

EXPORT void physical_compressor_shani_4way_batch(
    const uint8_t header76[76],
    const struct Stage10Precomputed *pre,
    uint32_t start_nonce,
    uint32_t count,
    uint8_t *out_digests
) {
    uint32_t W0 = ((uint32_t)header76[64] << 24) | ((uint32_t)header76[65] << 16) |
                  ((uint32_t)header76[66] << 8)  | ((uint32_t)header76[67]);
    uint32_t W1 = ((uint32_t)header76[68] << 24) | ((uint32_t)header76[69] << 16) |
                  ((uint32_t)header76[70] << 8)  | ((uint32_t)header76[71]);
    uint32_t W2 = ((uint32_t)header76[72] << 24) | ((uint32_t)header76[73] << 16) |
                  ((uint32_t)header76[74] << 8)  | ((uint32_t)header76[75]);

    __m128i mid0 = _mm_set_epi32((int)pre->midstate[0], (int)pre->midstate[1], (int)pre->midstate[4], (int)pre->midstate[5]);
    __m128i mid1 = _mm_set_epi32((int)pre->midstate[2], (int)pre->midstate[3], (int)pre->midstate[6], (int)pre->midstate[7]);

    __m128i c_pad_h1_1 = _mm_set_epi32(0, 0, 0, (int)0x80000000U);
    __m128i c_pad_h1_3 = _mm_set_epi32(0x00000280, 0, 0, 0);

    __m128i c_pad_h2_2 = _mm_set_epi32(0, 0, 0, (int)0x80000000U);
    __m128i c_pad_h2_3 = _mm_set_epi32(0x00000100, 0, 0, 0);

    __m128i init0 = _mm_set_epi32((int)H256_INIT[0], (int)H256_INIT[1], (int)H256_INIT[4], (int)H256_INIT[5]);
    __m128i init1 = _mm_set_epi32((int)H256_INIT[2], (int)H256_INIT[3], (int)H256_INIT[6], (int)H256_INIT[7]);

    uint32_t i = 0;
    uint32_t count4 = count >= 4 ? count - 3 : 0;

    for (; i < count4; i += 4) {
        uint32_t n0 = start_nonce + i;
        uint32_t n1 = start_nonce + i + 1;
        uint32_t n2 = start_nonce + i + 2;
        uint32_t n3 = start_nonce + i + 3;

        __m128i m0_0 = _mm_set_epi32((int)bswap32(n0), (int)W2, (int)W1, (int)W0);
        __m128i m1_0 = c_pad_h1_1, m2_0 = _mm_setzero_si128(), m3_0 = c_pad_h1_3;
        __m128i m0_1 = _mm_set_epi32((int)bswap32(n1), (int)W2, (int)W1, (int)W0);
        __m128i m1_1 = c_pad_h1_1, m2_1 = _mm_setzero_si128(), m3_1 = c_pad_h1_3;
        __m128i m0_2 = _mm_set_epi32((int)bswap32(n2), (int)W2, (int)W1, (int)W0);
        __m128i m1_2 = c_pad_h1_1, m2_2 = _mm_setzero_si128(), m3_2 = c_pad_h1_3;
        __m128i m0_3 = _mm_set_epi32((int)bswap32(n3), (int)W2, (int)W1, (int)W0);
        __m128i m1_3 = c_pad_h1_1, m2_3 = _mm_setzero_si128(), m3_3 = c_pad_h1_3;

        __m128i s0_0 = mid0, s1_0 = mid1;
        __m128i s0_1 = mid0, s1_1 = mid1;
        __m128i s0_2 = mid0, s1_2 = mid1;
        __m128i s0_3 = mid0, s1_3 = mid1;

        /* Rounds 0..15 */
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m0_0, m0_1, m0_2, m0_3, 0);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m1_0, m1_1, m1_2, m1_3, 4);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m2_0, m2_1, m2_2, m2_3, 8);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m3_0, m3_1, m3_2, m3_3, 12);

        /* Rounds 16..63 */
        SHANI_MSG_STEP(m0_0, m1_0, m2_0, m3_0); SHANI_MSG_STEP(m0_1, m1_1, m2_1, m3_1);
        SHANI_MSG_STEP(m0_2, m1_2, m2_2, m3_2); SHANI_MSG_STEP(m0_3, m1_3, m2_3, m3_3);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m0_0, m0_1, m0_2, m0_3, 16);

        SHANI_MSG_STEP(m1_0, m2_0, m3_0, m0_0); SHANI_MSG_STEP(m1_1, m2_1, m3_1, m0_1);
        SHANI_MSG_STEP(m1_2, m2_2, m3_2, m0_2); SHANI_MSG_STEP(m1_3, m2_3, m3_3, m0_3);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m1_0, m1_1, m1_2, m1_3, 20);

        SHANI_MSG_STEP(m2_0, m3_0, m0_0, m1_0); SHANI_MSG_STEP(m2_1, m3_1, m0_1, m1_1);
        SHANI_MSG_STEP(m2_2, m3_2, m0_2, m1_2); SHANI_MSG_STEP(m2_3, m3_3, m0_3, m1_3);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m2_0, m2_1, m2_2, m2_3, 24);

        SHANI_MSG_STEP(m3_0, m0_0, m1_0, m2_0); SHANI_MSG_STEP(m3_1, m0_1, m1_1, m2_1);
        SHANI_MSG_STEP(m3_2, m0_2, m1_2, m2_2); SHANI_MSG_STEP(m3_3, m0_3, m1_3, m2_3);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m3_0, m3_1, m3_2, m3_3, 28);

        SHANI_MSG_STEP(m0_0, m1_0, m2_0, m3_0); SHANI_MSG_STEP(m0_1, m1_1, m2_1, m3_1);
        SHANI_MSG_STEP(m0_2, m1_2, m2_2, m3_2); SHANI_MSG_STEP(m0_3, m1_3, m2_3, m3_3);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m0_0, m0_1, m0_2, m0_3, 32);

        SHANI_MSG_STEP(m1_0, m2_0, m3_0, m0_0); SHANI_MSG_STEP(m1_1, m2_1, m3_1, m0_1);
        SHANI_MSG_STEP(m1_2, m2_2, m3_2, m0_2); SHANI_MSG_STEP(m1_3, m2_3, m3_3, m0_3);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m1_0, m1_1, m1_2, m1_3, 36);

        SHANI_MSG_STEP(m2_0, m3_0, m0_0, m1_0); SHANI_MSG_STEP(m2_1, m3_1, m0_1, m1_1);
        SHANI_MSG_STEP(m2_2, m3_2, m0_2, m1_2); SHANI_MSG_STEP(m2_3, m3_3, m0_3, m1_3);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m2_0, m2_1, m2_2, m2_3, 40);

        SHANI_MSG_STEP(m3_0, m0_0, m1_0, m2_0); SHANI_MSG_STEP(m3_1, m0_1, m1_1, m2_1);
        SHANI_MSG_STEP(m3_2, m0_2, m1_2, m2_2); SHANI_MSG_STEP(m3_3, m0_3, m1_3, m2_3);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m3_0, m3_1, m3_2, m3_3, 44);

        SHANI_MSG_STEP(m0_0, m1_0, m2_0, m3_0); SHANI_MSG_STEP(m0_1, m1_1, m2_1, m3_1);
        SHANI_MSG_STEP(m0_2, m1_2, m2_2, m3_2); SHANI_MSG_STEP(m0_3, m1_3, m2_3, m3_3);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m0_0, m0_1, m0_2, m0_3, 48);

        SHANI_MSG_STEP(m1_0, m2_0, m3_0, m0_0); SHANI_MSG_STEP(m1_1, m2_1, m3_1, m0_1);
        SHANI_MSG_STEP(m1_2, m2_2, m3_2, m0_2); SHANI_MSG_STEP(m1_3, m2_3, m3_3, m0_3);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m1_0, m1_1, m1_2, m1_3, 52);

        SHANI_MSG_STEP(m2_0, m3_0, m0_0, m1_0); SHANI_MSG_STEP(m2_1, m3_1, m0_1, m1_1);
        SHANI_MSG_STEP(m2_2, m3_2, m0_2, m1_2); SHANI_MSG_STEP(m2_3, m3_3, m0_3, m1_3);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m2_0, m2_1, m2_2, m2_3, 56);

        SHANI_MSG_STEP(m3_0, m0_0, m1_0, m2_0); SHANI_MSG_STEP(m3_1, m0_1, m1_1, m2_1);
        SHANI_MSG_STEP(m3_2, m0_2, m1_2, m2_2); SHANI_MSG_STEP(m3_3, m0_3, m1_3, m2_3);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m3_0, m3_1, m3_2, m3_3, 60);

        /* Hash #1 output */
        __m128i out0_0 = _mm_add_epi32(s0_0, mid0); __m128i out1_0 = _mm_add_epi32(s1_0, mid1);
        __m128i out0_1 = _mm_add_epi32(s0_1, mid0); __m128i out1_1 = _mm_add_epi32(s1_1, mid1);
        __m128i out0_2 = _mm_add_epi32(s0_2, mid0); __m128i out1_2 = _mm_add_epi32(s1_2, mid1);
        __m128i out0_3 = _mm_add_epi32(s0_3, mid0); __m128i out1_3 = _mm_add_epi32(s1_3, mid1);

        /* Hash #2 schedule (Zero-copy in-register transition) */
        m0_0 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_0), _mm_castsi128_ps(out1_0), _MM_SHUFFLE(2, 3, 2, 3)));
        m1_0 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_0), _mm_castsi128_ps(out1_0), _MM_SHUFFLE(0, 1, 0, 1)));
        m2_0 = c_pad_h2_2; m3_0 = c_pad_h2_3;

        m0_1 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_1), _mm_castsi128_ps(out1_1), _MM_SHUFFLE(2, 3, 2, 3)));
        m1_1 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_1), _mm_castsi128_ps(out1_1), _MM_SHUFFLE(0, 1, 0, 1)));
        m2_1 = c_pad_h2_2; m3_1 = c_pad_h2_3;

        m0_2 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_2), _mm_castsi128_ps(out1_2), _MM_SHUFFLE(2, 3, 2, 3)));
        m1_2 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_2), _mm_castsi128_ps(out1_2), _MM_SHUFFLE(0, 1, 0, 1)));
        m2_2 = c_pad_h2_2; m3_2 = c_pad_h2_3;

        m0_3 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_3), _mm_castsi128_ps(out1_3), _MM_SHUFFLE(2, 3, 2, 3)));
        m1_3 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_3), _mm_castsi128_ps(out1_3), _MM_SHUFFLE(0, 1, 0, 1)));
        m2_3 = c_pad_h2_2; m3_3 = c_pad_h2_3;

        s0_0 = init0; s1_0 = init1;
        s0_1 = init0; s1_1 = init1;
        s0_2 = init0; s1_2 = init1;
        s0_3 = init0; s1_3 = init1;

        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m0_0, m0_1, m0_2, m0_3, 0);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m1_0, m1_1, m1_2, m1_3, 4);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m2_0, m2_1, m2_2, m2_3, 8);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m3_0, m3_1, m3_2, m3_3, 12);

        SHANI_MSG_STEP(m0_0, m1_0, m2_0, m3_0); SHANI_MSG_STEP(m0_1, m1_1, m2_1, m3_1);
        SHANI_MSG_STEP(m0_2, m1_2, m2_2, m3_2); SHANI_MSG_STEP(m0_3, m1_3, m2_3, m3_3);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m0_0, m0_1, m0_2, m0_3, 16);

        SHANI_MSG_STEP(m1_0, m2_0, m3_0, m0_0); SHANI_MSG_STEP(m1_1, m2_1, m3_1, m0_1);
        SHANI_MSG_STEP(m1_2, m2_2, m3_2, m0_2); SHANI_MSG_STEP(m1_3, m2_3, m3_3, m0_3);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m1_0, m1_1, m1_2, m1_3, 20);

        SHANI_MSG_STEP(m2_0, m3_0, m0_0, m1_0); SHANI_MSG_STEP(m2_1, m3_1, m0_1, m1_1);
        SHANI_MSG_STEP(m2_2, m3_2, m0_2, m1_2); SHANI_MSG_STEP(m2_3, m3_3, m0_3, m1_3);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m2_0, m2_1, m2_2, m2_3, 24);

        SHANI_MSG_STEP(m3_0, m0_0, m1_0, m2_0); SHANI_MSG_STEP(m3_1, m0_1, m1_1, m2_1);
        SHANI_MSG_STEP(m3_2, m0_2, m1_2, m2_2); SHANI_MSG_STEP(m3_3, m0_3, m1_3, m2_3);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m3_0, m3_1, m3_2, m3_3, 28);

        SHANI_MSG_STEP(m0_0, m1_0, m2_0, m3_0); SHANI_MSG_STEP(m0_1, m1_1, m2_1, m3_1);
        SHANI_MSG_STEP(m0_2, m1_2, m2_2, m3_2); SHANI_MSG_STEP(m0_3, m1_3, m2_3, m3_3);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m0_0, m0_1, m0_2, m0_3, 32);

        SHANI_MSG_STEP(m1_0, m2_0, m3_0, m0_0); SHANI_MSG_STEP(m1_1, m2_1, m3_1, m0_1);
        SHANI_MSG_STEP(m1_2, m2_2, m3_2, m0_2); SHANI_MSG_STEP(m1_3, m2_3, m3_3, m0_3);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m1_0, m1_1, m1_2, m1_3, 36);

        SHANI_MSG_STEP(m2_0, m3_0, m0_0, m1_0); SHANI_MSG_STEP(m2_1, m3_1, m0_1, m1_1);
        SHANI_MSG_STEP(m2_2, m3_2, m0_2, m1_2); SHANI_MSG_STEP(m2_3, m3_3, m0_3, m1_3);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m2_0, m2_1, m2_2, m2_3, 40);

        SHANI_MSG_STEP(m3_0, m0_0, m1_0, m2_0); SHANI_MSG_STEP(m3_1, m0_1, m1_1, m2_1);
        SHANI_MSG_STEP(m3_2, m0_2, m1_2, m2_2); SHANI_MSG_STEP(m3_3, m0_3, m1_3, m2_3);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m3_0, m3_1, m3_2, m3_3, 44);

        SHANI_MSG_STEP(m0_0, m1_0, m2_0, m3_0); SHANI_MSG_STEP(m0_1, m1_1, m2_1, m3_1);
        SHANI_MSG_STEP(m0_2, m1_2, m2_2, m3_2); SHANI_MSG_STEP(m0_3, m1_3, m2_3, m3_3);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m0_0, m0_1, m0_2, m0_3, 48);

        SHANI_MSG_STEP(m1_0, m2_0, m3_0, m0_0); SHANI_MSG_STEP(m1_1, m2_1, m3_1, m0_1);
        SHANI_MSG_STEP(m1_2, m2_2, m3_2, m0_2); SHANI_MSG_STEP(m1_3, m2_3, m3_3, m0_3);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m1_0, m1_1, m1_2, m1_3, 52);

        SHANI_MSG_STEP(m2_0, m3_0, m0_0, m1_0); SHANI_MSG_STEP(m2_1, m3_1, m0_1, m1_1);
        SHANI_MSG_STEP(m2_2, m3_2, m0_2, m1_2); SHANI_MSG_STEP(m2_3, m3_3, m0_3, m1_3);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m2_0, m2_1, m2_2, m2_3, 56);

        SHANI_MSG_STEP(m3_0, m0_0, m1_0, m2_0); SHANI_MSG_STEP(m3_1, m0_1, m1_1, m2_1);
        SHANI_MSG_STEP(m3_2, m0_2, m1_2, m2_2); SHANI_MSG_STEP(m3_3, m0_3, m1_3, m2_3);

        /* Rounds 60..63 */
        __m128i kv60 = _mm_loadu_si128((const __m128i*)&K256[60]);
        __m128i k60_0 = _mm_add_epi32(m3_0, kv60);
        __m128i k60_1 = _mm_add_epi32(m3_1, kv60);
        __m128i k60_2 = _mm_add_epi32(m3_2, kv60);
        __m128i k60_3 = _mm_add_epi32(m3_3, kv60);

        s1_0 = _mm_sha256rnds2_epu32(s1_0, s0_0, k60_0);
        s1_1 = _mm_sha256rnds2_epu32(s1_1, s0_1, k60_1);
        s1_2 = _mm_sha256rnds2_epu32(s1_2, s0_2, k60_2);
        s1_3 = _mm_sha256rnds2_epu32(s1_3, s0_3, k60_3);

        s0_0 = _mm_sha256rnds2_epu32(s0_0, s1_0, _mm_shuffle_epi32(k60_0, 0x0e));
        s0_1 = _mm_sha256rnds2_epu32(s0_1, s1_1, _mm_shuffle_epi32(k60_1, 0x0e));
        s0_2 = _mm_sha256rnds2_epu32(s0_2, s1_2, _mm_shuffle_epi32(k60_2, 0x0e));
        s0_3 = _mm_sha256rnds2_epu32(s0_3, s1_3, _mm_shuffle_epi32(k60_3, 0x0e));

        __m128i f0_0 = _mm_add_epi32(s0_0, init0); __m128i f1_0 = _mm_add_epi32(s1_0, init1);
        __m128i f0_1 = _mm_add_epi32(s0_1, init0); __m128i f1_1 = _mm_add_epi32(s1_1, init1);
        __m128i f0_2 = _mm_add_epi32(s0_2, init0); __m128i f1_2 = _mm_add_epi32(s1_2, init1);
        __m128i f0_3 = _mm_add_epi32(s0_3, init0); __m128i f1_3 = _mm_add_epi32(s1_3, init1);

        if (out_digests) {
            shani_unpack_digest(f0_0, f1_0, out_digests + 32 * i);
            shani_unpack_digest(f0_1, f1_1, out_digests + 32 * (i + 1));
            shani_unpack_digest(f0_2, f1_2, out_digests + 32 * (i + 2));
            shani_unpack_digest(f0_3, f1_3, out_digests + 32 * (i + 3));
        }
    }

    for (; i < count; ++i) {
        uint8_t *d = out_digests ? (out_digests + 32 * i) : NULL;
        uint8_t tmp[32];
        physical_compressor_shani_single(header76, pre, start_nonce + i, d ? d : tmp);
    }
}

/* Multi-Threaded Native Work Context */
typedef struct {
    int impl_type;
    const uint8_t *header76;
    const struct Stage10Precomputed *pre;
    uint32_t start_nonce;
    uint32_t count;
    uint8_t *out_digests;
    int core_affinity;
} ThreadWorkContext;

#if defined(_WIN32) || defined(_WIN64)
static HANDLE g_start_events[16] = {NULL};
static HANDLE g_done_events[16] = {NULL};
static HANDLE g_worker_threads[16] = {NULL};
static ThreadWorkContext g_worker_contexts[16];
static volatile LONG g_worker_shutdown = 0;
static int g_pool_init_done = 0;

static DWORD WINAPI persistent_worker_proc(LPVOID param) {
    int tid = (int)(intptr_t)param;
    while (!g_worker_shutdown) {
        DWORD wait_res = WaitForSingleObject(g_start_events[tid], INFINITE);
        if (g_worker_shutdown || wait_res != WAIT_OBJECT_0) break;

        ThreadWorkContext *ctx = &g_worker_contexts[tid];
        if (ctx->core_affinity >= 0) {
            DWORD_PTR mask = ((DWORD_PTR)1) << ctx->core_affinity;
            SetThreadAffinityMask(GetCurrentThread(), mask);
        }
        if (ctx->impl_type == 30 || ctx->impl_type == 31) {
            physical_compressor_masm_energy_opt_batch(ctx->header76, ctx->pre, ctx->start_nonce, ctx->count, ctx->out_digests);
        } else if (ctx->impl_type == 28 || ctx->impl_type == 29) {
            physical_compressor_masm_cand_d_batch(ctx->header76, ctx->pre, ctx->start_nonce, ctx->count, ctx->out_digests);
        } else if (ctx->impl_type == 26 || ctx->impl_type == 27) {
            physical_compressor_masm_cand_c_batch(ctx->header76, ctx->pre, ctx->start_nonce, ctx->count, ctx->out_digests);
        } else if (ctx->impl_type == 24 || ctx->impl_type == 25) {
            physical_compressor_masm_cand_b_batch(ctx->header76, ctx->pre, ctx->start_nonce, ctx->count, ctx->out_digests);
        } else if (ctx->impl_type == 22 || ctx->impl_type == 23) {
            physical_compressor_masm_cand_a_batch(ctx->header76, ctx->pre, ctx->start_nonce, ctx->count, ctx->out_digests);
        } else if (ctx->impl_type == 20 || ctx->impl_type == 21) {
            physical_compressor_masm_opt2way_batch(ctx->header76, ctx->pre, ctx->start_nonce, ctx->count, ctx->out_digests);
        } else if (ctx->impl_type == 16 || ctx->impl_type == 17) {
            physical_compressor_masm_interleaved_2way_batch(ctx->header76, ctx->pre, ctx->start_nonce, ctx->count, ctx->out_digests);
        } else if (ctx->impl_type == 18 || ctx->impl_type == 19) {
            physical_compressor_masm_4way_batch(ctx->header76, ctx->pre, ctx->start_nonce, ctx->count, ctx->out_digests);
        } else if (ctx->impl_type >= 13) {
            physical_compressor_masm_2way_batch(ctx->header76, ctx->pre, ctx->start_nonce, ctx->count, ctx->out_digests);
        } else if (ctx->impl_type >= 10) {
            physical_compressor_shani_2way_batch(ctx->header76, ctx->pre, ctx->start_nonce, ctx->count, ctx->out_digests);
        } else {
            physical_compressor_shani_4way_batch(ctx->header76, ctx->pre, ctx->start_nonce, ctx->count, ctx->out_digests);
        }

        SetEvent(g_done_events[tid]);
    }
    return 0;
}

static void ensure_pool_initialized(void) {
    if (g_pool_init_done) return;
    for (int t = 0; t < 16; ++t) {
        g_start_events[t] = CreateEvent(NULL, FALSE, FALSE, NULL);
        g_done_events[t] = CreateEvent(NULL, FALSE, FALSE, NULL);
        g_worker_threads[t] = CreateThread(NULL, 0, persistent_worker_proc, (LPVOID)(intptr_t)t, 0, NULL);
    }
    g_pool_init_done = 1;
}

EXPORT void execute_batch_multithreaded(
    int impl_type,
    const uint8_t header76[76],
    uint32_t start_nonce,
    uint32_t total_count,
    int num_threads,
    int core_mode, /* 0=P-cores, 1=E-cores, 2=All Cores, 3=All Threads */
    uint8_t *out_digests
) {
    struct Stage10Precomputed pre;
    stage10_precompute(header76, &pre);

    if (num_threads < 1) num_threads = 1;


    ensure_pool_initialized();

    /* Core mappings for 12th Gen Intel Core i5-12450HX (8 cores, 12 threads) */
    static const int p_cores[4] = {0, 2, 4, 6};
    static const int e_cores[4] = {8, 9, 10, 11};
    static const int all_cores[8] = {0, 2, 4, 6, 8, 9, 10, 11};
    static const int all_threads[12] = {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11};

    const int *assigned_cores = all_cores;
    int max_avail = 8;
    if (core_mode == 0) { assigned_cores = p_cores; max_avail = 4; }
    else if (core_mode == 1) { assigned_cores = e_cores; max_avail = 4; }
    else if (core_mode == 3) { assigned_cores = all_threads; max_avail = 12; }

    int actual_threads = num_threads < max_avail ? num_threads : max_avail;
    uint32_t curr_start = start_nonce;

    if (core_mode == 2 && actual_threads == 8) {
        uint32_t p_count = (uint32_t)(((uint64_t)total_count * 148) / 1000);
        uint32_t e_count = (uint32_t)(((uint64_t)total_count * 102) / 1000);
        for (int t = 0; t < 8; ++t) {
            uint32_t t_count = (t < 4) ? p_count : e_count;
            if (t == 7) {
                t_count = (start_nonce + total_count) - curr_start;
            }
            g_worker_contexts[t].impl_type = impl_type;
            g_worker_contexts[t].header76 = header76;
            g_worker_contexts[t].pre = &pre;
            g_worker_contexts[t].start_nonce = curr_start;
            g_worker_contexts[t].count = t_count;
            g_worker_contexts[t].out_digests = out_digests ? (out_digests + 32 * (curr_start - start_nonce)) : NULL;
            g_worker_contexts[t].core_affinity = assigned_cores[t];
            curr_start += t_count;
        }
    } else {
        uint32_t chunk = total_count / actual_threads;
        uint32_t rem = total_count % actual_threads;
        for (int t = 0; t < actual_threads; ++t) {
            uint32_t t_count = chunk + (t < (int)rem ? 1 : 0);
            g_worker_contexts[t].impl_type = impl_type;
            g_worker_contexts[t].header76 = header76;
            g_worker_contexts[t].pre = &pre;
            g_worker_contexts[t].start_nonce = curr_start;
            g_worker_contexts[t].count = t_count;
            g_worker_contexts[t].out_digests = out_digests ? (out_digests + 32 * (curr_start - start_nonce)) : NULL;
            g_worker_contexts[t].core_affinity = assigned_cores[t % max_avail];
            curr_start += t_count;
        }
    }

    /* Signal all workers to start simultaneously */
    for (int t = 0; t < actual_threads; ++t) {
        SetEvent(g_start_events[t]);
    }

    /* Wait for all workers to finish */
    WaitForMultipleObjects(actual_threads, g_done_events, TRUE, INFINITE);
}
#endif

typedef enum {
    IMPL_ORIGINAL_BASELINE = 0,
    IMPL_STAGE10_SCALAR    = 1,
    IMPL_STAGE20_PHYSICAL  = 2,
    IMPL_PHYSICAL_COMPRESSOR_AVX2 = 3,
    IMPL_PHYSICAL_COMPRESSOR_SHANI = 4,
    IMPL_STAGE10_COMBINED_AVX2 = 5,
    IMPL_STAGE10_COMBINED_SHANI = 6,
    IMPL_STAGE10_COMBINED_SHANI_MT8 = 7,
    IMPL_STAGE10_COMBINED_SHANI_MTP = 8,
    IMPL_STAGE10_COMBINED_SHANI_MTE = 9
} ImplType;

EXPORT uint64_t get_hardware_cycles(void) {
    return __rdtsc();
}

EXPORT void set_cpu_affinity(int core_id) {
#if defined(_WIN32) || defined(_WIN64)
    DWORD_PTR mask = ((DWORD_PTR)1) << core_id;
    SetThreadAffinityMask(GetCurrentThread(), mask);
#else
    cpu_set_t cpuset;
    CPU_ZERO(&cpuset);
    CPU_SET(core_id, &cpuset);
    pthread_setaffinity_np(pthread_self(), sizeof(cpu_set_t), &cpuset);
#endif
}

EXPORT void execute_batch(
    int impl_type,
    const uint8_t header76[76],
    uint32_t start_nonce,
    uint32_t count,
    uint8_t *out_digests /* count * 32 bytes or NULL */
) {
    struct Stage10Precomputed pre;
    if (impl_type != IMPL_ORIGINAL_BASELINE) {
        stage10_precompute(header76, &pre);
    }

    if (impl_type == IMPL_ORIGINAL_BASELINE) {
        for (uint32_t i = 0; i < count; ++i) {
            uint8_t *d = out_digests ? (out_digests + 32 * i) : NULL;
            uint8_t tmp[32];
            original_baseline_hash(header76, start_nonce + i, d ? d : tmp);
        }
    } else if (impl_type == IMPL_STAGE10_SCALAR || impl_type == IMPL_STAGE20_PHYSICAL) {
        for (uint32_t i = 0; i < count; ++i) {
            uint8_t *d = out_digests ? (out_digests + 32 * i) : NULL;
            uint8_t tmp[32];
            stage10_hash_single(&pre, start_nonce + i, d ? d : tmp);
        }
    }
#if defined(__x86_64__) || defined(_M_X64)
    else if (impl_type == IMPL_PHYSICAL_COMPRESSOR_AVX2 || impl_type == IMPL_STAGE10_COMBINED_AVX2) {
        uint32_t i = 0;
        uint8_t batch_digests[8][32];
        for (; i + 8 <= count; i += 8) {
            uint8_t (*d_ptr)[32] = out_digests ? (uint8_t(*)[32])(out_digests + 32 * i) : batch_digests;
            physical_compressor_avx2_batch(header76, &pre, start_nonce + i, d_ptr);
        }
        for (; i < count; ++i) {
            uint8_t *d = out_digests ? (out_digests + 32 * i) : NULL;
            uint8_t tmp[32];
            stage10_hash_single(&pre, start_nonce + i, d ? d : tmp);
        }
    }
#endif
    else if (impl_type == IMPL_PHYSICAL_COMPRESSOR_SHANI) {
        for (uint32_t i = 0; i < count; ++i) {
            uint8_t *d = out_digests ? (out_digests + 32 * i) : NULL;
            uint8_t tmp[32];
            physical_compressor_shani_single(header76, &pre, start_nonce + i, d ? d : tmp);
        }
    }
    else if (impl_type == IMPL_STAGE10_COMBINED_SHANI || impl_type == 6) {
        physical_compressor_shani_4way_batch(header76, &pre, start_nonce, count, out_digests);
    }
    else if (impl_type == 7) {
        /* Multi-threaded all 8 physical cores */
        execute_batch_multithreaded(impl_type, header76, start_nonce, count, 8, 2, out_digests);
    }
    else if (impl_type == 8) {
        /* Multi-threaded 4 P-cores */
        execute_batch_multithreaded(impl_type, header76, start_nonce, count, 4, 0, out_digests);
    }
    else if (impl_type == 9) {
        /* Multi-threaded 4 E-cores */
        execute_batch_multithreaded(impl_type, header76, start_nonce, count, 4, 1, out_digests);
    }
    else if (impl_type == 10) {
        /* Single-threaded 2-way zero-spill SHA-NI */
        physical_compressor_shani_2way_batch(header76, &pre, start_nonce, count, out_digests);
    }
    else if (impl_type == 11) {
        /* Multi-threaded 4 E-cores (2-way zero-spill SHA-NI) */
        execute_batch_multithreaded(impl_type, header76, start_nonce, count, 4, 1, out_digests);
    }
    else if (impl_type == 12) {
        /* Multi-threaded 8 cores (2-way zero-spill SHA-NI) */
        execute_batch_multithreaded(impl_type, header76, start_nonce, count, 8, 2, out_digests);
    }
    else if (impl_type == 13) {
        /* Single-threaded MASM zero-spill SHA-NI */
        physical_compressor_masm_2way_batch(header76, &pre, start_nonce, count, out_digests);
    }
    else if (impl_type == 14) {
        /* Multi-threaded 4 E-cores (MASM zero-spill SHA-NI) */
        execute_batch_multithreaded(impl_type, header76, start_nonce, count, 4, 1, out_digests);
    }
    else if (impl_type == 15) {
        /* Multi-threaded 8 cores (MASM zero-spill SHA-NI) */
        execute_batch_multithreaded(impl_type, header76, start_nonce, count, 8, 2, out_digests);
    }
    else if (impl_type == 16) {
        /* Single-threaded MASM interleaved 2-way SHA-NI */
        physical_compressor_masm_interleaved_2way_batch(header76, &pre, start_nonce, count, out_digests);
    }
    else if (impl_type == 17) {
        /* Multi-threaded 4 E-cores (MASM interleaved 2-way SHA-NI) */
        execute_batch_multithreaded(impl_type, header76, start_nonce, count, 4, 1, out_digests);
    }
    else if (impl_type == 18) {
        /* Single-threaded MASM 4-way SHA-NI */
        physical_compressor_masm_4way_batch(header76, &pre, start_nonce, count, out_digests);
    }
    else if (impl_type == 19) {
        /* Multi-threaded 4 E-cores (MASM 4-way SHA-NI) */
        execute_batch_multithreaded(impl_type, header76, start_nonce, count, 4, 1, out_digests);
    }
    else if (impl_type == 20) {
        /* Single-threaded MASM optimized 2-way SHA-NI */
        physical_compressor_masm_opt2way_batch(header76, &pre, start_nonce, count, out_digests);
    }
    else if (impl_type == 21) {
        /* Multi-threaded 4 E-cores (MASM optimized 2-way SHA-NI) */
        execute_batch_multithreaded(impl_type, header76, start_nonce, count, 4, 1, out_digests);
    }
    else if (impl_type == 22) {
        physical_compressor_masm_cand_a_batch(header76, &pre, start_nonce, count, out_digests);
    }
    else if (impl_type == 23) {
        execute_batch_multithreaded(impl_type, header76, start_nonce, count, 4, 1, out_digests);
    }
    else if (impl_type == 24) {
        physical_compressor_masm_cand_b_batch(header76, &pre, start_nonce, count, out_digests);
    }
    else if (impl_type == 25) {
        execute_batch_multithreaded(impl_type, header76, start_nonce, count, 4, 1, out_digests);
    }
    else if (impl_type == 26) {
        physical_compressor_masm_cand_c_batch(header76, &pre, start_nonce, count, out_digests);
    }
    else if (impl_type == 27) {
        execute_batch_multithreaded(impl_type, header76, start_nonce, count, 4, 1, out_digests);
    }
    else if (impl_type == 28) {
        physical_compressor_masm_cand_d_batch(header76, &pre, start_nonce, count, out_digests);
    }
    else if (impl_type == 29) {
        execute_batch_multithreaded(impl_type, header76, start_nonce, count, 4, 1, out_digests);
    }
    else if (impl_type == 30) {
        physical_compressor_masm_energy_opt_batch(header76, &pre, start_nonce, count, out_digests);
    }
    else if (impl_type == 31) {
        execute_batch_multithreaded(impl_type, header76, start_nonce, count, 4, 1, out_digests);
    }
}

