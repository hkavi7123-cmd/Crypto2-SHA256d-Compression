with open("sha256_scanner.c", "r", encoding="utf-8") as f:
    content = f.read()

# Define the new shani_early_scan_range and shani_scan_range
shani_early_code = '''static uint32_t shani_early_scan_range(const uint8_t header[80], const uint8_t target[32],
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

            /* Hash 1: Rounds 0..15 */
            SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m0_0, m0_1, m0_2, m0_3, 0);
            SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m1_0, m1_1, m1_2, m1_3, 4);
            SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m2_0, m2_1, m2_2, m2_3, 8);
            SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m3_0, m3_1, m3_2, m3_3, 12);

            /* Hash 1: Rounds 16..63 */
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

            /* Hash #2 schedule */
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

            /* Hash #2: Rounds 0..15 */
            SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m0_0, m0_1, m0_2, m0_3, 0);
            SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m1_0, m1_1, m1_2, m1_3, 4);
            SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m2_0, m2_1, m2_2, m2_3, 8);
            SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m3_0, m3_1, m3_2, m3_3, 12);

            /* Hash #2: Rounds 16..59 */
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

            /* Hash #2: Rounds 60 and 61 */
            __m128i kv60 = _mm_loadu_si128((const __m128i*)&K256[60]);
            __m128i k60_0 = _mm_add_epi32(m3_0, kv60);
            __m128i k60_1 = _mm_add_epi32(m3_1, kv60);
            __m128i k60_2 = _mm_add_epi32(m3_2, kv60);
            __m128i k60_3 = _mm_add_epi32(m3_3, kv60);
            s1_0 = _mm_sha256rnds2_epu32(s1_0, s0_0, k60_0);
            s1_1 = _mm_sha256rnds2_epu32(s1_1, s0_1, k60_1);
            s1_2 = _mm_sha256rnds2_epu32(s1_2, s0_2, k60_2);
            s1_3 = _mm_sha256rnds2_epu32(s1_3, s0_3, k60_3);

            uint32_t e61_0 = (uint32_t)_mm_cvtsi128_si32(s1_0);
            uint32_t e61_1 = (uint32_t)_mm_cvtsi128_si32(s1_1);
            uint32_t e61_2 = (uint32_t)_mm_cvtsi128_si32(s1_2);
            uint32_t e61_3 = (uint32_t)_mm_cvtsi128_si32(s1_3);

            if ((e61_0 & filter_mask) == filter_target) {
                shani_check_candidate(header, target, n0, hits, max_hits, &hit_count);
            }
            if ((e61_1 & filter_mask) == filter_target) {
                shani_check_candidate(header, target, n1, hits, max_hits, &hit_count);
            }
            if ((e61_2 & filter_mask) == filter_target) {
                shani_check_candidate(header, target, n2, hits, max_hits, &hit_count);
            }
            if ((e61_3 & filter_mask) == filter_target) {
                shani_check_candidate(header, target, n3, hits, max_hits, &hit_count);
            }
        }
    } else {
        return shani_full_scan_range(header, target, start_nonce, count, hits, max_hits);
    }

    if (i < count) {
        uint32_t rem_hits = scalar_scan_range(header, target, start_nonce + i, count - i,
                                              hits ? hits + hit_count : NULL,
                                              max_hits > hit_count ? max_hits - hit_count : 0);
        hit_count += rem_hits;
    }
    return hit_count;
}'''

shani_code = '''static uint32_t shani_scan_range(const uint8_t header[80], const uint8_t target[32],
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

    /* Precompute rounds 0-1 (nonce-independent) */
    __m128i m0_const = _mm_set_epi32(0, 0, (int)W1, (int)W0);
    __m128i kv0 = _mm_loadu_si128((const __m128i*)&K256[0]);
    __m128i pre_s1 = _mm_sha256rnds2_epu32(mid1, mid0, _mm_add_epi32(m0_const, kv0));

    uint32_t i = 0;
    uint32_t count4 = count >= 4 ? count - 3 : 0;

    if (j > 0) {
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

            /* Rounds 0-1 skipped! Start rounds 2-3 with pre_s1 */
            __m128i k0_0 = _mm_add_epi32(m0_0, kv0);
            __m128i k0_1 = _mm_add_epi32(m0_1, kv0);
            __m128i k0_2 = _mm_add_epi32(m0_2, kv0);
            __m128i k0_3 = _mm_add_epi32(m0_3, kv0);

            __m128i s1_0 = pre_s1;
            __m128i s1_1 = pre_s1;
            __m128i s1_2 = pre_s1;
            __m128i s1_3 = pre_s1;

            __m128i s0_0 = _mm_sha256rnds2_epu32(mid0, pre_s1, _mm_shuffle_epi32(k0_0, 0x0e));
            __m128i s0_1 = _mm_sha256rnds2_epu32(mid0, pre_s1, _mm_shuffle_epi32(k0_1, 0x0e));
            __m128i s0_2 = _mm_sha256rnds2_epu32(mid0, pre_s1, _mm_shuffle_epi32(k0_2, 0x0e));
            __m128i s0_3 = _mm_sha256rnds2_epu32(mid0, pre_s1, _mm_shuffle_epi32(k0_3, 0x0e));

            /* Hash 1: Rounds 4..15 */
            SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m1_0, m1_1, m1_2, m1_3, 4);
            SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m2_0, m2_1, m2_2, m2_3, 8);
            SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m3_0, m3_1, m3_2, m3_3, 12);

            /* Hash 1: Rounds 16..63 */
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

            /* Hash #2 schedule */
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

            /* Hash #2: Rounds 0..15 */
            SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m0_0, m0_1, m0_2, m0_3, 0);
            SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m1_0, m1_1, m1_2, m1_3, 4);
            SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m2_0, m2_1, m2_2, m2_3, 8);
            SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m3_0, m3_1, m3_2, m3_3, 12);

            /* Hash #2: Rounds 16..59 */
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

            /* Hash #2: Rounds 60 and 61 */
            __m128i kv60 = _mm_loadu_si128((const __m128i*)&K256[60]);
            __m128i k60_0 = _mm_add_epi32(m3_0, kv60);
            __m128i k60_1 = _mm_add_epi32(m3_1, kv60);
            __m128i k60_2 = _mm_add_epi32(m3_2, kv60);
            __m128i k60_3 = _mm_add_epi32(m3_3, kv60);
            s1_0 = _mm_sha256rnds2_epu32(s1_0, s0_0, k60_0);
            s1_1 = _mm_sha256rnds2_epu32(s1_1, s0_1, k60_1);
            s1_2 = _mm_sha256rnds2_epu32(s1_2, s0_2, k60_2);
            s1_3 = _mm_sha256rnds2_epu32(s1_3, s0_3, k60_3);

            uint32_t e61_0 = (uint32_t)_mm_cvtsi128_si32(s1_0);
            uint32_t e61_1 = (uint32_t)_mm_cvtsi128_si32(s1_1);
            uint32_t e61_2 = (uint32_t)_mm_cvtsi128_si32(s1_2);
            uint32_t e61_3 = (uint32_t)_mm_cvtsi128_si32(s1_3);

            if ((e61_0 & filter_mask) == filter_target) {
                shani_check_candidate(header, target, n0, hits, max_hits, &hit_count);
            }
            if ((e61_1 & filter_mask) == filter_target) {
                shani_check_candidate(header, target, n1, hits, max_hits, &hit_count);
            }
            if ((e61_2 & filter_mask) == filter_target) {
                shani_check_candidate(header, target, n2, hits, max_hits, &hit_count);
            }
            if ((e61_3 & filter_mask) == filter_target) {
                shani_check_candidate(header, target, n3, hits, max_hits, &hit_count);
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
}'''

# Replace from static uint32_t shani_early_scan_range to end of shani_scan_range
idx_start = content.find("static uint32_t shani_early_scan_range")
idx_end = content.find("#endif /* x86_64 */")
if idx_start == -1 or idx_end == -1:
    print(f"Error finding markers: {idx_start}, {idx_end}")
else:
    new_text = shani_early_code + "\n\n" + shani_code + "\n\n"
    new_content = content[:idx_start] + new_text + content[idx_end:]
    with open("sha256_scanner.c", "w", encoding="utf-8") as f:
        f.write(new_content)
    print("Successfully replaced shani_early_scan_range and shani_scan_range!")
