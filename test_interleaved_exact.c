#define _CRT_SECURE_NO_WARNINGS 1
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <windows.h>
#include <immintrin.h>

extern const uint32_t K256[64];

static const uint32_t K256_LOCAL[64] = {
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

// 1-way standard
static void sha256_block_shani_standard(const uint32_t state_in[8], const uint32_t data[16], uint32_t state_out[8]) {
    __m128i s0 = _mm_set_epi32((int)state_in[0], (int)state_in[1], (int)state_in[4], (int)state_in[5]);
    __m128i s1 = _mm_set_epi32((int)state_in[2], (int)state_in[3], (int)state_in[6], (int)state_in[7]);
    __m128i init0 = s0, init1 = s1;

    __m128i m0 = _mm_set_epi32((int)bswap32(data[3]), (int)bswap32(data[2]), (int)bswap32(data[1]), (int)bswap32(data[0]));
    __m128i m1 = _mm_set_epi32((int)bswap32(data[7]), (int)bswap32(data[6]), (int)bswap32(data[5]), (int)bswap32(data[4]));
    __m128i m2 = _mm_set_epi32((int)bswap32(data[11]), (int)bswap32(data[10]), (int)bswap32(data[9]), (int)bswap32(data[8]));
    __m128i m3 = _mm_set_epi32((int)bswap32(data[15]), (int)bswap32(data[14]), (int)bswap32(data[13]), (int)bswap32(data[12]));

    #define R4(s0, s1, m, k) do { \
        __m128i _k = _mm_add_epi32((m), _mm_loadu_si128((const __m128i*)&K256_LOCAL[k])); \
        (s1) = _mm_sha256rnds2_epu32((s1), (s0), _k); \
        (s0) = _mm_sha256rnds2_epu32((s0), (s1), _mm_shuffle_epi32(_k, 0x0e)); \
    } while(0)

    #define MS(m0, m1, m2, m3) do { \
        __m128i _t = _mm_sha256msg1_epu32((m0), (m1)); \
        _t = _mm_add_epi32(_t, _mm_alignr_epi8((m3), (m2), 4)); \
        (m0) = _mm_sha256msg2_epu32(_t, (m3)); \
    } while(0)

    R4(s0, s1, m0, 0); R4(s0, s1, m1, 4); R4(s0, s1, m2, 8); R4(s0, s1, m3, 12);
    MS(m0, m1, m2, m3); R4(s0, s1, m0, 16);
    MS(m1, m2, m3, m0); R4(s0, s1, m1, 20);
    MS(m2, m3, m0, m1); R4(s0, s1, m2, 24);
    MS(m3, m0, m1, m2); R4(s0, s1, m3, 28);
    MS(m0, m1, m2, m3); R4(s0, s1, m0, 32);
    MS(m1, m2, m3, m0); R4(s0, s1, m1, 36);
    MS(m2, m3, m0, m1); R4(s0, s1, m2, 40);
    MS(m3, m0, m1, m2); R4(s0, s1, m3, 44);
    MS(m0, m1, m2, m3); R4(s0, s1, m0, 48);
    MS(m1, m2, m3, m0); R4(s0, s1, m1, 52);
    MS(m2, m3, m0, m1); R4(s0, s1, m2, 56);
    MS(m3, m0, m1, m2); R4(s0, s1, m3, 60);

    __m128i out0 = _mm_add_epi32(s0, init0);
    __m128i out1 = _mm_add_epi32(s1, init1);

    // unpack into state_out: a, b, c, d, e, f, g, h
    state_out[0] = (uint32_t)_mm_extract_epi32(out0, 3);
    state_out[1] = (uint32_t)_mm_extract_epi32(out0, 2);
    state_out[2] = (uint32_t)_mm_extract_epi32(out1, 3);
    state_out[3] = (uint32_t)_mm_extract_epi32(out1, 2);
    state_out[4] = (uint32_t)_mm_extract_epi32(out0, 1);
    state_out[5] = (uint32_t)_mm_extract_epi32(out0, 0);
    state_out[6] = (uint32_t)_mm_extract_epi32(out1, 1);
    state_out[7] = (uint32_t)_mm_extract_epi32(out1, 0);
}

// 1-way interleaved / decoupled
static void sha256_block_shani_pipelined(const uint32_t state_in[8], const uint32_t data[16], uint32_t state_out[8]) {
    __m128i s0 = _mm_set_epi32((int)state_in[0], (int)state_in[1], (int)state_in[4], (int)state_in[5]);
    __m128i s1 = _mm_set_epi32((int)state_in[2], (int)state_in[3], (int)state_in[6], (int)state_in[7]);
    __m128i init0 = s0, init1 = s1;

    __m128i m0 = _mm_set_epi32((int)bswap32(data[3]), (int)bswap32(data[2]), (int)bswap32(data[1]), (int)bswap32(data[0]));
    __m128i m1 = _mm_set_epi32((int)bswap32(data[7]), (int)bswap32(data[6]), (int)bswap32(data[5]), (int)bswap32(data[4]));
    __m128i m2 = _mm_set_epi32((int)bswap32(data[11]), (int)bswap32(data[10]), (int)bswap32(data[9]), (int)bswap32(data[8]));
    __m128i m3 = _mm_set_epi32((int)bswap32(data[15]), (int)bswap32(data[14]), (int)bswap32(data[13]), (int)bswap32(data[12]));

    // Pre-add K0
    __m128i k = _mm_add_epi32(m0, _mm_loadu_si128((const __m128i*)&K256_LOCAL[0]));
    __m128i k_shuf = _mm_shuffle_epi32(k, 0x0e);

    // Rounds 0-3
    s1 = _mm_sha256rnds2_epu32(s1, s0, k);
    __m128i k_next = _mm_add_epi32(m1, _mm_loadu_si128((const __m128i*)&K256_LOCAL[4]));
    __m128i k_next_shuf = _mm_shuffle_epi32(k_next, 0x0e);
    s0 = _mm_sha256rnds2_epu32(s0, s1, k_shuf);

    // Rounds 4-7
    s1 = _mm_sha256rnds2_epu32(s1, s0, k_next);
    k = _mm_add_epi32(m2, _mm_loadu_si128((const __m128i*)&K256_LOCAL[8]));
    k_shuf = _mm_shuffle_epi32(k, 0x0e);
    s0 = _mm_sha256rnds2_epu32(s0, s1, k_next_shuf);

    // Rounds 8-11
    s1 = _mm_sha256rnds2_epu32(s1, s0, k);
    k_next = _mm_add_epi32(m3, _mm_loadu_si128((const __m128i*)&K256_LOCAL[12]));
    k_next_shuf = _mm_shuffle_epi32(k_next, 0x0e);
    s0 = _mm_sha256rnds2_epu32(s0, s1, k_shuf);

    // Rounds 12-15 with msg expansion for m0
    s1 = _mm_sha256rnds2_epu32(s1, s0, k_next);
    __m128i t = _mm_sha256msg1_epu32(m0, m1);
    t = _mm_add_epi32(t, _mm_alignr_epi8(m3, m2, 4));
    m0 = _mm_sha256msg2_epu32(t, m3);
    k = _mm_add_epi32(m0, _mm_loadu_si128((const __m128i*)&K256_LOCAL[16]));
    k_shuf = _mm_shuffle_epi32(k, 0x0e);
    s0 = _mm_sha256rnds2_epu32(s0, s1, k_next_shuf);

    // Macro for pipelined round + next message expansion
    #define ROUND_PIPE(m_curr, m_next, m_prev, m_prev2, k_curr_idx, k_next_idx) do { \
        s1 = _mm_sha256rnds2_epu32(s1, s0, k); \
        __m128i _t = _mm_sha256msg1_epu32(m_next, m_prev); \
        _t = _mm_add_epi32(_t, _mm_alignr_epi8(m_curr, m_prev2, 4)); \
        (m_next) = _mm_sha256msg2_epu32(_t, m_curr); \
        k_next = _mm_add_epi32(m_next, _mm_loadu_si128((const __m128i*)&K256_LOCAL[k_next_idx])); \
        k_next_shuf = _mm_shuffle_epi32(k_next, 0x0e); \
        s0 = _mm_sha256rnds2_epu32(s0, s1, k_shuf); \
    } while(0)

    #define ROUND_PIPE2(m_curr, m_next, m_prev, m_prev2, k_curr_idx, k_next_idx) do { \
        s1 = _mm_sha256rnds2_epu32(s1, s0, k_next); \
        __m128i _t = _mm_sha256msg1_epu32(m_next, m_prev); \
        _t = _mm_add_epi32(_t, _mm_alignr_epi8(m_curr, m_prev2, 4)); \
        (m_next) = _mm_sha256msg2_epu32(_t, m_curr); \
        k = _mm_add_epi32(m_next, _mm_loadu_si128((const __m128i*)&K256_LOCAL[k_next_idx])); \
        k_shuf = _mm_shuffle_epi32(k, 0x0e); \
        s0 = _mm_sha256rnds2_epu32(s0, s1, k_next_shuf); \
    } while(0)

    ROUND_PIPE(m0, m1, m2, m3, 16, 20);   // R16-19, prep m1 for R20
    ROUND_PIPE2(m1, m2, m3, m0, 20, 24);  // R20-23, prep m2 for R24
    ROUND_PIPE(m2, m3, m0, m1, 24, 28);   // R24-27, prep m3 for R28
    ROUND_PIPE2(m3, m0, m1, m2, 28, 32);  // R28-31, prep m0 for R32

    ROUND_PIPE(m0, m1, m2, m3, 32, 36);   // R32-35, prep m1 for R36
    ROUND_PIPE2(m1, m2, m3, m0, 36, 40);  // R36-39, prep m2 for R40
    ROUND_PIPE(m2, m3, m0, m1, 40, 44);   // R40-43, prep m3 for R44
    ROUND_PIPE2(m3, m0, m1, m2, 44, 48);  // R44-47, prep m0 for R48

    ROUND_PIPE(m0, m1, m2, m3, 48, 52);   // R48-51, prep m1 for R52
    ROUND_PIPE2(m1, m2, m3, m0, 52, 56);  // R52-55, prep m2 for R56
    ROUND_PIPE(m2, m3, m0, m1, 56, 60);   // R56-59, prep m3 for R60

    // Rounds 60-63 (final message block, no next expansion)
    s1 = _mm_sha256rnds2_epu32(s1, s0, k_next);
    s0 = _mm_sha256rnds2_epu32(s0, s1, k_next_shuf);

    __m128i out0 = _mm_add_epi32(s0, init0);
    __m128i out1 = _mm_add_epi32(s1, init1);

    state_out[0] = (uint32_t)_mm_extract_epi32(out0, 3);
    state_out[1] = (uint32_t)_mm_extract_epi32(out0, 2);
    state_out[2] = (uint32_t)_mm_extract_epi32(out1, 3);
    state_out[3] = (uint32_t)_mm_extract_epi32(out1, 2);
    state_out[4] = (uint32_t)_mm_extract_epi32(out0, 1);
    state_out[5] = (uint32_t)_mm_extract_epi32(out0, 0);
    state_out[6] = (uint32_t)_mm_extract_epi32(out1, 1);
    state_out[7] = (uint32_t)_mm_extract_epi32(out1, 0);
}

int main() {
    uint32_t test_data[16];
    for (int i = 0; i < 16; ++i) test_data[i] = 0x12345678U ^ (uint32_t)(i * 0x9e3779b9U);

    uint32_t out_std[8] = {0};
    uint32_t out_pipe[8] = {0};

    sha256_block_shani_standard(H256_INIT, test_data, out_std);
    sha256_block_shani_pipelined(H256_INIT, test_data, out_pipe);

    bool match = true;
    for (int i = 0; i < 8; ++i) {
        if (out_std[i] != out_pipe[i]) {
            match = false;
            printf("Mismatch at word %d: std=%08x, pipe=%08x\n", i, out_std[i], out_pipe[i]);
        }
    }
    if (match) {
        printf("PASS: Standard and Pipelined SHA-NI outputs match bit-for-bit!\n");
    } else {
        printf("FAIL: Outputs differ!\n");
        return 1;
    }
    return 0;
}
