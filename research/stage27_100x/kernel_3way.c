/*
 * KERNEL_3WAY.C - 3-Way Concurrent SHA-NI Pipeline
 *
 * Implements 3-way concurrent Bitcoin SHA-256d hashing:
 *   - 3 independent lanes (Lane 0, 1, 2) computed simultaneously.
 *   - Evaluates register pressure and spill traffic: 3 * (2 state + 4 msg) = 18 XMM registers,
 *     which exceeds the 16 architectural XMM registers.
 */

#define _CRT_SECURE_NO_WARNINGS 1
#include <immintrin.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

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

static inline uint32_t bswap32(uint32_t x) {
    return _byteswap_ulong(x);
}

#define RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m0, m1, m2, k_idx) do { \
    __m128i _kv = _mm_loadu_si128((const __m128i*)&K256[(k_idx)]); \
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

#define MSG_STEP(m0, m1, m2, m3) do { \
    __m128i _t = _mm_sha256msg1_epu32((m0), (m1)); \
    _t = _mm_add_epi32(_t, _mm_alignr_epi8((m3), (m2), 4)); \
    (m0) = _mm_sha256msg2_epu32(_t, (m3)); \
} while(0)

void kernel_3way_batch(
    const uint32_t midstate[8],
    uint32_t W0, uint32_t W1, uint32_t W2,
    uint32_t start_nonce,
    uint32_t count,
    uint8_t *out_digests
) {
    __m128i ms0 = _mm_set_epi32(midstate[0], midstate[1], midstate[4], midstate[5]);
    __m128i ms1 = _mm_set_epi32(midstate[2], midstate[3], midstate[6], midstate[7]);

    __m128i h2_init0 = _mm_set_epi32(0x6a09e667, 0xbb67ae85, 0x510e527f, 0x9b05688c);
    __m128i h2_init1 = _mm_set_epi32(0x3c6ef372, 0xa54ff53a, 0x1f83d9ab, 0x5be0cd19);

    uint32_t count3 = count - (count % 3);

    for (uint32_t i = 0; i < count3; i += 3) {
        uint32_t n0 = bswap32(start_nonce + i + 0);
        uint32_t n1 = bswap32(start_nonce + i + 1);
        uint32_t n2 = bswap32(start_nonce + i + 2);

        __m128i m0_0 = _mm_set_epi32(n0, W2, W1, W0);
        __m128i m0_1 = _mm_set_epi32(n1, W2, W1, W0);
        __m128i m0_2 = _mm_set_epi32(n2, W2, W1, W0);

        __m128i m1_0 = _mm_set_epi32(0, 0, 0, 0x80000000);
        __m128i m1_1 = m1_0; __m128i m1_2 = m1_0;

        __m128i m2_0 = _mm_setzero_si128();
        __m128i m2_1 = m2_0; __m128i m2_2 = m2_0;

        __m128i m3_0 = _mm_set_epi32(0x00000280, 0, 0, 0);
        __m128i m3_1 = m3_0; __m128i m3_2 = m3_0;

        __m128i s0_0 = ms0, s1_0 = ms1;
        __m128i s0_1 = ms0, s1_1 = ms1;
        __m128i s0_2 = ms0, s1_2 = ms1;

        /* HASH 1 ROUNDS 0..15 */
        RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m0_0, m0_1, m0_2, 0);
        RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m1_0, m1_1, m1_2, 4);
        RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m2_0, m2_1, m2_2, 8);
        RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m3_0, m3_1, m3_2, 12);

        /* HASH 1 ROUNDS 16..63 */
        MSG_STEP(m0_0, m1_0, m2_0, m3_0); MSG_STEP(m0_1, m1_1, m2_1, m3_1); MSG_STEP(m0_2, m1_2, m2_2, m3_2);
        RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m0_0, m0_1, m0_2, 16);
        MSG_STEP(m1_0, m2_0, m3_0, m0_0); MSG_STEP(m1_1, m2_1, m3_1, m0_1); MSG_STEP(m1_2, m2_2, m3_2, m0_2);
        RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m1_0, m1_1, m1_2, 20);
        MSG_STEP(m2_0, m3_0, m0_0, m1_0); MSG_STEP(m2_1, m3_1, m0_1, m1_1); MSG_STEP(m2_2, m3_2, m0_2, m1_2);
        RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m2_0, m2_1, m2_2, 24);
        MSG_STEP(m3_0, m0_0, m1_0, m2_0); MSG_STEP(m3_1, m0_1, m1_1, m2_1); MSG_STEP(m3_2, m0_2, m1_2, m2_2);
        RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m3_0, m3_1, m3_2, 28);

        MSG_STEP(m0_0, m1_0, m2_0, m3_0); MSG_STEP(m0_1, m1_1, m2_1, m3_1); MSG_STEP(m0_2, m1_2, m2_2, m3_2);
        RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m0_0, m0_1, m0_2, 32);
        MSG_STEP(m1_0, m2_0, m3_0, m0_0); MSG_STEP(m1_1, m2_1, m3_1, m0_1); MSG_STEP(m1_2, m2_2, m3_2, m0_2);
        RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m1_0, m1_1, m1_2, 36);
        MSG_STEP(m2_0, m3_0, m0_0, m1_0); MSG_STEP(m2_1, m3_1, m0_1, m1_1); MSG_STEP(m2_2, m3_2, m0_2, m1_2);
        RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m2_0, m2_1, m2_2, 40);
        MSG_STEP(m3_0, m0_0, m1_0, m2_0); MSG_STEP(m3_1, m0_1, m1_1, m2_1); MSG_STEP(m3_2, m0_2, m1_2, m2_2);
        RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m3_0, m3_1, m3_2, 44);

        MSG_STEP(m0_0, m1_0, m2_0, m3_0); MSG_STEP(m0_1, m1_1, m2_1, m3_1); MSG_STEP(m0_2, m1_2, m2_2, m3_2);
        RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m0_0, m0_1, m0_2, 48);
        MSG_STEP(m1_0, m2_0, m3_0, m0_0); MSG_STEP(m1_1, m2_1, m3_1, m0_1); MSG_STEP(m1_2, m2_2, m3_2, m0_2);
        RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m1_0, m1_1, m1_2, 52);
        MSG_STEP(m2_0, m3_0, m0_0, m1_0); MSG_STEP(m2_1, m3_1, m0_1, m1_1); MSG_STEP(m2_2, m3_2, m0_2, m1_2);
        RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m2_0, m2_1, m2_2, 56);
        MSG_STEP(m3_0, m0_0, m1_0, m2_0); MSG_STEP(m3_1, m0_1, m1_1, m2_1); MSG_STEP(m3_2, m0_2, m1_2, m2_2);
        RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m3_0, m3_1, m3_2, 60);

        /* FINALIZE HASH 1 */
        s0_0 = _mm_add_epi32(s0_0, ms0); s1_0 = _mm_add_epi32(s1_0, ms1);
        s0_1 = _mm_add_epi32(s0_1, ms0); s1_1 = _mm_add_epi32(s1_1, ms1);
        s0_2 = _mm_add_epi32(s0_2, ms0); s1_2 = _mm_add_epi32(s1_2, ms1);

#define SHUF_PS_SI128(a, b, imm8) _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(a), _mm_castsi128_ps(b), (imm8)))

        /* HASH 2 PREPARATION */
        m0_0 = SHUF_PS_SI128(s0_0, s1_0, 0xbb); m1_0 = SHUF_PS_SI128(s0_0, s1_0, 0x11);
        m0_1 = SHUF_PS_SI128(s0_1, s1_1, 0xbb); m1_1 = SHUF_PS_SI128(s0_1, s1_1, 0x11);
        m0_2 = SHUF_PS_SI128(s0_2, s1_2, 0xbb); m1_2 = SHUF_PS_SI128(s0_2, s1_2, 0x11);

        m2_0 = _mm_set_epi32(0, 0, 0, 0x80000000);
        m2_1 = m2_0; m2_2 = m2_0;

        m3_0 = _mm_set_epi32(0x00000100, 0, 0, 0);
        m3_1 = m3_0; m3_2 = m3_0;

        s0_0 = h2_init0; s1_0 = h2_init1;
        s0_1 = h2_init0; s1_1 = h2_init1;
        s0_2 = h2_init0; s1_2 = h2_init1;

        /* HASH 2 ROUNDS 0..15 */
        RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m0_0, m0_1, m0_2, 0);
        RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m1_0, m1_1, m1_2, 4);
        RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m2_0, m2_1, m2_2, 8);
        RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m3_0, m3_1, m3_2, 12);

        /* HASH 2 ROUNDS 16..63 */
        MSG_STEP(m0_0, m1_0, m2_0, m3_0); MSG_STEP(m0_1, m1_1, m2_1, m3_1); MSG_STEP(m0_2, m1_2, m2_2, m3_2);
        RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m0_0, m0_1, m0_2, 16);
        MSG_STEP(m1_0, m2_0, m3_0, m0_0); MSG_STEP(m1_1, m2_1, m3_1, m0_1); MSG_STEP(m1_2, m2_2, m3_2, m0_2);
        RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m1_0, m1_1, m1_2, 20);
        MSG_STEP(m2_0, m3_0, m0_0, m1_0); MSG_STEP(m2_1, m3_1, m0_1, m1_1); MSG_STEP(m2_2, m3_2, m0_2, m1_2);
        RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m2_0, m2_1, m2_2, 24);
        MSG_STEP(m3_0, m0_0, m1_0, m2_0); MSG_STEP(m3_1, m0_1, m1_1, m2_1); MSG_STEP(m3_2, m0_2, m1_2, m2_2);
        RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m3_0, m3_1, m3_2, 28);

        MSG_STEP(m0_0, m1_0, m2_0, m3_0); MSG_STEP(m0_1, m1_1, m2_1, m3_1); MSG_STEP(m0_2, m1_2, m2_2, m3_2);
        RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m0_0, m0_1, m0_2, 32);
        MSG_STEP(m1_0, m2_0, m3_0, m0_0); MSG_STEP(m1_1, m2_1, m3_1, m0_1); MSG_STEP(m1_2, m2_2, m3_2, m0_2);
        RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m1_0, m1_1, m1_2, 36);
        MSG_STEP(m2_0, m3_0, m0_0, m1_0); MSG_STEP(m2_1, m3_1, m0_1, m1_1); MSG_STEP(m2_2, m3_2, m0_2, m1_2);
        RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m2_0, m2_1, m2_2, 40);
        MSG_STEP(m3_0, m0_0, m1_0, m2_0); MSG_STEP(m3_1, m0_1, m1_1, m2_1); MSG_STEP(m3_2, m0_2, m1_2, m2_2);
        RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m3_0, m3_1, m3_2, 44);

        MSG_STEP(m0_0, m1_0, m2_0, m3_0); MSG_STEP(m0_1, m1_1, m2_1, m3_1); MSG_STEP(m0_2, m1_2, m2_2, m3_2);
        RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m0_0, m0_1, m0_2, 48);
        MSG_STEP(m1_0, m2_0, m3_0, m0_0); MSG_STEP(m1_1, m2_1, m3_1, m0_1); MSG_STEP(m1_2, m2_2, m3_2, m0_2);
        RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m1_0, m1_1, m1_2, 52);
        MSG_STEP(m2_0, m3_0, m0_0, m1_0); MSG_STEP(m2_1, m3_1, m0_1, m1_1); MSG_STEP(m2_2, m3_2, m0_2, m1_2);
        RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m2_0, m2_1, m2_2, 56);
        MSG_STEP(m3_0, m0_0, m1_0, m2_0); MSG_STEP(m3_1, m0_1, m1_1, m2_1); MSG_STEP(m3_2, m0_2, m1_2, m2_2);
        RNDS4_3WAY(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, m3_0, m3_1, m3_2, 60);

        if (out_digests) {
            s0_0 = _mm_add_epi32(s0_0, h2_init0); s1_0 = _mm_add_epi32(s1_0, h2_init1);
            s0_1 = _mm_add_epi32(s0_1, h2_init0); s1_1 = _mm_add_epi32(s1_1, h2_init1);
            s0_2 = _mm_add_epi32(s0_2, h2_init0); s1_2 = _mm_add_epi32(s1_2, h2_init1);

            __m128i shuf_mask = _mm_set_epi8(12, 13, 14, 15, 8, 9, 10, 11, 4, 5, 6, 7, 0, 1, 2, 3);
            __m128i o0_0 = _mm_shuffle_epi8(SHUF_PS_SI128(s0_0, s1_0, 0xbb), shuf_mask);
            __m128i o1_0 = _mm_shuffle_epi8(SHUF_PS_SI128(s0_0, s1_0, 0x11), shuf_mask);
            __m128i o0_1 = _mm_shuffle_epi8(SHUF_PS_SI128(s0_1, s1_1, 0xbb), shuf_mask);
            __m128i o1_1 = _mm_shuffle_epi8(SHUF_PS_SI128(s0_1, s1_1, 0x11), shuf_mask);
            __m128i o0_2 = _mm_shuffle_epi8(SHUF_PS_SI128(s0_2, s1_2, 0xbb), shuf_mask);
            __m128i o1_2 = _mm_shuffle_epi8(SHUF_PS_SI128(s0_2, s1_2, 0x11), shuf_mask);

            _mm_storeu_si128((__m128i*)(out_digests + 32 * i), o0_0);
            _mm_storeu_si128((__m128i*)(out_digests + 32 * i + 16), o1_0);
            _mm_storeu_si128((__m128i*)(out_digests + 32 * (i + 1)), o0_1);
            _mm_storeu_si128((__m128i*)(out_digests + 32 * (i + 1) + 16), o1_1);
            _mm_storeu_si128((__m128i*)(out_digests + 32 * (i + 2)), o0_2);
            _mm_storeu_si128((__m128i*)(out_digests + 32 * (i + 2) + 16), o1_2);
        }
    }
}
