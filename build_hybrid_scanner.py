import re

with open("sha256_scanner.c.bak", "r", encoding="utf-8") as f:
    code = f.read()

# 1. Prepare E-Core 2-way spill-free scanner code
ecore_code = '''
/* ========================================================================= */
/* E-Core Spill-Free 2-Way Register-Pipelined SHA-NI Scanner                 */
/* ========================================================================= */

#define SHANI_R2(s0_0, s1_0, s0_1, s1_1, m0, m1, k) do { \\
    __m128i _kv = _mm_loadu_si128((const __m128i*)&K256[k]); \\
    __m128i _k0 = _mm_add_epi32((m0), _kv); \\
    __m128i _k1 = _mm_add_epi32((m1), _kv); \\
    (s1_0) = _mm_sha256rnds2_epu32((s1_0), (s0_0), _k0); \\
    (s1_1) = _mm_sha256rnds2_epu32((s1_1), (s0_1), _k1); \\
    (s0_0) = _mm_sha256rnds2_epu32((s0_0), (s1_0), _mm_shuffle_epi32(_k0, 0x0e)); \\
    (s0_1) = _mm_sha256rnds2_epu32((s0_1), (s1_1), _mm_shuffle_epi32(_k1, 0x0e)); \\
} while(0)

#define SHANI_M2(m0_0, m1_0, m2_0, m3_0, m0_1, m1_1, m2_1, m3_1) do { \\
    __m128i _t0 = _mm_sha256msg1_epu32((m0_0), (m1_0)); \\
    _t0 = _mm_add_epi32(_t0, _mm_alignr_epi8((m3_0), (m2_0), 4)); \\
    (m0_0) = _mm_sha256msg2_epu32(_t0, (m3_0)); \\
    __m128i _t1 = _mm_sha256msg1_epu32((m0_1), (m1_1)); \\
    _t1 = _mm_add_epi32(_t1, _mm_alignr_epi8((m3_1), (m2_1), 4)); \\
    (m0_1) = _mm_sha256msg2_epu32(_t1, (m3_1)); \\
} while(0)

static uint32_t shani_ecore_scan_range(const uint8_t header[80], const uint8_t target[32],
                                       uint32_t start_nonce, uint32_t count,
                                       uint32_t *hits, uint32_t max_hits) {
    uint32_t midstate[8];
    base_compute_midstate(header, midstate);

    uint32_t W0 = ((uint32_t)header[64] << 24) | ((uint32_t)header[65] << 16) |
                  ((uint32_t)header[66] << 8)  | ((uint32_t)header[67]);
    uint32_t W1 = ((uint32_t)header[68] << 24) | ((uint32_t)header[69] << 16) |
                  ((uint32_t)header[70] << 8)  | ((uint32_t)header[71]);
    uint32_t W2 = ((uint32_t)header[72] << 24) | ((uint32_t)header[73] << 16) |
                  ((uint32_t)header[74] << 8)  | ((uint32_t)header[75]);

    int j = get_target_leading_zero_bytes(target);
    uint32_t filter_mask = get_filter_mask(j);
    uint32_t filter_target = get_filter_target(filter_mask);
    uint32_t hit_count = 0;

    __m128i mid0 = _mm_set_epi32((int)midstate[0], (int)midstate[1], (int)midstate[4], (int)midstate[5]);
    __m128i mid1 = _mm_set_epi32((int)midstate[2], (int)midstate[3], (int)midstate[6], (int)midstate[7]);
    __m128i c_pad_h1_1 = _mm_set_epi32(0, 0, 0, (int)0x80000000U);
    __m128i c_pad_h1_3 = _mm_set_epi32(0x00000280, 0, 0, 0);
    __m128i c_pad_h2_2 = _mm_set_epi32(0, 0, 0, (int)0x80000000U);
    __m128i c_pad_h2_3 = _mm_set_epi32(0x00000100, 0, 0, 0);
    __m128i init0 = _mm_set_epi32((int)H256_INIT[0], (int)H256_INIT[1], (int)H256_INIT[4], (int)H256_INIT[5]);
    __m128i init1 = _mm_set_epi32((int)H256_INIT[2], (int)H256_INIT[3], (int)H256_INIT[6], (int)H256_INIT[7]);

    uint32_t i = 0;
    uint32_t count4 = count >= 4 ? count - 3 : 0;

    if (j > 0) {
        for (; i < count4; i += 4) {
            /* Pair A: nonces n0, n1 (scoped lifetime: max 12 XMM registers) */
            {
                uint32_t n0 = start_nonce + i;
                uint32_t n1 = start_nonce + i + 1;
                __m128i m0_0 = _mm_set_epi32((int)bswap32(n0), (int)W2, (int)W1, (int)W0);
                __m128i m1_0 = c_pad_h1_1, m2_0 = _mm_setzero_si128(), m3_0 = c_pad_h1_3;
                __m128i m0_1 = _mm_set_epi32((int)bswap32(n1), (int)W2, (int)W1, (int)W0);
                __m128i m1_1 = c_pad_h1_1, m2_1 = _mm_setzero_si128(), m3_1 = c_pad_h1_3;
                __m128i s0_0 = mid0, s1_0 = mid1;
                __m128i s0_1 = mid0, s1_1 = mid1;

                SHANI_R2(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, 0);
                SHANI_R2(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, 4);
                SHANI_R2(s0_0, s1_0, s0_1, s1_1, m2_0, m2_1, 8);
                SHANI_R2(s0_0, s1_0, s0_1, s1_1, m3_0, m3_1, 12);

                SHANI_M2(m0_0, m1_0, m2_0, m3_0, m0_1, m1_1, m2_1, m3_1); SHANI_R2(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, 16);
                SHANI_M2(m1_0, m2_0, m3_0, m0_0, m1_1, m2_1, m3_1, m0_1); SHANI_R2(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, 20);
                SHANI_M2(m2_0, m3_0, m0_0, m1_0, m2_1, m3_1, m0_1, m1_1); SHANI_R2(s0_0, s1_0, s0_1, s1_1, m2_0, m2_1, 24);
                SHANI_M2(m3_0, m0_0, m1_0, m2_0, m3_1, m0_1, m1_1, m2_1); SHANI_R2(s0_0, s1_0, s0_1, s1_1, m3_0, m3_1, 28);

                SHANI_M2(m0_0, m1_0, m2_0, m3_0, m0_1, m1_1, m2_1, m3_1); SHANI_R2(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, 32);
                SHANI_M2(m1_0, m2_0, m3_0, m0_0, m1_1, m2_1, m3_1, m0_1); SHANI_R2(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, 36);
                SHANI_M2(m2_0, m3_0, m0_0, m1_0, m2_1, m3_1, m0_1, m1_1); SHANI_R2(s0_0, s1_0, s0_1, s1_1, m2_0, m2_1, 40);
                SHANI_M2(m3_0, m0_0, m1_0, m2_0, m3_1, m0_1, m1_1, m2_1); SHANI_R2(s0_0, s1_0, s0_1, s1_1, m3_0, m3_1, 44);

                SHANI_M2(m0_0, m1_0, m2_0, m3_0, m0_1, m1_1, m2_1, m3_1); SHANI_R2(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, 48);
                SHANI_M2(m1_0, m2_0, m3_0, m0_0, m1_1, m2_1, m3_1, m0_1); SHANI_R2(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, 52);
                SHANI_M2(m2_0, m3_0, m0_0, m1_0, m2_1, m3_1, m0_1, m1_1); SHANI_R2(s0_0, s1_0, s0_1, s1_1, m2_0, m2_1, 56);
                SHANI_M2(m3_0, m0_0, m1_0, m2_0, m3_1, m0_1, m1_1, m2_1); SHANI_R2(s0_0, s1_0, s0_1, s1_1, m3_0, m3_1, 60);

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

                SHANI_R2(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, 0);
                SHANI_R2(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, 4);
                SHANI_R2(s0_0, s1_0, s0_1, s1_1, m2_0, m2_1, 8);
                SHANI_R2(s0_0, s1_0, s0_1, s1_1, m3_0, m3_1, 12);

                SHANI_M2(m0_0, m1_0, m2_0, m3_0, m0_1, m1_1, m2_1, m3_1); SHANI_R2(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, 16);
                SHANI_M2(m1_0, m2_0, m3_0, m0_0, m1_1, m2_1, m3_1, m0_1); SHANI_R2(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, 20);
                SHANI_M2(m2_0, m3_0, m0_0, m1_0, m2_1, m3_1, m0_1, m1_1); SHANI_R2(s0_0, s1_0, s0_1, s1_1, m2_0, m2_1, 24);
                SHANI_M2(m3_0, m0_0, m1_0, m2_0, m3_1, m0_1, m1_1, m2_1); SHANI_R2(s0_0, s1_0, s0_1, s1_1, m3_0, m3_1, 28);

                SHANI_M2(m0_0, m1_0, m2_0, m3_0, m0_1, m1_1, m2_1, m3_1); SHANI_R2(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, 32);
                SHANI_M2(m1_0, m2_0, m3_0, m0_0, m1_1, m2_1, m3_1, m0_1); SHANI_R2(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, 36);
                SHANI_M2(m2_0, m3_0, m0_0, m1_0, m2_1, m3_1, m0_1, m1_1); SHANI_R2(s0_0, s1_0, s0_1, s1_1, m2_0, m2_1, 40);
                SHANI_M2(m3_0, m0_0, m1_0, m2_0, m3_1, m0_1, m1_1, m2_1); SHANI_R2(s0_0, s1_0, s0_1, s1_1, m3_0, m3_1, 44);

                SHANI_M2(m0_0, m1_0, m2_0, m3_0, m0_1, m1_1, m2_1, m3_1); SHANI_R2(s0_0, s1_0, s0_1, s1_1, m0_0, m0_1, 48);
                SHANI_M2(m1_0, m2_0, m3_0, m0_0, m1_1, m2_1, m3_1, m0_1); SHANI_R2(s0_0, s1_0, s0_1, s1_1, m1_0, m1_1, 52);
                SHANI_M2(m2_0, m3_0, m0_0, m1_0, m2_1, m3_1, m0_1, m1_1); SHANI_R2(s0_0, s1_0, s0_1, s1_1, m2_0, m2_1, 56);
                SHANI_M2(m3_0, m0_0, m1_0, m2_0, m3_1, m0_1, m1_1, m2_1);

                /* Hash #2: Rounds 60 and 61 (Round 61 Early Exit & H7 Filter) */
                __m128i kv60 = _mm_loadu_si128((const __m128i*)&K256[60]);
                __m128i k60_0 = _mm_add_epi32(m3_0, kv60);
                __m128i k60_1 = _mm_add_epi32(m3_1, kv60);
                s1_0 = _mm_sha256rnds2_epu32(s1_0, s0_0, k60_0);
                s1_1 = _mm_sha256rnds2_epu32(s1_1, s0_1, k60_1);

                uint32_t e61_0 = (uint32_t)_mm_cvtsi128_si32(s1_0);
                uint32_t e61_1 = (uint32_t)_mm_cvtsi128_si32(s1_1);

                if ((e61_0 & filter_mask) == filter_target) {
                    shani_check_candidate(header, target, n0, hits, max_hits, &hit_count);
                }
                if ((e61_1 & filter_mask) == filter_target) {
                    shani_check_candidate(header, target, n1, hits, max_hits, &hit_count);
                }
            }

            /* Pair B: nonces n2, n3 (reusing exact same 12 physical registers) */
            {
                uint32_t n2 = start_nonce + i + 2;
                uint32_t n3 = start_nonce + i + 3;
                __m128i m0_2 = _mm_set_epi32((int)bswap32(n2), (int)W2, (int)W1, (int)W0);
                __m128i m1_2 = c_pad_h1_1, m2_2 = _mm_setzero_si128(), m3_2 = c_pad_h1_3;
                __m128i m0_3 = _mm_set_epi32((int)bswap32(n3), (int)W2, (int)W1, (int)W0);
                __m128i m1_3 = c_pad_h1_1, m2_3 = _mm_setzero_si128(), m3_3 = c_pad_h1_3;
                __m128i s0_2 = mid0, s1_2 = mid1;
                __m128i s0_3 = mid0, s1_3 = mid1;

                SHANI_R2(s0_2, s1_2, s0_3, s1_3, m0_2, m0_3, 0);
                SHANI_R2(s0_2, s1_2, s0_3, s1_3, m1_2, m1_3, 4);
                SHANI_R2(s0_2, s1_2, s0_3, s1_3, m2_2, m2_3, 8);
                SHANI_R2(s0_2, s1_2, s0_3, s1_3, m3_2, m3_3, 12);

                SHANI_M2(m0_2, m1_2, m2_2, m3_2, m0_3, m1_3, m2_3, m3_3); SHANI_R2(s0_2, s1_2, s0_3, s1_3, m0_2, m0_3, 16);
                SHANI_M2(m1_2, m2_2, m3_2, m0_2, m1_3, m2_3, m3_3, m0_3); SHANI_R2(s0_2, s1_2, s0_3, s1_3, m1_2, m1_3, 20);
                SHANI_M2(m2_2, m3_2, m0_2, m1_2, m2_3, m3_3, m0_3, m1_3); SHANI_R2(s0_2, s1_2, s0_3, s1_3, m2_2, m2_3, 24);
                SHANI_M2(m3_2, m0_2, m1_2, m2_2, m3_3, m0_3, m1_3, m2_3); SHANI_R2(s0_2, s1_2, s0_3, s1_3, m3_2, m3_3, 28);

                SHANI_M2(m0_2, m1_2, m2_2, m3_2, m0_3, m1_3, m2_3, m3_3); SHANI_R2(s0_2, s1_2, s0_3, s1_3, m0_2, m0_3, 32);
                SHANI_M2(m1_2, m2_2, m3_2, m0_2, m1_3, m2_3, m3_3, m0_3); SHANI_R2(s0_2, s1_2, s0_3, s1_3, m1_2, m1_3, 36);
                SHANI_M2(m2_2, m3_2, m0_2, m1_2, m2_3, m3_3, m0_3, m1_3); SHANI_R2(s0_2, s1_2, s0_3, s1_3, m2_2, m2_3, 40);
                SHANI_M2(m3_2, m0_2, m1_2, m2_2, m3_3, m0_3, m1_3, m2_3); SHANI_R2(s0_2, s1_2, s0_3, s1_3, m3_2, m3_3, 44);

                SHANI_M2(m0_2, m1_2, m2_2, m3_2, m0_3, m1_3, m2_3, m3_3); SHANI_R2(s0_2, s1_2, s0_3, s1_3, m0_2, m0_3, 48);
                SHANI_M2(m1_2, m2_2, m3_2, m0_2, m1_3, m2_3, m3_3, m0_3); SHANI_R2(s0_2, s1_2, s0_3, s1_3, m1_2, m1_3, 52);
                SHANI_M2(m2_2, m3_2, m0_2, m1_2, m2_3, m3_3, m0_3, m1_3); SHANI_R2(s0_2, s1_2, s0_3, s1_3, m2_2, m2_3, 56);
                SHANI_M2(m3_2, m0_2, m1_2, m2_2, m3_3, m0_3, m1_3, m2_3);

                __m128i out0_2 = _mm_add_epi32(s0_2, mid0); __m128i out1_2 = _mm_add_epi32(s1_2, mid1);
                __m128i out0_3 = _mm_add_epi32(s0_3, mid0); __m128i out1_3 = _mm_add_epi32(s1_3, mid1);

                m0_2 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_2), _mm_castsi128_ps(out1_2), _MM_SHUFFLE(2, 3, 2, 3)));
                m1_2 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_2), _mm_castsi128_ps(out1_2), _MM_SHUFFLE(0, 1, 0, 1)));
                m2_2 = c_pad_h2_2; m3_2 = c_pad_h2_3;
                m0_3 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_3), _mm_castsi128_ps(out1_3), _MM_SHUFFLE(2, 3, 2, 3)));
                m1_3 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0_3), _mm_castsi128_ps(out1_3), _MM_SHUFFLE(0, 1, 0, 1)));
                m2_3 = c_pad_h2_2; m3_3 = c_pad_h2_3;

                s0_2 = init0; s1_2 = init1;
                s0_3 = init0; s1_3 = init1;

                SHANI_R2(s0_2, s1_2, s0_3, s1_3, m0_2, m0_3, 0);
                SHANI_R2(s0_2, s1_2, s0_3, s1_3, m1_2, m1_3, 4);
                SHANI_R2(s0_2, s1_2, s0_3, s1_3, m2_2, m2_3, 8);
                SHANI_R2(s0_2, s1_2, s0_3, s1_3, m3_2, m3_3, 12);

                SHANI_M2(m0_2, m1_2, m2_2, m3_2, m0_3, m1_3, m2_3, m3_3); SHANI_R2(s0_2, s1_2, s0_3, s1_3, m0_2, m0_3, 16);
                SHANI_M2(m1_2, m2_2, m3_2, m0_2, m1_3, m2_3, m3_3, m0_3); SHANI_R2(s0_2, s1_2, s0_3, s1_3, m1_2, m1_3, 20);
                SHANI_M2(m2_2, m3_2, m0_2, m1_2, m2_3, m3_3, m0_3, m1_3); SHANI_R2(s0_2, s1_2, s0_3, s1_3, m2_2, m2_3, 24);
                SHANI_M2(m3_2, m0_2, m1_2, m2_2, m3_3, m0_3, m1_3, m2_3); SHANI_R2(s0_2, s1_2, s0_3, s1_3, m3_2, m3_3, 28);

                SHANI_M2(m0_2, m1_2, m2_2, m3_2, m0_3, m1_3, m2_3, m3_3); SHANI_R2(s0_2, s1_2, s0_3, s1_3, m0_2, m0_3, 32);
                SHANI_M2(m1_2, m2_2, m3_2, m0_2, m1_3, m2_3, m3_3, m0_3); SHANI_R2(s0_2, s1_2, s0_3, s1_3, m1_2, m1_3, 36);
                SHANI_M2(m2_2, m3_2, m0_2, m1_2, m2_3, m3_3, m0_3, m1_3); SHANI_R2(s0_2, s1_2, s0_3, s1_3, m2_2, m2_3, 40);
                SHANI_M2(m3_2, m0_2, m1_2, m2_2, m3_3, m0_3, m1_3, m2_3); SHANI_R2(s0_2, s1_2, s0_3, s1_3, m3_2, m3_3, 44);

                SHANI_M2(m0_2, m1_2, m2_2, m3_2, m0_3, m1_3, m2_3, m3_3); SHANI_R2(s0_2, s1_2, s0_3, s1_3, m0_2, m0_3, 48);
                SHANI_M2(m1_2, m2_2, m3_2, m0_2, m1_3, m2_3, m3_3, m0_3); SHANI_R2(s0_2, s1_2, s0_3, s1_3, m1_2, m1_3, 52);
                SHANI_M2(m2_2, m3_2, m0_2, m1_2, m2_3, m3_3, m0_3, m1_3); SHANI_R2(s0_2, s1_2, s0_3, s1_3, m2_2, m2_3, 56);
                SHANI_M2(m3_2, m0_2, m1_2, m2_2, m3_3, m0_3, m1_3, m2_3);

                /* Hash #2: Rounds 60 and 61 (Round 61 Early Exit & H7 Filter) */
                __m128i kv60 = _mm_loadu_si128((const __m128i*)&K256[60]);
                __m128i k60_2 = _mm_add_epi32(m3_2, kv60);
                __m128i k60_3 = _mm_add_epi32(m3_3, kv60);
                s1_2 = _mm_sha256rnds2_epu32(s1_2, s0_2, k60_2);
                s1_3 = _mm_sha256rnds2_epu32(s1_3, s0_3, k60_3);

                uint32_t e61_2 = (uint32_t)_mm_cvtsi128_si32(s1_2);
                uint32_t e61_3 = (uint32_t)_mm_cvtsi128_si32(s1_3);

                if ((e61_2 & filter_mask) == filter_target) {
                    shani_check_candidate(header, target, n2, hits, max_hits, &hit_count);
                }
                if ((e61_3 & filter_mask) == filter_target) {
                    shani_check_candidate(header, target, n3, hits, max_hits, &hit_count);
                }
            }
        }
    } else {
        return shani_pre_scan_range(header, target, start_nonce, count, hits, max_hits);
    }

    if (i < count) {
        uint32_t rem_hits = scalar_scan_range(header, target, start_nonce + i, count - i,
                                              hits ? hits + hit_count : NULL,
                                              max_hits > hit_count ? max_hits - hit_count : 0);
        hit_count += rem_hits;
    }
    return hit_count;
}
'''

# Topology helpers
topo_code = '''
#if defined(_WIN32) || defined(_WIN64)
typedef struct {
    int logical_cpu_id;
    int physical_core_id;
    int efficiency_class; /* 1 = P-core (Golden Cove), 0 = E-core (Gracemont) */
    bool has_smt;
} cpu_core_info_t;

static cpu_core_info_t g_core_topology[64];
static int g_num_logical_cpus = 0;
static int g_num_physical_cores = 0;
static bool g_topology_queried = false;

static void init_cpu_topology(void) {
    if (g_topology_queried) return;
    g_topology_queried = true;
    for (int i = 0; i < 64; ++i) {
        g_core_topology[i].logical_cpu_id = i;
        g_core_topology[i].physical_core_id = i;
        g_core_topology[i].efficiency_class = (i < 8) ? 1 : 0;
        g_core_topology[i].has_smt = (i < 8);
    }

    DWORD length = 0;
    GetLogicalProcessorInformationEx(RelationProcessorCore, NULL, &length);
    if (GetLastError() != ERROR_INSUFFICIENT_BUFFER || length == 0) return;

    PSYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX buffer = (PSYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX)malloc(length);
    if (!buffer) return;

    if (!GetLogicalProcessorInformationEx(RelationProcessorCore, buffer, &length)) {
        free(buffer);
        return;
    }

    BYTE *ptr = (BYTE*)buffer;
    BYTE *end = ptr + length;
    int core_id = 0;
    int total_logical = 0;

    while (ptr < end) {
        PSYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX info = (PSYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX)ptr;
        if (info->Relationship == RelationProcessorCore) {
            BYTE eff = info->Processor.EfficiencyClass;
            BYTE flags = info->Processor.Flags;
            bool smt = (flags & 1) != 0;
            KAFFINITY mask = info->Processor.GroupMask[0].Mask;

            for (int bit = 0; bit < 64; ++bit) {
                if (mask & ((KAFFINITY)1 << bit)) {
                    if (bit < 64) {
                        g_core_topology[bit].logical_cpu_id = bit;
                        g_core_topology[bit].physical_core_id = core_id;
                        g_core_topology[bit].efficiency_class = (int)eff;
                        g_core_topology[bit].has_smt = smt;
                    }
                    total_logical++;
                }
            }
            core_id++;
        }
        ptr += info->Size;
    }
    g_num_physical_cores = core_id;
    g_num_logical_cpus = total_logical;
    free(buffer);
}

static inline int get_core_efficiency_class_by_mask(DWORD_PTR mask) {
    init_cpu_topology();
    for (int bit = 0; bit < 64; ++bit) {
        if (mask & ((DWORD_PTR)1 << bit)) {
            if (bit < 64 && g_core_topology[bit].efficiency_class >= 0) {
                return g_core_topology[bit].efficiency_class;
            }
            return (bit < 8) ? 1 : 0;
        }
    }
    return 1;
}

static inline int get_current_core_efficiency_class(void) {
    init_cpu_topology();
    DWORD cpu = GetCurrentProcessorNumber();
    if (cpu < 64 && g_core_topology[cpu].efficiency_class >= 0) {
        return g_core_topology[cpu].efficiency_class;
    }
    return 1;
}
#else
static inline void init_cpu_topology(void) {}
static inline int get_core_efficiency_class_by_mask(uint64_t mask) { (void)mask; return 1; }
static inline int get_current_core_efficiency_class(void) { return 1; }
#endif
'''

# Insert ecore_code and topo_code before typedef enum {
target_enum = 'typedef enum {'
assert target_enum in code, "typedef enum { not found"
code = code.replace(target_enum, ecore_code + '\n' + topo_code + '\n' + target_enum)

# Update scan_range for IMPL_SHANI to dispatch based on current core efficiency class
old_scan_shani = '''    } else if (impl == IMPL_SHANI) {
#if defined(__x86_64__) || defined(_M_X64) || defined(__i386__) || defined(_M_IX86)
        if (feat.has_shani) {
            hit_count = shani_scan_range(header, target, start_nonce, count, hits, max_hits);
        } else if (feat.has_avx2) {
            hit_count = avx2_scan_range(header, target, start_nonce, count, hits, max_hits);
        } else {
            hit_count = scalar_scan_range(header, target, start_nonce, count, hits, max_hits);
        }
#else
        hit_count = scalar_scan_range(header, target, start_nonce, count, hits, max_hits);
#endif
    }'''

new_scan_shani = '''    } else if (impl == IMPL_SHANI) {
#if defined(__x86_64__) || defined(_M_X64) || defined(__i386__) || defined(_M_IX86)
        if (feat.has_shani) {
            int eff = get_current_core_efficiency_class();
            if (eff == 0) {
                hit_count = shani_ecore_scan_range(header, target, start_nonce, count, hits, max_hits);
            } else {
                hit_count = shani_scan_range(header, target, start_nonce, count, hits, max_hits);
            }
        } else if (feat.has_avx2) {
            hit_count = avx2_scan_range(header, target, start_nonce, count, hits, max_hits);
        } else {
            hit_count = scalar_scan_range(header, target, start_nonce, count, hits, max_hits);
        }
#else
        hit_count = scalar_scan_range(header, target, start_nonce, count, hits, max_hits);
#endif
    }'''

assert old_scan_shani in code, "old_scan_shani not found"
code = code.replace(old_scan_shani, new_scan_shani)

# Update worker_args_t to include efficiency_class
old_worker_args = '''typedef struct {
    dynamic_dispatch_t *disp;
    int worker_id;
    DWORD_PTR affinity_mask;
    uint32_t *hits;'''

new_worker_args = '''typedef struct {
    dynamic_dispatch_t *disp;
    int worker_id;
    DWORD_PTR affinity_mask;
    int efficiency_class;
    uint32_t *hits;'''

assert old_worker_args in code, "old_worker_args not found"
code = code.replace(old_worker_args, new_worker_args)

# Update dynamic_worker_func to dispatch based on thread efficiency class
old_worker_loop = '''        uint32_t chunk_hits = 0;
        uint32_t avail_hits = (args->max_hits > args->num_hits) ? (args->max_hits - args->num_hits) : 0;
        scan_range(disp->impl, disp->header, disp->target, chunk_start, chunk_count,
                   args->hits + args->num_hits, avail_hits, &chunk_hits);
        args->num_hits += chunk_hits;'''

new_worker_loop = '''        uint32_t chunk_hits = 0;
        uint32_t avail_hits = (args->max_hits > args->num_hits) ? (args->max_hits - args->num_hits) : 0;
        if (disp->impl == IMPL_SHANI) {
#if defined(__x86_64__) || defined(_M_X64)
            if (args->efficiency_class == 0) {
                chunk_hits = shani_ecore_scan_range(disp->header, disp->target, chunk_start, chunk_count,
                                                    args->hits + args->num_hits, avail_hits);
            } else {
                chunk_hits = shani_scan_range(disp->header, disp->target, chunk_start, chunk_count,
                                              args->hits + args->num_hits, avail_hits);
            }
#else
            chunk_hits = scalar_scan_range(disp->header, disp->target, chunk_start, chunk_count,
                                           args->hits + args->num_hits, avail_hits);
#endif
        } else {
            scan_range(disp->impl, disp->header, disp->target, chunk_start, chunk_count,
                       args->hits + args->num_hits, avail_hits, &chunk_hits);
        }
        args->num_hits += chunk_hits;'''

assert old_worker_loop in code, "old_worker_loop not found"
code = code.replace(old_worker_loop, new_worker_loop)

# Update multithreaded_scan args initialization
old_arg_init = '''        args[i].disp = &disp;
        args[i].worker_id = i;
        args[i].affinity_mask = get_thread_affinity_mask(i, num_threads);'''

new_arg_init = '''        args[i].disp = &disp;
        args[i].worker_id = i;
        args[i].affinity_mask = get_thread_affinity_mask(i, num_threads);
        args[i].efficiency_class = get_core_efficiency_class_by_mask(args[i].affinity_mask);'''

assert old_arg_init in code, "old_arg_init not found"
code = code.replace(old_arg_init, new_arg_init)

# In query_cpu_topology_ex, don't duplicate typedef or static vars, just print
old_topology_func = '''#if defined(_WIN32) || defined(_WIN64)
typedef struct {
    int logical_cpu_id;
    int physical_core_id;
    int efficiency_class; /* 1 = P-core (Golden Cove), 0 = E-core (Gracemont) */
    bool has_smt;
} cpu_core_info_t;

static cpu_core_info_t g_core_topology[64];
static int g_num_logical_cpus = 0;
static int g_num_physical_cores = 0;
static bool g_topology_queried = false;

static void query_cpu_topology_ex(void) {
    if (g_topology_queried) return;
    g_topology_queried = true;
    for (int i = 0; i < 64; ++i) {
        g_core_topology[i].logical_cpu_id = i;
        g_core_topology[i].physical_core_id = i;
        g_core_topology[i].efficiency_class = -1;
        g_core_topology[i].has_smt = false;
    }'''

new_topology_func = '''#if defined(_WIN32) || defined(_WIN64)
static void query_cpu_topology_ex(void) {
    init_cpu_topology();'''

assert old_topology_func in code, "old_topology_func not found"
code = code.replace(old_topology_func, new_topology_func)

# Call init_cpu_topology at the start of main
old_main_start = '''int main(int argc, char **argv) {
    if (argc < 2) {'''

new_main_start = '''int main(int argc, char **argv) {
    init_cpu_topology();
    if (argc < 2) {'''

assert old_main_start in code, "old_main_start not found"
code = code.replace(old_main_start, new_main_start)

with open("sha256_scanner.c", "w", encoding="utf-8") as f:
    f.write(code)

print("Successfully applied hybrid per-thread dispatch to sha256_scanner.c!")
