#define _CRT_SECURE_NO_WARNINGS 1
#include <immintrin.h>
#include <stdint.h>

extern const uint32_t K256[64];

// Baseline 4-way round macro
#define ROUND_BASE(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m0, m1, m2, m3, k) do { \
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

#define MSG_STEP(m0, m1, m2, m3) do { \
    __m128i _t = _mm_sha256msg1_epu32((m0), (m1)); \
    _t = _mm_add_epi32(_t, _mm_alignr_epi8((m3), (m2), 4)); \
    (m0) = _mm_sha256msg2_epu32(_t, (m3)); \
} while(0)

// Test 1: Baseline 4-way
__declspec(noinline) void test_baseline_4way(__m128i *s0, __m128i *s1, __m128i *m) {
    __m128i s0_0 = s0[0], s1_0 = s1[0];
    __m128i s0_1 = s0[1], s1_1 = s1[1];
    __m128i s0_2 = s0[2], s1_2 = s1[2];
    __m128i s0_3 = s0[3], s1_3 = s1[3];

    __m128i m0_0 = m[0], m1_0 = m[1], m2_0 = m[2], m3_0 = m[3];
    __m128i m0_1 = m[4], m1_1 = m[5], m2_1 = m[6], m3_1 = m[7];
    __m128i m0_2 = m[8], m1_2 = m[9], m2_2 = m[10], m3_2 = m[11];
    __m128i m0_3 = m[12], m1_3 = m[13], m2_3 = m[14], m3_3 = m[15];

    ROUND_BASE(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m0_0, m0_1, m0_2, m0_3, 0);
    ROUND_BASE(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m1_0, m1_1, m1_2, m1_3, 4);
    ROUND_BASE(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m2_0, m2_1, m2_2, m2_3, 8);
    ROUND_BASE(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m3_0, m3_1, m3_2, m3_3, 12);

    MSG_STEP(m0_0, m1_0, m2_0, m3_0); MSG_STEP(m0_1, m1_1, m2_1, m3_1);
    MSG_STEP(m0_2, m1_2, m2_2, m3_2); MSG_STEP(m0_3, m1_3, m2_3, m3_3);
    ROUND_BASE(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m0_0, m0_1, m0_2, m0_3, 16);

    s0[0] = s0_0; s1[0] = s1_0;
    s0[1] = s0_1; s1[1] = s1_1;
    s0[2] = s0_2; s1[2] = s1_2;
    s0[3] = s0_3; s1[3] = s1_3;
}

#define ROUND_2(s0_0, s1_0, s0_1, s1_1, m0, m1, k) do { \
    __m128i _kv = _mm_loadu_si128((const __m128i*)&K256[k]); \
    __m128i _k0 = _mm_add_epi32((m0), _kv); \
    __m128i _k1 = _mm_add_epi32((m1), _kv); \
    (s1_0) = _mm_sha256rnds2_epu32((s1_0), (s0_0), _k0); \
    (s1_1) = _mm_sha256rnds2_epu32((s1_1), (s0_1), _k1); \
    (s0_0) = _mm_sha256rnds2_epu32((s0_0), (s1_0), _mm_shuffle_epi32(_k0, 0x0e)); \
    (s0_1) = _mm_sha256rnds2_epu32((s0_1), (s1_1), _mm_shuffle_epi32(_k1, 0x0e)); \
} while(0)

__declspec(noinline) void test_2x2_4way(__m128i *s0, __m128i *s1, __m128i *m) {
    // Pair 0: nonces 0, 1
    {
        __m128i s0_0 = s0[0], s1_0 = s1[0];
        __m128i s0_1 = s0[1], s1_1 = s1[1];
        __m128i m0 = m[0], m1 = m[1], m2 = m[2], m3 = m[3];
        __m128i m0_1 = m[4], m1_1 = m[5], m2_1 = m[6], m3_1 = m[7];

        ROUND_2(s0_0, s1_0, s0_1, s1_1, m0, m0_1, 0);
        ROUND_2(s0_0, s1_0, s0_1, s1_1, m1, m1_1, 4);
        ROUND_2(s0_0, s1_0, s0_1, s1_1, m2, m2_1, 8);
        ROUND_2(s0_0, s1_0, s0_1, s1_1, m3, m3_1, 12);

        MSG_STEP(m0, m1, m2, m3); MSG_STEP(m0_1, m1_1, m2_1, m3_1);
        ROUND_2(s0_0, s1_0, s0_1, s1_1, m0, m0_1, 16);

        s0[0] = s0_0; s1[0] = s1_0;
        s0[1] = s0_1; s1[1] = s1_1;
    }
    // Pair 1: nonces 2, 3
    {
        __m128i s0_2 = s0[2], s1_2 = s1[2];
        __m128i s0_3 = s0[3], s1_3 = s1[3];
        __m128i m0_2 = m[8], m1_2 = m[9], m2_2 = m[10], m3_2 = m[11];
        __m128i m0_3 = m[12], m1_3 = m[13], m2_3 = m[14], m3_3 = m[15];

        ROUND_2(s0_2, s1_2, s0_3, s1_3, m0_2, m0_3, 0);
        ROUND_2(s0_2, s1_2, s0_3, s1_3, m1_2, m1_3, 4);
        ROUND_2(s0_2, s1_2, s0_3, s1_3, m2_2, m2_3, 8);
        ROUND_2(s0_2, s1_2, s0_3, s1_3, m3_2, m3_3, 12);

        MSG_STEP(m0_2, m1_2, m2_2, m3_2); MSG_STEP(m0_3, m1_3, m2_3, m3_3);
        ROUND_2(s0_2, s1_2, s0_3, s1_3, m0_2, m0_3, 16);

        s0[2] = s0_2; s1[2] = s1_2;
        s0[3] = s0_3; s1[3] = s1_3;
    }
}
