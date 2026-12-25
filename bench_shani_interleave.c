#define _CRT_SECURE_NO_WARNINGS 1
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <windows.h>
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

static inline uint32_t bswap32(uint32_t x) {
    return _byteswap_ulong(x);
}

static double get_time_sec(void) {
    LARGE_INTEGER freq, counter;
    QueryPerformanceFrequency(&freq);
    QueryPerformanceCounter(&counter);
    return (double)counter.QuadPart / (double)freq.QuadPart;
}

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

/* Benchmark runner for 1, 2, 3, 4, 6 way */
__declspec(noinline) uint32_t bench_1way(uint32_t count) {
    __m128i mid0 = _mm_loadu_si128((const __m128i*)H256_INIT);
    __m128i mid1 = _mm_loadu_si128((const __m128i*)(H256_INIT + 4));
    __m128i init0 = mid0, init1 = mid1;
    __m128i pad1 = _mm_set_epi32(0, 0, 0, (int)0x80000000U);
    __m128i pad3 = _mm_set_epi32(0x00000280, 0, 0, 0);
    __m128i h2_pad3 = _mm_set_epi32(0x00000100, 0, 0, 0);
    uint32_t hits = 0;

    for (uint32_t i = 0; i < count; ++i) {
        __m128i m0 = _mm_set_epi32((int)bswap32(i), 0, 0, 0);
        __m128i m1 = pad1, m2 = _mm_setzero_si128(), m3 = pad3;
        __m128i s0 = mid0, s1 = mid1;

        SHANI_ROUND4_1(s0, s1, m0, 0);
        SHANI_ROUND4_1(s0, s1, m1, 4);
        SHANI_ROUND4_1(s0, s1, m2, 8);
        SHANI_ROUND4_1(s0, s1, m3, 12);

        SHANI_MSG_STEP(m0, m1, m2, m3); SHANI_ROUND4_1(s0, s1, m0, 16);
        SHANI_MSG_STEP(m1, m2, m3, m0); SHANI_ROUND4_1(s0, s1, m1, 20);
        SHANI_MSG_STEP(m2, m3, m0, m1); SHANI_ROUND4_1(s0, s1, m2, 24);
        SHANI_MSG_STEP(m3, m0, m1, m2); SHANI_ROUND4_1(s0, s1, m3, 28);

        SHANI_MSG_STEP(m0, m1, m2, m3); SHANI_ROUND4_1(s0, s1, m0, 32);
        SHANI_MSG_STEP(m1, m2, m3, m0); SHANI_ROUND4_1(s0, s1, m1, 36);
        SHANI_MSG_STEP(m2, m3, m0, m1); SHANI_ROUND4_1(s0, s1, m2, 40);
        SHANI_MSG_STEP(m3, m0, m1, m2); SHANI_ROUND4_1(s0, s1, m3, 44);

        SHANI_MSG_STEP(m0, m1, m2, m3); SHANI_ROUND4_1(s0, s1, m0, 48);
        SHANI_MSG_STEP(m1, m2, m3, m0); SHANI_ROUND4_1(s0, s1, m1, 52);
        SHANI_MSG_STEP(m2, m3, m0, m1); SHANI_ROUND4_1(s0, s1, m2, 56);
        SHANI_MSG_STEP(m3, m0, m1, m2); SHANI_ROUND4_1(s0, s1, m3, 60);

        __m128i out0 = _mm_add_epi32(s0, mid0);
        __m128i out1 = _mm_add_epi32(s1, mid1);

        m0 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0), _mm_castsi128_ps(out1), _MM_SHUFFLE(2, 3, 2, 3)));
        m1 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0), _mm_castsi128_ps(out1), _MM_SHUFFLE(0, 1, 0, 1)));
        m2 = pad1; m3 = h2_pad3;
        s0 = init0; s1 = init1;

        SHANI_ROUND4_1(s0, s1, m0, 0);
        SHANI_ROUND4_1(s0, s1, m1, 4);
        SHANI_ROUND4_1(s0, s1, m2, 8);
        SHANI_ROUND4_1(s0, s1, m3, 12);

        SHANI_MSG_STEP(m0, m1, m2, m3); SHANI_ROUND4_1(s0, s1, m0, 16);
        SHANI_MSG_STEP(m1, m2, m3, m0); SHANI_ROUND4_1(s0, s1, m1, 20);
        SHANI_MSG_STEP(m2, m3, m0, m1); SHANI_ROUND4_1(s0, s1, m2, 24);
        SHANI_MSG_STEP(m3, m0, m1, m2); SHANI_ROUND4_1(s0, s1, m3, 28);

        SHANI_MSG_STEP(m0, m1, m2, m3); SHANI_ROUND4_1(s0, s1, m0, 32);
        SHANI_MSG_STEP(m1, m2, m3, m0); SHANI_ROUND4_1(s0, s1, m1, 36);
        SHANI_MSG_STEP(m2, m3, m0, m1); SHANI_ROUND4_1(s0, s1, m2, 40);
        SHANI_MSG_STEP(m3, m0, m1, m2); SHANI_ROUND4_1(s0, s1, m3, 44);

        SHANI_MSG_STEP(m0, m1, m2, m3); SHANI_ROUND4_1(s0, s1, m0, 48);
        SHANI_MSG_STEP(m1, m2, m3, m0); SHANI_ROUND4_1(s0, s1, m1, 52);
        SHANI_MSG_STEP(m2, m3, m0, m1); SHANI_ROUND4_1(s0, s1, m2, 56);
        SHANI_MSG_STEP(m3, m0, m1, m2);

        __m128i k60 = _mm_add_epi32(m3, _mm_loadu_si128((const __m128i*)&K256[60]));
        s1 = _mm_sha256rnds2_epu32(s1, s0, k60);
        if (_mm_cvtsi128_si32(s1) == (int)0xA41F32E7U) hits++;
    }
    return hits;
}

#define SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m0, m1, k) do { \
    __m128i _kv = _mm_loadu_si128((const __m128i*)&K256[k]); \
    __m128i _k0 = _mm_add_epi32((m0), _kv); \
    __m128i _k1 = _mm_add_epi32((m1), _kv); \
    (s1_0) = _mm_sha256rnds2_epu32((s1_0), (s0_0), _k0); \
    (s1_1) = _mm_sha256rnds2_epu32((s1_1), (s0_1), _k1); \
    (s0_0) = _mm_sha256rnds2_epu32((s0_0), (s1_0), _mm_shuffle_epi32(_k0, 0x0e)); \
    (s0_1) = _mm_sha256rnds2_epu32((s0_1), (s1_1), _mm_shuffle_epi32(_k1, 0x0e)); \
} while(0)

__declspec(noinline) uint32_t bench_2way(uint32_t count) {
    __m128i mid0 = _mm_loadu_si128((const __m128i*)H256_INIT);
    __m128i mid1 = _mm_loadu_si128((const __m128i*)(H256_INIT + 4));
    __m128i init0 = mid0, init1 = mid1;
    __m128i pad1 = _mm_set_epi32(0, 0, 0, (int)0x80000000U);
    __m128i pad3 = _mm_set_epi32(0x00000280, 0, 0, 0);
    __m128i h2_pad3 = _mm_set_epi32(0x00000100, 0, 0, 0);
    uint32_t hits = 0;

    for (uint32_t i = 0; i < count; i += 2) {
        __m128i m0_0 = _mm_set_epi32((int)bswap32(i), 0, 0, 0);
        __m128i m1_0 = pad1, m2_0 = _mm_setzero_si128(), m3_0 = pad3;
        __m128i m0_1 = _mm_set_epi32((int)bswap32(i+1), 0, 0, 0);
        __m128i m1_1 = pad1, m2_1 = _mm_setzero_si128(), m3_1 = pad3;
        __m128i s0_0 = mid0, s1_0 = mid1;
        __m128i s0_1 = mid0, s1_1 = mid1;

        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, 0);
        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, 4);
        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m2_0, m2_1, 8);
        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m3_0, m3_1, 12);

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
        m2_0 = pad1; m3_0 = h2_pad3;
        m0_1 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_1), _mm_castsi128_ps(out1_1), _MM_SHUFFLE(2, 3, 2, 3)));
        m1_1 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_1), _mm_castsi128_ps(out1_1), _MM_SHUFFLE(0, 1, 0, 1)));
        m2_1 = pad1; m3_1 = h2_pad3;

        s0_0 = init0; s1_0 = init1;
        s0_1 = init0; s1_1 = init1;

        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, 0);
        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, 4);
        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m2_0, m2_1, 8);
        SHANI_ROUND4_2(s0_0, s1_0, s0_1, s1_1, m3_0, m3_1, 12);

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
        s1_0 = _mm_sha256rnds2_epu32(s1_0, s0_0, _mm_add_epi32(m3_0, kv60));
        s1_1 = _mm_sha256rnds2_epu32(s1_1, s0_1, _mm_add_epi32(m3_1, kv60));
        if (_mm_cvtsi128_si32(s1_0) == (int)0xA41F32E7U) hits++;
        if (_mm_cvtsi128_si32(s1_1) == (int)0xA41F32E7U) hits++;
    }
    return hits;
}

#define SHANI_ROUND4_3(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m0, m1, m2, k) do { \
    __m128i _kv = _mm_loadu_si128((const __m128i*)&K256[k]); \
    __m128i _k0 = _mm_add_epi32((m0), _kv); \
    __m128i _k1 = _mm_add_epi32((m1), _kv); \
    __m128i _k2 = _mm_add_epi32((m2), _kv); \
    (s1_0) = _mm_sha256rnds2_epu32((s1_0), (s0_0), _k0); \
    (s1_1) = _mm_sha256rnds2_epu32((s1_1), (s0_1), _k1); \
    (s1_2) = _mm_sha256rnds2_epu32((s1_2), (s0_2), _k2); \
    (s0_0) = _mm_sha256rnds2_epu32((s0_0), (s1_0), _mm_shuffle_epi32(_k0, 0x0e)); \
    (s0_1) = _mm_sha256rnds2_epu32((s0_1), (s1_1), _mm_shuffle_epi32(_k1, 0x0e)); \
    (s0_2) = _mm_sha256rnds2_epu32((s0_2), (s1_2), _mm_shuffle_epi32(_k2, 0x0e)); \
} while(0)

__declspec(noinline) uint32_t bench_3way(uint32_t count) {
    __m128i mid0 = _mm_loadu_si128((const __m128i*)H256_INIT);
    __m128i mid1 = _mm_loadu_si128((const __m128i*)(H256_INIT + 4));
    __m128i init0 = mid0, init1 = mid1;
    __m128i pad1 = _mm_set_epi32(0, 0, 0, (int)0x80000000U);
    __m128i pad3 = _mm_set_epi32(0x00000280, 0, 0, 0);
    __m128i h2_pad3 = _mm_set_epi32(0x00000100, 0, 0, 0);
    uint32_t hits = 0;

    for (uint32_t i = 0; i < count; i += 3) {
        __m128i m0_0 = _mm_set_epi32((int)bswap32(i), 0, 0, 0);
        __m128i m1_0 = pad1, m2_0 = _mm_setzero_si128(), m3_0 = pad3;
        __m128i m0_1 = _mm_set_epi32((int)bswap32(i+1), 0, 0, 0);
        __m128i m1_1 = pad1, m2_1 = _mm_setzero_si128(), m3_1 = pad3;
        __m128i m0_2 = _mm_set_epi32((int)bswap32(i+2), 0, 0, 0);
        __m128i m1_2 = pad1, m2_2 = _mm_setzero_si128(), m3_2 = pad3;
        __m128i s0_0 = mid0, s1_0 = mid1;
        __m128i s0_1 = mid0, s1_1 = mid1;
        __m128i s0_2 = mid0, s1_2 = mid1;

        SHANI_ROUND4_3(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m0_0, m0_1, m0_2, 0);
        SHANI_ROUND4_3(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m1_0, m1_1, m1_2, 4);
        SHANI_ROUND4_3(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m2_0, m2_1, m2_2, 8);
        SHANI_ROUND4_3(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m3_0, m3_1, m3_2, 12);

        SHANI_MSG_STEP(m0_0, m1_0, m2_0, m3_0); SHANI_MSG_STEP(m0_1, m1_1, m2_1, m3_1); SHANI_MSG_STEP(m0_2, m1_2, m2_2, m3_2);
        SHANI_ROUND4_3(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m0_0, m0_1, m0_2, 16);
        SHANI_MSG_STEP(m1_0, m2_0, m3_0, m0_0); SHANI_MSG_STEP(m1_1, m2_1, m3_1, m0_1); SHANI_MSG_STEP(m1_2, m2_2, m3_2, m0_2);
        SHANI_ROUND4_3(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m1_0, m1_1, m1_2, 20);
        SHANI_MSG_STEP(m2_0, m3_0, m0_0, m1_0); SHANI_MSG_STEP(m2_1, m3_1, m0_1, m1_1); SHANI_MSG_STEP(m2_2, m3_2, m0_2, m1_2);
        SHANI_ROUND4_3(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m2_0, m2_1, m2_2, 24);
        SHANI_MSG_STEP(m3_0, m0_0, m1_0, m2_0); SHANI_MSG_STEP(m3_1, m0_1, m1_1, m2_1); SHANI_MSG_STEP(m3_2, m0_2, m1_2, m2_2);
        SHANI_ROUND4_3(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m3_0, m3_1, m3_2, 28);

        SHANI_MSG_STEP(m0_0, m1_0, m2_0, m3_0); SHANI_MSG_STEP(m0_1, m1_1, m2_1, m3_1); SHANI_MSG_STEP(m0_2, m1_2, m2_2, m3_2);
        SHANI_ROUND4_3(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m0_0, m0_1, m0_2, 32);
        SHANI_MSG_STEP(m1_0, m2_0, m3_0, m0_0); SHANI_MSG_STEP(m1_1, m2_1, m3_1, m0_1); SHANI_MSG_STEP(m1_2, m2_2, m3_2, m0_2);
        SHANI_ROUND4_3(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m1_0, m1_1, m1_2, 36);
        SHANI_MSG_STEP(m2_0, m3_0, m0_0, m1_0); SHANI_MSG_STEP(m2_1, m3_1, m0_1, m1_1); SHANI_MSG_STEP(m2_2, m3_2, m0_2, m1_2);
        SHANI_ROUND4_3(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m2_0, m2_1, m2_2, 40);
        SHANI_MSG_STEP(m3_0, m0_0, m1_0, m2_0); SHANI_MSG_STEP(m3_1, m0_1, m1_1, m2_1); SHANI_MSG_STEP(m3_2, m0_2, m1_2, m2_2);
        SHANI_ROUND4_3(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m3_0, m3_1, m3_2, 44);

        SHANI_MSG_STEP(m0_0, m1_0, m2_0, m3_0); SHANI_MSG_STEP(m0_1, m1_1, m2_1, m3_1); SHANI_MSG_STEP(m0_2, m1_2, m2_2, m3_2);
        SHANI_ROUND4_3(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m0_0, m0_1, m0_2, 48);
        SHANI_MSG_STEP(m1_0, m2_0, m3_0, m0_0); SHANI_MSG_STEP(m1_1, m2_1, m3_1, m0_1); SHANI_MSG_STEP(m1_2, m2_2, m3_2, m0_2);
        SHANI_ROUND4_3(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m1_0, m1_1, m1_2, 52);
        SHANI_MSG_STEP(m2_0, m3_0, m0_0, m1_0); SHANI_MSG_STEP(m2_1, m3_1, m0_1, m1_1); SHANI_MSG_STEP(m2_2, m3_2, m0_2, m1_2);
        SHANI_ROUND4_3(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m2_0, m2_1, m2_2, 56);
        SHANI_MSG_STEP(m3_0, m0_0, m1_0, m2_0); SHANI_MSG_STEP(m3_1, m0_1, m1_1, m2_1); SHANI_MSG_STEP(m3_2, m0_2, m1_2, m2_2);
        SHANI_ROUND4_3(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m3_0, m3_1, m3_2, 60);

        __m128i out0_0 = _mm_add_epi32(s0_0, mid0); __m128i out1_0 = _mm_add_epi32(s1_0, mid1);
        __m128i out0_1 = _mm_add_epi32(s0_1, mid0); __m128i out1_1 = _mm_add_epi32(s1_1, mid1);
        __m128i out0_2 = _mm_add_epi32(s0_2, mid0); __m128i out1_2 = _mm_add_epi32(s1_2, mid1);

        m0_0 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_0), _mm_castsi128_ps(out1_0), _MM_SHUFFLE(2, 3, 2, 3)));
        m1_0 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_0), _mm_castsi128_ps(out1_0), _MM_SHUFFLE(0, 1, 0, 1)));
        m2_0 = pad1; m3_0 = h2_pad3;
        m0_1 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_1), _mm_castsi128_ps(out1_1), _MM_SHUFFLE(2, 3, 2, 3)));
        m1_1 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_1), _mm_castsi128_ps(out1_1), _MM_SHUFFLE(0, 1, 0, 1)));
        m2_1 = pad1; m3_1 = h2_pad3;
        m0_2 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_2), _mm_castsi128_ps(out1_2), _MM_SHUFFLE(2, 3, 2, 3)));
        m1_2 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_2), _mm_castsi128_ps(out1_2), _MM_SHUFFLE(0, 1, 0, 1)));
        m2_2 = pad1; m3_2 = h2_pad3;

        s0_0 = init0; s1_0 = init1;
        s0_1 = init0; s1_1 = init1;
        s0_2 = init0; s1_2 = init1;

        SHANI_ROUND4_3(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m0_0, m0_1, m0_2, 0);
        SHANI_ROUND4_3(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m1_0, m1_1, m1_2, 4);
        SHANI_ROUND4_3(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m2_0, m2_1, m2_2, 8);
        SHANI_ROUND4_3(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m3_0, m3_1, m3_2, 12);

        SHANI_MSG_STEP(m0_0, m1_0, m2_0, m3_0); SHANI_MSG_STEP(m0_1, m1_1, m2_1, m3_1); SHANI_MSG_STEP(m0_2, m1_2, m2_2, m3_2);
        SHANI_ROUND4_3(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m0_0, m0_1, m0_2, 16);
        SHANI_MSG_STEP(m1_0, m2_0, m3_0, m0_0); SHANI_MSG_STEP(m1_1, m2_1, m3_1, m0_1); SHANI_MSG_STEP(m1_2, m2_2, m3_2, m0_2);
        SHANI_ROUND4_3(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m1_0, m1_1, m1_2, 20);
        SHANI_MSG_STEP(m2_0, m3_0, m0_0, m1_0); SHANI_MSG_STEP(m2_1, m3_1, m0_1, m1_1); SHANI_MSG_STEP(m2_2, m3_2, m0_2, m1_2);
        SHANI_ROUND4_3(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m2_0, m2_1, m2_2, 24);
        SHANI_MSG_STEP(m3_0, m0_0, m1_0, m2_0); SHANI_MSG_STEP(m3_1, m0_1, m1_1, m2_1); SHANI_MSG_STEP(m3_2, m0_2, m1_2, m2_2);
        SHANI_ROUND4_3(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m3_0, m3_1, m3_2, 28);

        SHANI_MSG_STEP(m0_0, m1_0, m2_0, m3_0); SHANI_MSG_STEP(m0_1, m1_1, m2_1, m3_1); SHANI_MSG_STEP(m0_2, m1_2, m2_2, m3_2);
        SHANI_ROUND4_3(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m0_0, m0_1, m0_2, 32);
        SHANI_MSG_STEP(m1_0, m2_0, m3_0, m0_0); SHANI_MSG_STEP(m1_1, m2_1, m3_1, m0_1); SHANI_MSG_STEP(m1_2, m2_2, m3_2, m0_2);
        SHANI_ROUND4_3(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m1_0, m1_1, m1_2, 36);
        SHANI_MSG_STEP(m2_0, m3_0, m0_0, m1_0); SHANI_MSG_STEP(m2_1, m3_1, m0_1, m1_1); SHANI_MSG_STEP(m2_2, m3_2, m0_2, m1_2);
        SHANI_ROUND4_3(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m2_0, m2_1, m2_2, 40);
        SHANI_MSG_STEP(m3_0, m0_0, m1_0, m2_0); SHANI_MSG_STEP(m3_1, m0_1, m1_1, m2_1); SHANI_MSG_STEP(m3_2, m0_2, m1_2, m2_2);
        SHANI_ROUND4_3(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m3_0, m3_1, m3_2, 44);

        SHANI_MSG_STEP(m0_0, m1_0, m2_0, m3_0); SHANI_MSG_STEP(m0_1, m1_1, m2_1, m3_1); SHANI_MSG_STEP(m0_2, m1_2, m2_2, m3_2);
        SHANI_ROUND4_3(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m0_0, m0_1, m0_2, 48);
        SHANI_MSG_STEP(m1_0, m2_0, m3_0, m0_0); SHANI_MSG_STEP(m1_1, m2_1, m3_1, m0_1); SHANI_MSG_STEP(m1_2, m2_2, m3_2, m0_2);
        SHANI_ROUND4_3(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m1_0, m1_1, m1_2, 52);
        SHANI_MSG_STEP(m2_0, m3_0, m0_0, m1_0); SHANI_MSG_STEP(m2_1, m3_1, m0_1, m1_1); SHANI_MSG_STEP(m2_2, m3_2, m0_2, m1_2);
        SHANI_ROUND4_3(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m2_0, m2_1, m2_2, 56);
        SHANI_MSG_STEP(m3_0, m0_0, m1_0, m2_0); SHANI_MSG_STEP(m3_1, m0_1, m1_1, m2_1); SHANI_MSG_STEP(m3_2, m0_2, m1_2, m2_2);

        __m128i kv60 = _mm_loadu_si128((const __m128i*)&K256[60]);
        s1_0 = _mm_sha256rnds2_epu32(s1_0, s0_0, _mm_add_epi32(m3_0, kv60));
        s1_1 = _mm_sha256rnds2_epu32(s1_1, s0_1, _mm_add_epi32(m3_1, kv60));
        s1_2 = _mm_sha256rnds2_epu32(s1_2, s0_2, _mm_add_epi32(m3_2, kv60));
        if (_mm_cvtsi128_si32(s1_0) == (int)0xA41F32E7U) hits++;
        if (_mm_cvtsi128_si32(s1_1) == (int)0xA41F32E7U) hits++;
        if (_mm_cvtsi128_si32(s1_2) == (int)0xA41F32E7U) hits++;
    }
    return hits;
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

__declspec(noinline) uint32_t bench_4way(uint32_t count) {
    __m128i mid0 = _mm_loadu_si128((const __m128i*)H256_INIT);
    __m128i mid1 = _mm_loadu_si128((const __m128i*)(H256_INIT + 4));
    __m128i init0 = mid0, init1 = mid1;
    __m128i pad1 = _mm_set_epi32(0, 0, 0, (int)0x80000000U);
    __m128i pad3 = _mm_set_epi32(0x00000280, 0, 0, 0);
    __m128i h2_pad3 = _mm_set_epi32(0x00000100, 0, 0, 0);
    uint32_t hits = 0;

    for (uint32_t i = 0; i < count; i += 4) {
        __m128i m0_0 = _mm_set_epi32((int)bswap32(i), 0, 0, 0);
        __m128i m1_0 = pad1, m2_0 = _mm_setzero_si128(), m3_0 = pad3;
        __m128i m0_1 = _mm_set_epi32((int)bswap32(i+1), 0, 0, 0);
        __m128i m1_1 = pad1, m2_1 = _mm_setzero_si128(), m3_1 = pad3;
        __m128i m0_2 = _mm_set_epi32((int)bswap32(i+2), 0, 0, 0);
        __m128i m1_2 = pad1, m2_2 = _mm_setzero_si128(), m3_2 = pad3;
        __m128i m0_3 = _mm_set_epi32((int)bswap32(i+3), 0, 0, 0);
        __m128i m1_3 = pad1, m2_3 = _mm_setzero_si128(), m3_3 = pad3;

        __m128i s0_0 = mid0, s1_0 = mid1;
        __m128i s0_1 = mid0, s1_1 = mid1;
        __m128i s0_2 = mid0, s1_2 = mid1;
        __m128i s0_3 = mid0, s1_3 = mid1;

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
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m3_0, m3_1, m3_2, m3_3, 60);

        __m128i out0_0 = _mm_add_epi32(s0_0, mid0); __m128i out1_0 = _mm_add_epi32(s1_0, mid1);
        __m128i out0_1 = _mm_add_epi32(s0_1, mid0); __m128i out1_1 = _mm_add_epi32(s1_1, mid1);
        __m128i out0_2 = _mm_add_epi32(s0_2, mid0); __m128i out1_2 = _mm_add_epi32(s1_2, mid1);
        __m128i out0_3 = _mm_add_epi32(s0_3, mid0); __m128i out1_3 = _mm_add_epi32(s1_3, mid1);

        m0_0 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_0), _mm_castsi128_ps(out1_0), _MM_SHUFFLE(2, 3, 2, 3)));
        m1_0 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_0), _mm_castsi128_ps(out1_0), _MM_SHUFFLE(0, 1, 0, 1)));
        m2_0 = pad1; m3_0 = h2_pad3;
        m0_1 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_1), _mm_castsi128_ps(out1_1), _MM_SHUFFLE(2, 3, 2, 3)));
        m1_1 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_1), _mm_castsi128_ps(out1_1), _MM_SHUFFLE(0, 1, 0, 1)));
        m2_1 = pad1; m3_1 = h2_pad3;
        m0_2 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_2), _mm_castsi128_ps(out1_2), _MM_SHUFFLE(2, 3, 2, 3)));
        m1_2 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_2), _mm_castsi128_ps(out1_2), _MM_SHUFFLE(0, 1, 0, 1)));
        m2_2 = pad1; m3_2 = h2_pad3;
        m0_3 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_3), _mm_castsi128_ps(out1_3), _MM_SHUFFLE(2, 3, 2, 3)));
        m1_3 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_3), _mm_castsi128_ps(out1_3), _MM_SHUFFLE(0, 1, 0, 1)));
        m2_3 = pad1; m3_3 = h2_pad3;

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

        __m128i kv60 = _mm_loadu_si128((const __m128i*)&K256[60]);
        s1_0 = _mm_sha256rnds2_epu32(s1_0, s0_0, _mm_add_epi32(m3_0, kv60));
        s1_1 = _mm_sha256rnds2_epu32(s1_1, s0_1, _mm_add_epi32(m3_1, kv60));
        s1_2 = _mm_sha256rnds2_epu32(s1_2, s0_2, _mm_add_epi32(m3_2, kv60));
        s1_3 = _mm_sha256rnds2_epu32(s1_3, s0_3, _mm_add_epi32(m3_3, kv60));
        if (_mm_cvtsi128_si32(s1_0) == (int)0xA41F32E7U) hits++;
        if (_mm_cvtsi128_si32(s1_1) == (int)0xA41F32E7U) hits++;
        if (_mm_cvtsi128_si32(s1_2) == (int)0xA41F32E7U) hits++;
        if (_mm_cvtsi128_si32(s1_3) == (int)0xA41F32E7U) hits++;
    }
    return hits;
}

#define SHANI_ROUND4_6(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, s0_4, s1_4, s0_5, s1_5, m0, m1, m2, m3, m4, m5, k) do { \
    __m128i _kv = _mm_loadu_si128((const __m128i*)&K256[k]); \
    __m128i _k0 = _mm_add_epi32((m0), _kv); \
    __m128i _k1 = _mm_add_epi32((m1), _kv); \
    __m128i _k2 = _mm_add_epi32((m2), _kv); \
    __m128i _k3 = _mm_add_epi32((m3), _kv); \
    __m128i _k4 = _mm_add_epi32((m4), _kv); \
    __m128i _k5 = _mm_add_epi32((m5), _kv); \
    (s1_0) = _mm_sha256rnds2_epu32((s1_0), (s0_0), _k0); \
    (s1_1) = _mm_sha256rnds2_epu32((s1_1), (s0_1), _k1); \
    (s1_2) = _mm_sha256rnds2_epu32((s1_2), (s0_2), _k2); \
    (s1_3) = _mm_sha256rnds2_epu32((s1_3), (s0_3), _k3); \
    (s1_4) = _mm_sha256rnds2_epu32((s1_4), (s0_4), _k4); \
    (s1_5) = _mm_sha256rnds2_epu32((s1_5), (s0_5), _k5); \
    (s0_0) = _mm_sha256rnds2_epu32((s0_0), (s1_0), _mm_shuffle_epi32(_k0, 0x0e)); \
    (s0_1) = _mm_sha256rnds2_epu32((s0_1), (s1_1), _mm_shuffle_epi32(_k1, 0x0e)); \
    (s0_2) = _mm_sha256rnds2_epu32((s0_2), (s1_2), _mm_shuffle_epi32(_k2, 0x0e)); \
    (s0_3) = _mm_sha256rnds2_epu32((s0_3), (s1_3), _mm_shuffle_epi32(_k3, 0x0e)); \
    (s0_4) = _mm_sha256rnds2_epu32((s0_4), (s1_4), _mm_shuffle_epi32(_k4, 0x0e)); \
    (s0_5) = _mm_sha256rnds2_epu32((s0_5), (s1_5), _mm_shuffle_epi32(_k5, 0x0e)); \
} while(0)

__declspec(noinline) uint32_t bench_6way(uint32_t count) {
    __m128i mid0 = _mm_loadu_si128((const __m128i*)H256_INIT);
    __m128i mid1 = _mm_loadu_si128((const __m128i*)(H256_INIT + 4));
    __m128i init0 = mid0, init1 = mid1;
    __m128i pad1 = _mm_set_epi32(0, 0, 0, (int)0x80000000U);
    __m128i pad3 = _mm_set_epi32(0x00000280, 0, 0, 0);
    __m128i h2_pad3 = _mm_set_epi32(0x00000100, 0, 0, 0);
    uint32_t hits = 0;

    for (uint32_t i = 0; i < count; i += 6) {
        __m128i m0_0 = _mm_set_epi32((int)bswap32(i), 0, 0, 0);
        __m128i m1_0 = pad1, m2_0 = _mm_setzero_si128(), m3_0 = pad3;
        __m128i m0_1 = _mm_set_epi32((int)bswap32(i+1), 0, 0, 0);
        __m128i m1_1 = pad1, m2_1 = _mm_setzero_si128(), m3_1 = pad3;
        __m128i m0_2 = _mm_set_epi32((int)bswap32(i+2), 0, 0, 0);
        __m128i m1_2 = pad1, m2_2 = _mm_setzero_si128(), m3_2 = pad3;
        __m128i m0_3 = _mm_set_epi32((int)bswap32(i+3), 0, 0, 0);
        __m128i m1_3 = pad1, m2_3 = _mm_setzero_si128(), m3_3 = pad3;
        __m128i m0_4 = _mm_set_epi32((int)bswap32(i+4), 0, 0, 0);
        __m128i m1_4 = pad1, m2_4 = _mm_setzero_si128(), m3_4 = pad3;
        __m128i m0_5 = _mm_set_epi32((int)bswap32(i+5), 0, 0, 0);
        __m128i m1_5 = pad1, m2_5 = _mm_setzero_si128(), m3_5 = pad3;

        __m128i s0_0 = mid0, s1_0 = mid1;
        __m128i s0_1 = mid0, s1_1 = mid1;
        __m128i s0_2 = mid0, s1_2 = mid1;
        __m128i s0_3 = mid0, s1_3 = mid1;
        __m128i s0_4 = mid0, s1_4 = mid1;
        __m128i s0_5 = mid0, s1_5 = mid1;

        SHANI_ROUND4_6(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, s0_4, s1_4, s0_5, s1_5, m0_0, m0_1, m0_2, m0_3, m0_4, m0_5, 0);
        SHANI_ROUND4_6(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, s0_4, s1_4, s0_5, s1_5, m1_0, m1_1, m1_2, m1_3, m1_4, m1_5, 4);
        SHANI_ROUND4_6(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, s0_4, s1_4, s0_5, s1_5, m2_0, m2_1, m2_2, m2_3, m2_4, m2_5, 8);
        SHANI_ROUND4_6(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, s0_4, s1_4, s0_5, s1_5, m3_0, m3_1, m3_2, m3_3, m3_4, m3_5, 12);

        SHANI_MSG_STEP(m0_0, m1_0, m2_0, m3_0); SHANI_MSG_STEP(m0_1, m1_1, m2_1, m3_1);
        SHANI_MSG_STEP(m0_2, m1_2, m2_2, m3_2); SHANI_MSG_STEP(m0_3, m1_3, m2_3, m3_3);
        SHANI_MSG_STEP(m0_4, m1_4, m2_4, m3_4); SHANI_MSG_STEP(m0_5, m1_5, m2_5, m3_5);
        SHANI_ROUND4_6(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, s0_4, s1_4, s0_5, s1_5, m0_0, m0_1, m0_2, m0_3, m0_4, m0_5, 16);

        SHANI_MSG_STEP(m1_0, m2_0, m3_0, m0_0); SHANI_MSG_STEP(m1_1, m2_1, m3_1, m0_1);
        SHANI_MSG_STEP(m1_2, m2_2, m3_2, m0_2); SHANI_MSG_STEP(m1_3, m2_3, m3_3, m0_3);
        SHANI_MSG_STEP(m1_4, m2_4, m3_4, m0_4); SHANI_MSG_STEP(m1_5, m2_5, m3_5, m0_5);
        SHANI_ROUND4_6(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, s0_4, s1_4, s0_5, s1_5, m1_0, m1_1, m1_2, m1_3, m1_4, m1_5, 20);

        SHANI_MSG_STEP(m2_0, m3_0, m0_0, m1_0); SHANI_MSG_STEP(m2_1, m3_1, m0_1, m1_1);
        SHANI_MSG_STEP(m2_2, m3_2, m0_2, m1_2); SHANI_MSG_STEP(m2_3, m3_3, m0_3, m1_3);
        SHANI_MSG_STEP(m2_4, m3_4, m0_4, m1_4); SHANI_MSG_STEP(m2_5, m3_5, m0_5, m1_5);
        SHANI_ROUND4_6(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, s0_4, s1_4, s0_5, s1_5, m2_0, m2_1, m2_2, m2_3, m2_4, m2_5, 24);

        SHANI_MSG_STEP(m3_0, m0_0, m1_0, m2_0); SHANI_MSG_STEP(m3_1, m0_1, m1_1, m2_1);
        SHANI_MSG_STEP(m3_2, m0_2, m1_2, m2_2); SHANI_MSG_STEP(m3_3, m0_3, m1_3, m2_3);
        SHANI_MSG_STEP(m3_4, m0_4, m1_4, m2_4); SHANI_MSG_STEP(m3_5, m0_5, m1_5, m2_5);
        SHANI_ROUND4_6(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, s0_4, s1_4, s0_5, s1_5, m3_0, m3_1, m3_2, m3_3, m3_4, m3_5, 28);

        SHANI_MSG_STEP(m0_0, m1_0, m2_0, m3_0); SHANI_MSG_STEP(m0_1, m1_1, m2_1, m3_1);
        SHANI_MSG_STEP(m0_2, m1_2, m2_2, m3_2); SHANI_MSG_STEP(m0_3, m1_3, m2_3, m3_3);
        SHANI_MSG_STEP(m0_4, m1_4, m2_4, m3_4); SHANI_MSG_STEP(m0_5, m1_5, m2_5, m3_5);
        SHANI_ROUND4_6(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, s0_4, s1_4, s0_5, s1_5, m0_0, m0_1, m0_2, m0_3, m0_4, m0_5, 32);

        SHANI_MSG_STEP(m1_0, m2_0, m3_0, m0_0); SHANI_MSG_STEP(m1_1, m2_1, m3_1, m0_1);
        SHANI_MSG_STEP(m1_2, m2_2, m3_2, m0_2); SHANI_MSG_STEP(m1_3, m2_3, m3_3, m0_3);
        SHANI_MSG_STEP(m1_4, m2_4, m3_4, m0_4); SHANI_MSG_STEP(m1_5, m2_5, m3_5, m0_5);
        SHANI_ROUND4_6(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, s0_4, s1_4, s0_5, s1_5, m1_0, m1_1, m1_2, m1_3, m1_4, m1_5, 36);

        SHANI_MSG_STEP(m2_0, m3_0, m0_0, m1_0); SHANI_MSG_STEP(m2_1, m3_1, m0_1, m1_1);
        SHANI_MSG_STEP(m2_2, m3_2, m0_2, m1_2); SHANI_MSG_STEP(m2_3, m3_3, m0_3, m1_3);
        SHANI_MSG_STEP(m2_4, m3_4, m0_4, m1_4); SHANI_MSG_STEP(m2_5, m3_5, m0_5, m1_5);
        SHANI_ROUND4_6(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, s0_4, s1_4, s0_5, s1_5, m2_0, m2_1, m2_2, m2_3, m2_4, m2_5, 40);

        SHANI_MSG_STEP(m3_0, m0_0, m1_0, m2_0); SHANI_MSG_STEP(m3_1, m0_1, m1_1, m2_1);
        SHANI_MSG_STEP(m3_2, m0_2, m1_2, m2_2); SHANI_MSG_STEP(m3_3, m0_3, m1_3, m2_3);
        SHANI_MSG_STEP(m3_4, m0_4, m1_4, m2_4); SHANI_MSG_STEP(m3_5, m0_5, m1_5, m2_5);
        SHANI_ROUND4_6(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, s0_4, s1_4, s0_5, s1_5, m3_0, m3_1, m3_2, m3_3, m3_4, m3_5, 44);

        SHANI_MSG_STEP(m0_0, m1_0, m2_0, m3_0); SHANI_MSG_STEP(m0_1, m1_1, m2_1, m3_1);
        SHANI_MSG_STEP(m0_2, m1_2, m2_2, m3_2); SHANI_MSG_STEP(m0_3, m1_3, m2_3, m3_3);
        SHANI_MSG_STEP(m0_4, m1_4, m2_4, m3_4); SHANI_MSG_STEP(m0_5, m1_5, m2_5, m3_5);
        SHANI_ROUND4_6(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, s0_4, s1_4, s0_5, s1_5, m0_0, m0_1, m0_2, m0_3, m0_4, m0_5, 48);

        SHANI_MSG_STEP(m1_0, m2_0, m3_0, m0_0); SHANI_MSG_STEP(m1_1, m2_1, m3_1, m0_1);
        SHANI_MSG_STEP(m1_2, m2_2, m3_2, m0_2); SHANI_MSG_STEP(m1_3, m2_3, m3_3, m0_3);
        SHANI_MSG_STEP(m1_4, m2_4, m3_4, m0_4); SHANI_MSG_STEP(m1_5, m2_5, m3_5, m0_5);
        SHANI_ROUND4_6(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, s0_4, s1_4, s0_5, s1_5, m1_0, m1_1, m1_2, m1_3, m1_4, m1_5, 52);

        SHANI_MSG_STEP(m2_0, m3_0, m0_0, m1_0); SHANI_MSG_STEP(m2_1, m3_1, m0_1, m1_1);
        SHANI_MSG_STEP(m2_2, m3_2, m0_2, m1_2); SHANI_MSG_STEP(m2_3, m3_3, m0_3, m1_3);
        SHANI_MSG_STEP(m2_4, m3_4, m0_4, m1_4); SHANI_MSG_STEP(m2_5, m3_5, m0_5, m1_5);
        SHANI_ROUND4_6(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, s0_4, s1_4, s0_5, s1_5, m2_0, m2_1, m2_2, m2_3, m2_4, m2_5, 56);

        SHANI_MSG_STEP(m3_0, m0_0, m1_0, m2_0); SHANI_MSG_STEP(m3_1, m0_1, m1_1, m2_1);
        SHANI_MSG_STEP(m3_2, m0_2, m1_2, m2_2); SHANI_MSG_STEP(m3_3, m0_3, m1_3, m2_3);
        SHANI_MSG_STEP(m3_4, m0_4, m1_4, m2_4); SHANI_MSG_STEP(m3_5, m0_5, m1_5, m2_5);
        SHANI_ROUND4_6(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, s0_4, s1_4, s0_5, s1_5, m3_0, m3_1, m3_2, m3_3, m3_4, m3_5, 60);

        __m128i out0_0 = _mm_add_epi32(s0_0, mid0); __m128i out1_0 = _mm_add_epi32(s1_0, mid1);
        __m128i out0_1 = _mm_add_epi32(s0_1, mid0); __m128i out1_1 = _mm_add_epi32(s1_1, mid1);
        __m128i out0_2 = _mm_add_epi32(s0_2, mid0); __m128i out1_2 = _mm_add_epi32(s1_2, mid1);
        __m128i out0_3 = _mm_add_epi32(s0_3, mid0); __m128i out1_3 = _mm_add_epi32(s1_3, mid1);
        __m128i out0_4 = _mm_add_epi32(s0_4, mid0); __m128i out1_4 = _mm_add_epi32(s1_4, mid1);
        __m128i out0_5 = _mm_add_epi32(s0_5, mid0); __m128i out1_5 = _mm_add_epi32(s1_5, mid1);

        m0_0 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_0), _mm_castsi128_ps(out1_0), _MM_SHUFFLE(2, 3, 2, 3)));
        m1_0 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_0), _mm_castsi128_ps(out1_0), _MM_SHUFFLE(0, 1, 0, 1)));
        m2_0 = pad1; m3_0 = h2_pad3;
        m0_1 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_1), _mm_castsi128_ps(out1_1), _MM_SHUFFLE(2, 3, 2, 3)));
        m1_1 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_1), _mm_castsi128_ps(out1_1), _MM_SHUFFLE(0, 1, 0, 1)));
        m2_1 = pad1; m3_1 = h2_pad3;
        m0_2 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_2), _mm_castsi128_ps(out1_2), _MM_SHUFFLE(2, 3, 2, 3)));
        m1_2 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_2), _mm_castsi128_ps(out1_2), _MM_SHUFFLE(0, 1, 0, 1)));
        m2_2 = pad1; m3_2 = h2_pad3;
        m0_3 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_3), _mm_castsi128_ps(out1_3), _MM_SHUFFLE(2, 3, 2, 3)));
        m1_3 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_3), _mm_castsi128_ps(out1_3), _MM_SHUFFLE(0, 1, 0, 1)));
        m2_3 = pad1; m3_3 = h2_pad3;
        m0_4 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_4), _mm_castsi128_ps(out1_4), _MM_SHUFFLE(2, 3, 2, 3)));
        m1_4 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_4), _mm_castsi128_ps(out1_4), _MM_SHUFFLE(0, 1, 0, 1)));
        m2_4 = pad1; m3_4 = h2_pad3;
        m0_5 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_5), _mm_castsi128_ps(out1_5), _MM_SHUFFLE(2, 3, 2, 3)));
        m1_5 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_5), _mm_castsi128_ps(out1_5), _MM_SHUFFLE(0, 1, 0, 1)));
        m2_5 = pad1; m3_5 = h2_pad3;

        s0_0 = init0; s1_0 = init1;
        s0_1 = init0; s1_1 = init1;
        s0_2 = init0; s1_2 = init1;
        s0_3 = init0; s1_3 = init1;
        s0_4 = init0; s1_4 = init1;
        s0_5 = init0; s1_5 = init1;

        SHANI_ROUND4_6(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, s0_4, s1_4, s0_5, s1_5, m0_0, m0_1, m0_2, m0_3, m0_4, m0_5, 0);
        SHANI_ROUND4_6(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, s0_4, s1_4, s0_5, s1_5, m1_0, m1_1, m1_2, m1_3, m1_4, m1_5, 4);
        SHANI_ROUND4_6(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, s0_4, s1_4, s0_5, s1_5, m2_0, m2_1, m2_2, m2_3, m2_4, m2_5, 8);
        SHANI_ROUND4_6(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, s0_4, s1_4, s0_5, s1_5, m3_0, m3_1, m3_2, m3_3, m3_4, m3_5, 12);

        SHANI_MSG_STEP(m0_0, m1_0, m2_0, m3_0); SHANI_MSG_STEP(m0_1, m1_1, m2_1, m3_1);
        SHANI_MSG_STEP(m0_2, m1_2, m2_2, m3_2); SHANI_MSG_STEP(m0_3, m1_3, m2_3, m3_3);
        SHANI_MSG_STEP(m0_4, m1_4, m2_4, m3_4); SHANI_MSG_STEP(m0_5, m1_5, m2_5, m3_5);
        SHANI_ROUND4_6(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, s0_4, s1_4, s0_5, s1_5, m0_0, m0_1, m0_2, m0_3, m0_4, m0_5, 16);

        SHANI_MSG_STEP(m1_0, m2_0, m3_0, m0_0); SHANI_MSG_STEP(m1_1, m2_1, m3_1, m0_1);
        SHANI_MSG_STEP(m1_2, m2_2, m3_2, m0_2); SHANI_MSG_STEP(m1_3, m2_3, m3_3, m0_3);
        SHANI_MSG_STEP(m1_4, m2_4, m3_4, m0_4); SHANI_MSG_STEP(m1_5, m2_5, m3_5, m0_5);
        SHANI_ROUND4_6(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, s0_4, s1_4, s0_5, s1_5, m1_0, m1_1, m1_2, m1_3, m1_4, m1_5, 20);

        SHANI_MSG_STEP(m2_0, m3_0, m0_0, m1_0); SHANI_MSG_STEP(m2_1, m3_1, m0_1, m1_1);
        SHANI_MSG_STEP(m2_2, m3_2, m0_2, m1_2); SHANI_MSG_STEP(m2_3, m3_3, m0_3, m1_3);
        SHANI_MSG_STEP(m2_4, m3_4, m0_4, m1_4); SHANI_MSG_STEP(m2_5, m3_5, m0_5, m1_5);
        SHANI_ROUND4_6(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, s0_4, s1_4, s0_5, s1_5, m2_0, m2_1, m2_2, m2_3, m2_4, m2_5, 24);

        SHANI_MSG_STEP(m3_0, m0_0, m1_0, m2_0); SHANI_MSG_STEP(m3_1, m0_1, m1_1, m2_1);
        SHANI_MSG_STEP(m3_2, m0_2, m1_2, m2_2); SHANI_MSG_STEP(m3_3, m0_3, m1_3, m2_3);
        SHANI_MSG_STEP(m3_4, m0_4, m1_4, m2_4); SHANI_MSG_STEP(m3_5, m0_5, m1_5, m2_5);
        SHANI_ROUND4_6(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, s0_4, s1_4, s0_5, s1_5, m3_0, m3_1, m3_2, m3_3, m3_4, m3_5, 28);

        SHANI_MSG_STEP(m0_0, m1_0, m2_0, m3_0); SHANI_MSG_STEP(m0_1, m1_1, m2_1, m3_1);
        SHANI_MSG_STEP(m0_2, m1_2, m2_2, m3_2); SHANI_MSG_STEP(m0_3, m1_3, m2_3, m3_3);
        SHANI_MSG_STEP(m0_4, m1_4, m2_4, m3_4); SHANI_MSG_STEP(m0_5, m1_5, m2_5, m3_5);
        SHANI_ROUND4_6(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, s0_4, s1_4, s0_5, s1_5, m0_0, m0_1, m0_2, m0_3, m0_4, m0_5, 32);

        SHANI_MSG_STEP(m1_0, m2_0, m3_0, m0_0); SHANI_MSG_STEP(m1_1, m2_1, m3_1, m0_1);
        SHANI_MSG_STEP(m1_2, m2_2, m3_2, m0_2); SHANI_MSG_STEP(m1_3, m2_3, m3_3, m0_3);
        SHANI_MSG_STEP(m1_4, m2_4, m3_4, m0_4); SHANI_MSG_STEP(m1_5, m2_5, m3_5, m0_5);
        SHANI_ROUND4_6(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, s0_4, s1_4, s0_5, s1_5, m1_0, m1_1, m1_2, m1_3, m1_4, m1_5, 36);

        SHANI_MSG_STEP(m2_0, m3_0, m0_0, m1_0); SHANI_MSG_STEP(m2_1, m3_1, m0_1, m1_1);
        SHANI_MSG_STEP(m2_2, m3_2, m0_2, m1_2); SHANI_MSG_STEP(m2_3, m3_3, m0_3, m1_3);
        SHANI_MSG_STEP(m2_4, m3_4, m0_4, m1_4); SHANI_MSG_STEP(m2_5, m3_5, m0_5, m1_5);
        SHANI_ROUND4_6(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, s0_4, s1_4, s0_5, s1_5, m2_0, m2_1, m2_2, m2_3, m2_4, m2_5, 40);

        SHANI_MSG_STEP(m3_0, m0_0, m1_0, m2_0); SHANI_MSG_STEP(m3_1, m0_1, m1_1, m2_1);
        SHANI_MSG_STEP(m3_2, m0_2, m1_2, m2_2); SHANI_MSG_STEP(m3_3, m0_3, m1_3, m2_3);
        SHANI_MSG_STEP(m3_4, m0_4, m1_4, m2_4); SHANI_MSG_STEP(m3_5, m0_5, m1_5, m2_5);
        SHANI_ROUND4_6(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, s0_4, s1_4, s0_5, s1_5, m3_0, m3_1, m3_2, m3_3, m3_4, m3_5, 44);

        SHANI_MSG_STEP(m0_0, m1_0, m2_0, m3_0); SHANI_MSG_STEP(m0_1, m1_1, m2_1, m3_1);
        SHANI_MSG_STEP(m0_2, m1_2, m2_2, m3_2); SHANI_MSG_STEP(m0_3, m1_3, m2_3, m3_3);
        SHANI_MSG_STEP(m0_4, m1_4, m2_4, m3_4); SHANI_MSG_STEP(m0_5, m1_5, m2_5, m3_5);
        SHANI_ROUND4_6(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, s0_4, s1_4, s0_5, s1_5, m0_0, m0_1, m0_2, m0_3, m0_4, m0_5, 48);

        SHANI_MSG_STEP(m1_0, m2_0, m3_0, m0_0); SHANI_MSG_STEP(m1_1, m2_1, m3_1, m0_1);
        SHANI_MSG_STEP(m1_2, m2_2, m3_2, m0_2); SHANI_MSG_STEP(m1_3, m2_3, m3_3, m0_3);
        SHANI_MSG_STEP(m1_4, m2_4, m3_4, m0_4); SHANI_MSG_STEP(m1_5, m2_5, m3_5, m0_5);
        SHANI_ROUND4_6(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, s0_4, s1_4, s0_5, s1_5, m1_0, m1_1, m1_2, m1_3, m1_4, m1_5, 52);

        SHANI_MSG_STEP(m2_0, m3_0, m0_0, m1_0); SHANI_MSG_STEP(m2_1, m3_1, m0_1, m1_1);
        SHANI_MSG_STEP(m2_2, m3_2, m0_2, m1_2); SHANI_MSG_STEP(m2_3, m3_3, m0_3, m1_3);
        SHANI_MSG_STEP(m2_4, m3_4, m0_4, m1_4); SHANI_MSG_STEP(m2_5, m3_5, m0_5, m1_5);
        SHANI_ROUND4_6(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, s0_4, s1_4, s0_5, s1_5, m2_0, m2_1, m2_2, m2_3, m2_4, m2_5, 56);

        SHANI_MSG_STEP(m3_0, m0_0, m1_0, m2_0); SHANI_MSG_STEP(m3_1, m0_1, m1_1, m2_1);
        SHANI_MSG_STEP(m3_2, m0_2, m1_2, m2_2); SHANI_MSG_STEP(m3_3, m0_3, m1_3, m2_3);
        SHANI_MSG_STEP(m3_4, m0_4, m1_4, m2_4); SHANI_MSG_STEP(m3_5, m0_5, m1_5, m2_5);

        __m128i kv60 = _mm_loadu_si128((const __m128i*)&K256[60]);
        s1_0 = _mm_sha256rnds2_epu32(s1_0, s0_0, _mm_add_epi32(m3_0, kv60));
        s1_1 = _mm_sha256rnds2_epu32(s1_1, s0_1, _mm_add_epi32(m3_1, kv60));
        s1_2 = _mm_sha256rnds2_epu32(s1_2, s0_2, _mm_add_epi32(m3_2, kv60));
        s1_3 = _mm_sha256rnds2_epu32(s1_3, s0_3, _mm_add_epi32(m3_3, kv60));
        s1_4 = _mm_sha256rnds2_epu32(s1_4, s0_4, _mm_add_epi32(m3_4, kv60));
        s1_5 = _mm_sha256rnds2_epu32(s1_5, s0_5, _mm_add_epi32(m3_5, kv60));
        if (_mm_cvtsi128_si32(s1_0) == (int)0xA41F32E7U) hits++;
        if (_mm_cvtsi128_si32(s1_1) == (int)0xA41F32E7U) hits++;
        if (_mm_cvtsi128_si32(s1_2) == (int)0xA41F32E7U) hits++;
        if (_mm_cvtsi128_si32(s1_3) == (int)0xA41F32E7U) hits++;
        if (_mm_cvtsi128_si32(s1_4) == (int)0xA41F32E7U) hits++;
        if (_mm_cvtsi128_si32(s1_5) == (int)0xA41F32E7U) hits++;
    }
    return hits;
}

#include <immintrin.h>
#include <stdint.h>

extern const uint32_t K256[64];

#include <immintrin.h>
#include <stdint.h>

extern const uint32_t K256[64];

__declspec(noinline) uint32_t test_shani_opt_regs2(uint32_t count) {
    uint32_t hits = 0;
    __m128i mid0 = _mm_setzero_si128(), mid1 = _mm_setzero_si128();
    __m128i init0 = mid0, init1 = mid1;
    __m128i pad1 = _mm_set_epi32(0, 0, 0, (int)0x80000000U);
    __m128i pad3 = _mm_set_epi32(0x00000280, 0, 0, 0);
    __m128i h2_pad3 = _mm_set_epi32(0x00000100, 0, 0, 0);

    __m128i kv, k0, k1, t0, t1;

    #define R2(s0_0, s1_0, s0_1, s1_1, m0, m1, k) do { \
        kv = _mm_loadu_si128((const __m128i*)&K256[k]); \
        k0 = _mm_add_epi32((m0), kv); \
        k1 = _mm_add_epi32((m1), kv); \
        (s1_0) = _mm_sha256rnds2_epu32((s1_0), (s0_0), k0); \
        (s1_1) = _mm_sha256rnds2_epu32((s1_1), (s0_1), k1); \
        (s0_0) = _mm_sha256rnds2_epu32((s0_0), (s1_0), _mm_shuffle_epi32(k0, 0x0e)); \
        (s0_1) = _mm_sha256rnds2_epu32((s0_1), (s1_1), _mm_shuffle_epi32(k1, 0x0e)); \
    } while(0)

    #define M2(m0_0, m1_0, m2_0, m3_0, m0_1, m1_1, m2_1, m3_1) do { \
        t0 = _mm_sha256msg1_epu32((m0_0), (m1_0)); \
        t0 = _mm_add_epi32(t0, _mm_alignr_epi8((m3_0), (m2_0), 4)); \
        (m0_0) = _mm_sha256msg2_epu32(t0, (m3_0)); \
        t1 = _mm_sha256msg1_epu32((m0_1), (m1_1)); \
        t1 = _mm_add_epi32(t1, _mm_alignr_epi8((m3_1), (m2_1), 4)); \
        (m0_1) = _mm_sha256msg2_epu32(t1, (m3_1)); \
    } while(0)

    for (uint32_t i = 0; i < count; i += 4) {
        // Pair A: nonces i, i+1
        {
            __m128i m0_0 = _mm_set_epi32(i, 0, 0, 0);
            __m128i m1_0 = pad1, m2_0 = _mm_setzero_si128(), m3_0 = pad3;
            __m128i m0_1 = _mm_set_epi32(i+1, 0, 0, 0);
            __m128i m1_1 = pad1, m2_1 = _mm_setzero_si128(), m3_1 = pad3;
            __m128i s0_0 = mid0, s1_0 = mid1;
            __m128i s0_1 = mid0, s1_1 = mid1;

            R2(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, 0);
            R2(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, 4);
            R2(s0_0, s1_0, s0_1, s1_1, m2_0, m2_1, 8);
            R2(s0_0, s1_0, s0_1, s1_1, m3_0, m3_1, 12);

            M2(m0_0, m1_0, m2_0, m3_0, m0_1, m1_1, m2_1, m3_1); R2(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, 16);
            M2(m1_0, m2_0, m3_0, m0_0, m1_1, m2_1, m3_1, m0_1); R2(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, 20);
            M2(m2_0, m3_0, m0_0, m1_0, m2_1, m3_1, m0_1, m1_1); R2(s0_0, s1_0, s0_1, s1_1, m2_0, m2_1, 24);
            M2(m3_0, m0_0, m1_0, m2_0, m3_1, m0_1, m1_1, m2_1); R2(s0_0, s1_0, s0_1, s1_1, m3_0, m3_1, 28);

            M2(m0_0, m1_0, m2_0, m3_0, m0_1, m1_1, m2_1, m3_1); R2(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, 32);
            M2(m1_0, m2_0, m3_0, m0_0, m1_1, m2_1, m3_1, m0_1); R2(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, 36);
            M2(m2_0, m3_0, m0_0, m1_0, m2_1, m3_1, m0_1, m1_1); R2(s0_0, s1_0, s0_1, s1_1, m2_0, m2_1, 40);
            M2(m3_0, m0_0, m1_0, m2_0, m3_1, m0_1, m1_1, m2_1); R2(s0_0, s1_0, s0_1, s1_1, m3_0, m3_1, 44);

            M2(m0_0, m1_0, m2_0, m3_0, m0_1, m1_1, m2_1, m3_1); R2(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, 48);
            M2(m1_0, m2_0, m3_0, m0_0, m1_1, m2_1, m3_1, m0_1); R2(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, 52);
            M2(m2_0, m3_0, m0_0, m1_0, m2_1, m3_1, m0_1, m1_1); R2(s0_0, s1_0, s0_1, s1_1, m2_0, m2_1, 56);
            M2(m3_0, m0_0, m1_0, m2_0, m3_1, m0_1, m1_1, m2_1); R2(s0_0, s1_0, s0_1, s1_1, m3_0, m3_1, 60);

            __m128i out0_0 = _mm_add_epi32(s0_0, mid0); __m128i out1_0 = _mm_add_epi32(s1_0, mid1);
            __m128i out0_1 = _mm_add_epi32(s0_1, mid0); __m128i out1_1 = _mm_add_epi32(s1_1, mid1);

            m0_0 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_0), _mm_castsi128_ps(out1_0), 0xee));
            m1_0 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_0), _mm_castsi128_ps(out1_0), 0x44));
            m2_0 = pad1; m3_0 = h2_pad3;
            m0_1 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_1), _mm_castsi128_ps(out1_1), 0xee));
            m1_1 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_1), _mm_castsi128_ps(out1_1), 0x44));
            m2_1 = pad1; m3_1 = h2_pad3;

            s0_0 = init0; s1_0 = init1;
            s0_1 = init0; s1_1 = init1;

            R2(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, 0);
            R2(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, 4);
            R2(s0_0, s1_0, s0_1, s1_1, m2_0, m2_1, 8);
            R2(s0_0, s1_0, s0_1, s1_1, m3_0, m3_1, 12);

            M2(m0_0, m1_0, m2_0, m3_0, m0_1, m1_1, m2_1, m3_1); R2(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, 16);
            M2(m1_0, m2_0, m3_0, m0_0, m1_1, m2_1, m3_1, m0_1); R2(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, 20);
            M2(m2_0, m3_0, m0_0, m1_0, m2_1, m3_1, m0_1, m1_1); R2(s0_0, s1_0, s0_1, s1_1, m2_0, m2_1, 24);
            M2(m3_0, m0_0, m1_0, m2_0, m3_1, m0_1, m1_1, m2_1); R2(s0_0, s1_0, s0_1, s1_1, m3_0, m3_1, 28);

            M2(m0_0, m1_0, m2_0, m3_0, m0_1, m1_1, m2_1, m3_1); R2(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, 32);
            M2(m1_0, m2_0, m3_0, m0_0, m1_1, m2_1, m3_1, m0_1); R2(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, 36);
            M2(m2_0, m3_0, m0_0, m1_0, m2_1, m3_1, m0_1, m1_1); R2(s0_0, s1_0, s0_1, s1_1, m2_0, m2_1, 40);
            M2(m3_0, m0_0, m1_0, m2_0, m3_1, m0_1, m1_1, m2_1); R2(s0_0, s1_0, s0_1, s1_1, m3_0, m3_1, 44);

            M2(m0_0, m1_0, m2_0, m3_0, m0_1, m1_1, m2_1, m3_1); R2(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, 48);
            M2(m1_0, m2_0, m3_0, m0_0, m1_1, m2_1, m3_1, m0_1); R2(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, 52);
            M2(m2_0, m3_0, m0_0, m1_0, m2_1, m3_1, m0_1, m1_1); R2(s0_0, s1_0, s0_1, s1_1, m2_0, m2_1, 56);
            M2(m3_0, m0_0, m1_0, m2_0, m3_1, m0_1, m1_1, m2_1);

            kv = _mm_loadu_si128((const __m128i*)&K256[60]);
            s1_0 = _mm_sha256rnds2_epu32(s1_0, s0_0, _mm_add_epi32(m3_0, kv));
            s1_1 = _mm_sha256rnds2_epu32(s1_1, s0_1, _mm_add_epi32(m3_1, kv));
            if (_mm_cvtsi128_si32(s1_0) == 0) hits++;
            if (_mm_cvtsi128_si32(s1_1) == 0) hits++;
        }
        // Pair B: nonces i+2, i+3
        {
            __m128i m0_2 = _mm_set_epi32(i+2, 0, 0, 0);
            __m128i m1_2 = pad1, m2_2 = _mm_setzero_si128(), m3_2 = pad3;
            __m128i m0_3 = _mm_set_epi32(i+3, 0, 0, 0);
            __m128i m1_3 = pad1, m2_3 = _mm_setzero_si128(), m3_3 = pad3;
            __m128i s0_2 = mid0, s1_2 = mid1;
            __m128i s0_3 = mid0, s1_3 = mid1;

            R2(s0_2, s1_2, s0_3, s1_3, m0_2, m0_3, 0);
            R2(s0_2, s1_2, s0_3, s1_3, m1_2, m1_3, 4);
            R2(s0_2, s1_2, s0_3, s1_3, m2_2, m2_3, 8);
            R2(s0_2, s1_2, s0_3, s1_3, m3_2, m3_3, 12);

            M2(m0_2, m1_2, m2_2, m3_2, m0_3, m1_3, m2_3, m3_3); R2(s0_2, s1_2, s0_3, s1_3, m0_2, m0_3, 16);
            M2(m1_2, m2_2, m3_2, m0_2, m1_3, m2_3, m3_3, m0_3); R2(s0_2, s1_2, s0_3, s1_3, m1_2, m1_3, 20);
            M2(m2_2, m3_2, m0_2, m1_2, m2_3, m3_3, m0_3, m1_3); R2(s0_2, s1_2, s0_3, s1_3, m2_2, m2_3, 24);
            M2(m3_2, m0_2, m1_2, m2_2, m3_3, m0_3, m1_3, m2_3); R2(s0_2, s1_2, s0_3, s1_3, m3_2, m3_3, 28);

            M2(m0_2, m1_2, m2_2, m3_2, m0_3, m1_3, m2_3, m3_3); R2(s0_2, s1_2, s0_3, s1_3, m0_2, m0_3, 32);
            M2(m1_2, m2_2, m3_2, m0_2, m1_3, m2_3, m3_3, m0_3); R2(s0_2, s1_2, s0_3, s1_3, m1_2, m1_3, 36);
            M2(m2_2, m3_2, m0_2, m1_2, m2_3, m3_3, m0_3, m1_3); R2(s0_2, s1_2, s0_3, s1_3, m2_2, m2_3, 40);
            M2(m3_2, m0_2, m1_2, m2_2, m3_3, m0_3, m1_3, m2_3); R2(s0_2, s1_2, s0_3, s1_3, m3_2, m3_3, 44);

            M2(m0_2, m1_2, m2_2, m3_2, m0_3, m1_3, m2_3, m3_3); R2(s0_2, s1_2, s0_3, s1_3, m0_2, m0_3, 48);
            M2(m1_2, m2_2, m3_2, m0_2, m1_3, m2_3, m3_3, m0_3); R2(s0_2, s1_2, s0_3, s1_3, m1_2, m1_3, 52);
            M2(m2_2, m3_2, m0_2, m1_2, m2_3, m3_3, m0_3, m1_3); R2(s0_2, s1_2, s0_3, s1_3, m2_2, m2_3, 56);
            M2(m3_2, m0_2, m1_2, m2_2, m3_3, m0_3, m1_3, m2_3); R2(s0_2, s1_2, s0_3, s1_3, m3_2, m3_3, 60);

            __m128i out0_2 = _mm_add_epi32(s0_2, mid0); __m128i out1_2 = _mm_add_epi32(s1_2, mid1);
            __m128i out0_3 = _mm_add_epi32(s0_3, mid0); __m128i out1_3 = _mm_add_epi32(s1_3, mid1);

            m0_2 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_2), _mm_castsi128_ps(out1_2), 0xee));
            m1_2 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_2), _mm_castsi128_ps(out1_2), 0x44));
            m2_2 = pad1; m3_2 = h2_pad3;
            m0_3 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_3), _mm_castsi128_ps(out1_3), 0xee));
            m1_3 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_3), _mm_castsi128_ps(out1_3), 0x44));
            m2_3 = pad1; m3_3 = h2_pad3;

            s0_2 = init0; s1_2 = init1;
            s0_3 = init0; s1_3 = init1;

            R2(s0_2, s1_2, s0_3, s1_3, m0_2, m0_3, 0);
            R2(s0_2, s1_2, s0_3, s1_3, m1_2, m1_3, 4);
            R2(s0_2, s1_2, s0_3, s1_3, m2_2, m2_3, 8);
            R2(s0_2, s1_2, s0_3, s1_3, m3_2, m3_3, 12);

            M2(m0_2, m1_2, m2_2, m3_2, m0_3, m1_3, m2_3, m3_3); R2(s0_2, s1_2, s0_3, s1_3, m0_2, m0_3, 16);
            M2(m1_2, m2_2, m3_2, m0_2, m1_3, m2_3, m3_3, m0_3); R2(s0_2, s1_2, s0_3, s1_3, m1_2, m1_3, 20);
            M2(m2_2, m3_2, m0_2, m1_2, m2_3, m3_3, m0_3, m1_3); R2(s0_2, s1_2, s0_3, s1_3, m2_2, m2_3, 24);
            M2(m3_2, m0_2, m1_2, m2_2, m3_3, m0_3, m1_3, m2_3); R2(s0_2, s1_2, s0_3, s1_3, m3_2, m3_3, 28);

            M2(m0_2, m1_2, m2_2, m3_2, m0_3, m1_3, m2_3, m3_3); R2(s0_2, s1_2, s0_3, s1_3, m0_2, m0_3, 32);
            M2(m1_2, m2_2, m3_2, m0_2, m1_3, m2_3, m3_3, m0_3); R2(s0_2, s1_2, s0_3, s1_3, m1_2, m1_3, 36);
            M2(m2_2, m3_2, m0_2, m1_2, m2_3, m3_3, m0_3, m1_3); R2(s0_2, s1_2, s0_3, s1_3, m2_2, m2_3, 40);
            M2(m3_2, m0_2, m1_2, m2_2, m3_3, m0_3, m1_3, m2_3); R2(s0_2, s1_2, s0_3, s1_3, m3_2, m3_3, 44);

            M2(m0_2, m1_2, m2_2, m3_2, m0_3, m1_3, m2_3, m3_3); R2(s0_2, s1_2, s0_3, s1_3, m0_2, m0_3, 48);
            M2(m1_2, m2_2, m3_2, m0_2, m1_3, m2_3, m3_3, m0_3); R2(s0_2, s1_2, s0_3, s1_3, m1_2, m1_3, 52);
            M2(m2_2, m3_2, m0_2, m1_2, m2_3, m3_3, m0_3, m1_3); R2(s0_2, s1_2, s0_3, s1_3, m2_2, m2_3, 56);
            M2(m3_2, m0_2, m1_2, m2_2, m3_3, m0_3, m1_3, m2_3);

            kv = _mm_loadu_si128((const __m128i*)&K256[60]);
            s1_2 = _mm_sha256rnds2_epu32(s1_2, s0_2, _mm_add_epi32(m3_2, kv));
            s1_3 = _mm_sha256rnds2_epu32(s1_3, s0_3, _mm_add_epi32(m3_3, kv));
            if (_mm_cvtsi128_si32(s1_2) == 0) hits++;
            if (_mm_cvtsi128_si32(s1_3) == 0) hits++;
        }
    }
    return hits;
}

int main() {
    uint32_t count = 3000000U;

    printf("=================================================================\n");
    printf("  SHA-NI INTERLEAVE SWEEP BENCHMARK (1, 2, 3, 4, 6 way)\n");
    printf("=================================================================\n");

    /* Warmup */
    bench_2way(2000000U);

    volatile uint32_t total_hits = 0;
    int factors[] = {1, 2, 3, 4, 6};

    printf("\n--- P-CORE (Core 0, Golden Cove) ---\n");
    SetThreadAffinityMask(GetCurrentThread(), (DWORD_PTR)1);
    for (int f = 0; f < 5; ++f) {
        int factor = factors[f];
        double best_el = 1e9;
        for (int t = 0; t < 5; ++t) {
            double t0 = get_time_sec();
            uint32_t h = 0;
            if (factor == 1) h = bench_1way(count);
            else if (factor == 2) h = bench_2way(count);
            else if (factor == 3) h = bench_3way(count);
            else if (factor == 4) h = bench_4way(count);
            else if (factor == 6) h = bench_6way(count);
            total_hits += h;
            double t1 = get_time_sec();
            double el = t1 - t0;
            if (el < best_el) best_el = el;
        }
        double rate = (double)count / best_el;
        printf("P-Core Interleave %d-way: %.2f Mnonces/sec (%.2f Mcomp/s, best time: %.4fs)\n",
               factor, rate / 1e6, (rate * 2) / 1e6, best_el);
    }

    printf("\n--- E-CORE (Core 4, Gracemont, CPU #8) ---\n");
    SetThreadAffinityMask(GetCurrentThread(), ((DWORD_PTR)1 << 8));
    for (int f = 0; f < 5; ++f) {
        int factor = factors[f];
        double best_el = 1e9;
        for (int t = 0; t < 5; ++t) {
            double t0 = get_time_sec();
            uint32_t h = 0;
            if (factor == 1) h = bench_1way(count);
            else if (factor == 2) h = bench_2way(count);
            else if (factor == 3) h = bench_3way(count);
            else if (factor == 4) h = bench_4way(count);
            else if (factor == 6) h = bench_6way(count);
            total_hits += h;
            double t1 = get_time_sec();
            double el = t1 - t0;
            if (el < best_el) best_el = el;
        }
        double rate = (double)count / best_el;
        printf("E-Core Interleave %d-way: %.2f Mnonces/sec (%.2f Mcomp/s, best time: %.4fs)\n",
               factor, rate / 1e6, (rate * 2) / 1e6, best_el);
    }

    
    printf("\n--- Hand-Scheduled 4-Way (Zero-Spill Goal) ---\n");
    SetThreadAffinityMask(GetCurrentThread(), (DWORD_PTR)1);
    for (int t = 0; t < 3; ++t) {
        double t0 = get_time_sec();
        uint32_t h = test_shani_opt_regs2(count);
        total_hits += h;
        double t1 = get_time_sec();
        double el = t1 - t0;
        printf("P-Core Hand-Scheduled 4-Way: %.2f Mnonces/sec (best: %.4fs)\n", (double)count / el / 1e6, el);
    }
    SetThreadAffinityMask(GetCurrentThread(), ((DWORD_PTR)1 << 8));
    for (int t = 0; t < 3; ++t) {
        double t0 = get_time_sec();
        uint32_t h = test_shani_opt_regs2(count);
        total_hits += h;
        double t1 = get_time_sec();
        double el = t1 - t0;
        printf("E-Core Hand-Scheduled 4-Way: %.2f Mnonces/sec (best: %.4fs)\n", (double)count / el / 1e6, el);
    }

    printf("\nAccumulated hits check: %u\n", total_hits);
    
    printf("\n--- Hand-Scheduled 4-Way (Zero-Spill Goal) ---\n");
    SetThreadAffinityMask(GetCurrentThread(), (DWORD_PTR)1);
    for (int t = 0; t < 3; ++t) {
        double t0 = get_time_sec();
        uint32_t h = test_shani_opt_regs2(count);
        double t1 = get_time_sec();
        double el = t1 - t0;
        printf("P-Core Hand-Scheduled 4-Way: %.2f Mnonces/sec (best: %.4fs)\n", (double)count / el / 1e6, el);
    }
    SetThreadAffinityMask(GetCurrentThread(), ((DWORD_PTR)1 << 8));
    for (int t = 0; t < 3; ++t) {
        double t0 = get_time_sec();
        uint32_t h = test_shani_opt_regs2(count);
        double t1 = get_time_sec();
        double el = t1 - t0;
        printf("E-Core Hand-Scheduled 4-Way: %.2f Mnonces/sec (best: %.4fs)\n", (double)count / el / 1e6, el);
    }

    return 0;
}

