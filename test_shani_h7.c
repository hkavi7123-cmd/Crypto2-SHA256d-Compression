#define _CRT_SECURE_NO_WARNINGS 1
#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <immintrin.h>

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

#define SHANI_MSG_STEP(m0, m1, m2, m3) do { \
    __m128i _t = _mm_sha256msg1_epu32((m0), (m1)); \
    _t = _mm_add_epi32(_t, _mm_alignr_epi8((m3), (m2), 4)); \
    (m0) = _mm_sha256msg2_epu32(_t, (m3)); \
} while(0)

#define SHANI_ROUND4_1(s0, s1, m, k) do { \
    __m128i _k_msg = _mm_add_epi32((m), _mm_loadu_si128((const __m128i*)&K256[k])); \
    (s1) = _mm_sha256rnds2_epu32((s1), (s0), _k_msg); \
    (s0) = _mm_sha256rnds2_epu32((s0), (s1), _mm_shuffle_epi32(_k_msg, 0x0e)); \
} while(0)

static inline uint32_t bswap32(uint32_t x) {
    return _byteswap_ulong(x);
}

int main(void) {
    uint32_t midstate[8];
    for (int i = 0; i < 8; ++i) midstate[i] = H256_INIT[i];
    uint32_t W0 = 0x12345678, W1 = 0xabcdef01, W2 = 0x99887766, nonce = 0xdeadbeef;

    __m128i m0 = _mm_set_epi32((int)bswap32(nonce), (int)W2, (int)W1, (int)W0);
    __m128i m1 = _mm_set_epi32(0, 0, 0, (int)0x80000000U);
    __m128i m2 = _mm_setzero_si128();
    __m128i m3 = _mm_set_epi32(0x00000280, 0, 0, 0);

    __m128i mid0 = _mm_set_epi32((int)midstate[0], (int)midstate[1], (int)midstate[4], (int)midstate[5]);
    __m128i mid1 = _mm_set_epi32((int)midstate[2], (int)midstate[3], (int)midstate[6], (int)midstate[7]);
    __m128i s0 = mid0, s1 = mid1;

    SHANI_ROUND4_1(s0, s1, m0, 0);
    SHANI_ROUND4_1(s0, s1, m1, 4);
    SHANI_ROUND4_1(s0, s1, m2, 8);
    SHANI_ROUND4_1(s0, s1, m3, 12);

    for (int k = 16; k < 64; k += 16) {
        SHANI_MSG_STEP(m0, m1, m2, m3); SHANI_ROUND4_1(s0, s1, m0, k);
        SHANI_MSG_STEP(m1, m2, m3, m0); SHANI_ROUND4_1(s0, s1, m1, k + 4);
        SHANI_MSG_STEP(m2, m3, m0, m1); SHANI_ROUND4_1(s0, s1, m2, k + 8);
        SHANI_MSG_STEP(m3, m0, m1, m2); SHANI_ROUND4_1(s0, s1, m3, k + 12);
    }

    __m128i out0 = _mm_add_epi32(s0, mid0);
    __m128i out1 = _mm_add_epi32(s1, mid1);

    m0 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0), _mm_castsi128_ps(out1), _MM_SHUFFLE(2, 3, 2, 3)));
    m1 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0), _mm_castsi128_ps(out1), _MM_SHUFFLE(0, 1, 0, 1)));
    m2 = _mm_set_epi32(0, 0, 0, (int)0x80000000U);
    m3 = _mm_set_epi32(0x00000100, 0, 0, 0);

    __m128i init0 = _mm_set_epi32((int)H256_INIT[0], (int)H256_INIT[1], (int)H256_INIT[4], (int)H256_INIT[5]);
    __m128i init1 = _mm_set_epi32((int)H256_INIT[2], (int)H256_INIT[3], (int)H256_INIT[6], (int)H256_INIT[7]);
    s0 = init0; s1 = init1;

    SHANI_ROUND4_1(s0, s1, m0, 0);
    SHANI_ROUND4_1(s0, s1, m1, 4);
    SHANI_ROUND4_1(s0, s1, m2, 8);
    SHANI_ROUND4_1(s0, s1, m3, 12);

    for (int k = 16; k < 60; k += 16) {
        SHANI_MSG_STEP(m0, m1, m2, m3); SHANI_ROUND4_1(s0, s1, m0, k);
        SHANI_MSG_STEP(m1, m2, m3, m0); SHANI_ROUND4_1(s0, s1, m1, k + 4);
        SHANI_MSG_STEP(m2, m3, m0, m1); SHANI_ROUND4_1(s0, s1, m2, k + 8);
        SHANI_MSG_STEP(m3, m0, m1, m2); SHANI_ROUND4_1(s0, s1, m3, k + 12);
    }
    SHANI_MSG_STEP(m0, m1, m2, m3); SHANI_ROUND4_1(s0, s1, m0, 48);
    SHANI_MSG_STEP(m1, m2, m3, m0); SHANI_ROUND4_1(s0, s1, m1, 52);
    SHANI_MSG_STEP(m2, m3, m0, m1); SHANI_ROUND4_1(s0, s1, m2, 56);
    SHANI_MSG_STEP(m3, m0, m1, m2);

    /* Rounds 60-61 */
    __m128i k60 = _mm_add_epi32(m3, _mm_loadu_si128((const __m128i*)&K256[60]));
    s1 = _mm_sha256rnds2_epu32(s1, s0, k60);

    /* Rounds 62-63 */
    s0 = _mm_sha256rnds2_epu32(s0, s1, _mm_shuffle_epi32(k60, 0x0e));

    /* Method A: Full unpack */
    __m128i f0 = _mm_add_epi32(s0, init0);
    __m128i f1 = _mm_add_epi32(s1, init1);
    uint32_t d0[4], d1[4];
    _mm_storeu_si128((__m128i*)d0, f0);
    _mm_storeu_si128((__m128i*)d1, f1);
    uint32_t H7_full = d1[0];

    /* Method B: H7 word feed-forward only */
    uint32_t H7_fast = (uint32_t)_mm_cvtsi128_si32(s1) + 0x5be0cd19U;

    printf("H7_full = 0x%08x\n", H7_full);
    printf("H7_fast = 0x%08x\n", H7_fast);

    if (H7_full == H7_fast) {
        printf("PASS: EXACT MATCH! H7 feed-forward only matches full digest H7.\n");
        return 0;
    } else {
        printf("FAIL: MISMATCH!\n");
        return 1;
    }
}
