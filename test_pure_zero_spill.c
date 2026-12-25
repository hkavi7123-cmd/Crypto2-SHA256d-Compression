#include <immintrin.h>
#include <stdint.h>

#define SHANI_MSG_STEP(a, b, c, d) do { \
    (a) = _mm_sha256msg1_epu32((a), (b)); \
    (a) = _mm_add_epi32((a), _mm_alignr_epi8((d), (c), 4)); \
    (a) = _mm_sha256msg2_epu32((a), (d)); \
} while(0)

#define SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m0, m1, kv) do { \
    __m128i _k0 = _mm_add_epi32((m0), (kv)); \
    __m128i _k1 = _mm_add_epi32((m1), (kv)); \
    (s1_0) = _mm_sha256rnds2_epu32((s1_0), (s0_0), _k0); \
    (s1_1) = _mm_sha256rnds2_epu32((s1_1), (s0_1), _k1); \
    (s0_0) = _mm_sha256rnds2_epu32((s0_0), (s1_0), _mm_shuffle_epi32(_k0, 0x0e)); \
    (s0_1) = _mm_sha256rnds2_epu32((s0_1), (s1_1), _mm_shuffle_epi32(_k1, 0x0e)); \
} while(0)

__declspec(align(64)) static const uint32_t K256[64] = {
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

__declspec(align(64)) static const uint32_t H256_INIT_WORDS[8] = {
    0x6a09e667U, 0xbb67ae85U, 0x3c6ef372U, 0xa54ff53aU,
    0x510e527fU, 0x9b05688cU, 0x1f83d9abU, 0x5be0cd19U
};

__declspec(noinline) void zero_spill_2way_core(
    const uint32_t midstate[8],
    uint32_t W0, uint32_t W1, uint32_t W2,
    uint32_t start_nonce,
    uint32_t count,
    uint8_t *out_digests
) {
    __m128i m0_base = _mm_set_epi32(0, (int)W2, (int)W1, (int)W0);

    for (uint32_t i = 0; i < count; i += 2) {
        uint32_t n0 = start_nonce + i;
        uint32_t n1 = start_nonce + i + 1;

        __m128i m0_0 = _mm_insert_epi32(m0_base, (int)_byteswap_ulong(n0), 3);
        __m128i m1_0 = _mm_set_epi32(0, 0, 0, (int)0x80000000U);
        __m128i m2_0 = _mm_setzero_si128();
        __m128i m3_0 = _mm_set_epi32(0x00000280, 0, 0, 0);

        __m128i m0_1 = _mm_insert_epi32(m0_base, (int)_byteswap_ulong(n1), 3);
        __m128i m1_1 = _mm_set_epi32(0, 0, 0, (int)0x80000000U);
        __m128i m2_1 = _mm_setzero_si128();
        __m128i m3_1 = _mm_set_epi32(0x00000280, 0, 0, 0);

        __m128i s0_0 = _mm_set_epi32((int)midstate[0], (int)midstate[1], (int)midstate[4], (int)midstate[5]);
        __m128i s1_0 = _mm_set_epi32((int)midstate[2], (int)midstate[3], (int)midstate[6], (int)midstate[7]);
        __m128i s0_1 = s0_0;
        __m128i s1_1 = s1_0;

        SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, _mm_load_si128((const __m128i*)&K256[0]));
        SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, _mm_load_si128((const __m128i*)&K256[4]));
        SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m2_0, m2_1, _mm_load_si128((const __m128i*)&K256[8]));
        SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m3_0, m3_1, _mm_load_si128((const __m128i*)&K256[12]));

        SHANI_MSG_STEP(m0_0, m1_0, m2_0, m3_0); SHANI_MSG_STEP(m0_1, m1_1, m2_1, m3_1);
        SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, _mm_load_si128((const __m128i*)&K256[16]));
        SHANI_MSG_STEP(m1_0, m2_0, m3_0, m0_0); SHANI_MSG_STEP(m1_1, m2_1, m3_1, m0_1);
        SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, _mm_load_si128((const __m128i*)&K256[20]));
        SHANI_MSG_STEP(m2_0, m3_0, m0_0, m1_0); SHANI_MSG_STEP(m2_1, m3_1, m0_1, m1_1);
        SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m2_0, m2_1, _mm_load_si128((const __m128i*)&K256[24]));
        SHANI_MSG_STEP(m3_0, m0_0, m1_0, m2_0); SHANI_MSG_STEP(m3_1, m0_1, m1_1, m2_1);
        SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m3_0, m3_1, _mm_load_si128((const __m128i*)&K256[28]));

        SHANI_MSG_STEP(m0_0, m1_0, m2_0, m3_0); SHANI_MSG_STEP(m0_1, m1_1, m2_1, m3_1);
        SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, _mm_load_si128((const __m128i*)&K256[32]));
        SHANI_MSG_STEP(m1_0, m2_0, m3_0, m0_0); SHANI_MSG_STEP(m1_1, m2_1, m3_1, m0_1);
        SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, _mm_load_si128((const __m128i*)&K256[36]));
        SHANI_MSG_STEP(m2_0, m3_0, m0_0, m1_0); SHANI_MSG_STEP(m2_1, m3_1, m0_1, m1_1);
        SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m2_0, m2_1, _mm_load_si128((const __m128i*)&K256[40]));
        SHANI_MSG_STEP(m3_0, m0_0, m1_0, m2_0); SHANI_MSG_STEP(m3_1, m0_1, m1_1, m2_1);
        SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m3_0, m3_1, _mm_load_si128((const __m128i*)&K256[44]));

        SHANI_MSG_STEP(m0_0, m1_0, m2_0, m3_0); SHANI_MSG_STEP(m0_1, m1_1, m2_1, m3_1);
        SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, _mm_load_si128((const __m128i*)&K256[48]));
        SHANI_MSG_STEP(m1_0, m2_0, m3_0, m0_0); SHANI_MSG_STEP(m1_1, m2_1, m3_1, m0_1);
        SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, _mm_load_si128((const __m128i*)&K256[52]));
        SHANI_MSG_STEP(m2_0, m3_0, m0_0, m1_0); SHANI_MSG_STEP(m2_1, m3_1, m0_1, m1_1);
        SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m2_0, m2_1, _mm_load_si128((const __m128i*)&K256[56]));
        SHANI_MSG_STEP(m3_0, m0_0, m1_0, m2_0); SHANI_MSG_STEP(m3_1, m0_1, m1_1, m2_1);
        SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m3_0, m3_1, _mm_load_si128((const __m128i*)&K256[60]));

        /* Hash 1 finalize */
        __m128i mid0_v = _mm_set_epi32((int)midstate[0], (int)midstate[1], (int)midstate[4], (int)midstate[5]);
        __m128i mid1_v = _mm_set_epi32((int)midstate[2], (int)midstate[3], (int)midstate[6], (int)midstate[7]);
        __m128i out0_0 = _mm_add_epi32(s0_0, mid0_v); __m128i out1_0 = _mm_add_epi32(s1_0, mid1_v);
        __m128i out0_1 = _mm_add_epi32(s0_1, mid0_v); __m128i out1_1 = _mm_add_epi32(s1_1, mid1_v);

        /* Hash 2 in-register transition */
        m0_0 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_0), _mm_castsi128_ps(out1_0), _MM_SHUFFLE(2, 3, 2, 3)));
        m1_0 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_0), _mm_castsi128_ps(out1_0), _MM_SHUFFLE(0, 1, 0, 1)));
        m2_0 = _mm_set_epi32(0, 0, 0, (int)0x80000000U);
        m3_0 = _mm_set_epi32(0x00000100, 0, 0, 0);

        m0_1 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_1), _mm_castsi128_ps(out1_1), _MM_SHUFFLE(2, 3, 2, 3)));
        m1_1 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_1), _mm_castsi128_ps(out1_1), _MM_SHUFFLE(0, 1, 0, 1)));
        m2_1 = m2_0;
        m3_1 = m3_0;

        __m128i init0 = _mm_load_si128((const __m128i*)&H256_INIT_WORDS[0]);
        __m128i init1 = _mm_load_si128((const __m128i*)&H256_INIT_WORDS[4]);
        s0_0 = init0; s1_0 = init1;
        s0_1 = init0; s1_1 = init1;

        SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, _mm_load_si128((const __m128i*)&K256[0]));
        SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, _mm_load_si128((const __m128i*)&K256[4]));
        SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m2_0, m2_1, _mm_load_si128((const __m128i*)&K256[8]));
        SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m3_0, m3_1, _mm_load_si128((const __m128i*)&K256[12]));

        SHANI_MSG_STEP(m0_0, m1_0, m2_0, m3_0); SHANI_MSG_STEP(m0_1, m1_1, m2_1, m3_1);
        SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, _mm_load_si128((const __m128i*)&K256[16]));
        SHANI_MSG_STEP(m1_0, m2_0, m3_0, m0_0); SHANI_MSG_STEP(m1_1, m2_1, m3_1, m0_1);
        SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, _mm_load_si128((const __m128i*)&K256[20]));
        SHANI_MSG_STEP(m2_0, m3_0, m0_0, m1_0); SHANI_MSG_STEP(m2_1, m3_1, m0_1, m1_1);
        SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m2_0, m2_1, _mm_load_si128((const __m128i*)&K256[24]));
        SHANI_MSG_STEP(m3_0, m0_0, m1_0, m2_0); SHANI_MSG_STEP(m3_1, m0_1, m1_1, m2_1);
        SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m3_0, m3_1, _mm_load_si128((const __m128i*)&K256[28]));

        SHANI_MSG_STEP(m0_0, m1_0, m2_0, m3_0); SHANI_MSG_STEP(m0_1, m1_1, m2_1, m3_1);
        SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, _mm_load_si128((const __m128i*)&K256[32]));
        SHANI_MSG_STEP(m1_0, m2_0, m3_0, m0_0); SHANI_MSG_STEP(m1_1, m2_1, m3_1, m0_1);
        SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, _mm_load_si128((const __m128i*)&K256[36]));
        SHANI_MSG_STEP(m2_0, m3_0, m0_0, m1_0); SHANI_MSG_STEP(m2_1, m3_1, m0_1, m1_1);
        SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m2_0, m2_1, _mm_load_si128((const __m128i*)&K256[40]));
        SHANI_MSG_STEP(m3_0, m0_0, m1_0, m2_0); SHANI_MSG_STEP(m3_1, m0_1, m1_1, m2_1);
        SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m3_0, m3_1, _mm_load_si128((const __m128i*)&K256[44]));

        SHANI_MSG_STEP(m0_0, m1_0, m2_0, m3_0); SHANI_MSG_STEP(m0_1, m1_1, m2_1, m3_1);
        SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, _mm_load_si128((const __m128i*)&K256[48]));
        SHANI_MSG_STEP(m1_0, m2_0, m3_0, m0_0); SHANI_MSG_STEP(m1_1, m2_1, m3_1, m0_1);
        SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, _mm_load_si128((const __m128i*)&K256[52]));
        SHANI_MSG_STEP(m2_0, m3_0, m0_0, m1_0); SHANI_MSG_STEP(m2_1, m3_1, m0_1, m1_1);
        SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m2_0, m2_1, _mm_load_si128((const __m128i*)&K256[56]));
        SHANI_MSG_STEP(m3_0, m0_0, m1_0, m2_0); SHANI_MSG_STEP(m3_1, m0_1, m1_1, m2_1);
        SHANI_ROUNDS4_2WAY(s0_0, s1_0, s0_1, s1_1, m3_0, m3_1, _mm_load_si128((const __m128i*)&K256[60]));

        if (out_digests) {
            __m128i f0_0 = _mm_add_epi32(s0_0, init0); __m128i f1_0 = _mm_add_epi32(s1_0, init1);
            __m128i f0_1 = _mm_add_epi32(s0_1, init0); __m128i f1_1 = _mm_add_epi32(s1_1, init1);
            _mm_storeu_si128((__m128i*)(out_digests + 32 * i), f0_0);
            _mm_storeu_si128((__m128i*)(out_digests + 32 * i + 16), f1_0);
            _mm_storeu_si128((__m128i*)(out_digests + 32 * (i + 1)), f0_1);
            _mm_storeu_si128((__m128i*)(out_digests + 32 * (i + 1) + 16), f1_1);
        }
    }
}
