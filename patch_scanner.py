import re

with open('sha256_scanner.c', 'r', encoding='utf-8') as f:
    content = f.read()

# Verify ref_sha256d is present and untouched
assert 'static void ref_sha256d(const uint8_t header[80], uint8_t digest[32])' in content

# 1. Update avx2_scan_range with parameterized filter and add avx2_full_scan_range
avx2_scan_code = """static uint32_t avx2_full_scan_range(const uint8_t header[80], const uint8_t target[32],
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

    uint32_t hit_count = 0;

    const __m256i BSWAP_MASK = _mm256_setr_epi8(
        3, 2, 1, 0,  7, 6, 5, 4,  11, 10, 9, 8,  15, 14, 13, 12,
        3, 2, 1, 0,  7, 6, 5, 4,  11, 10, 9, 8,  15, 14, 13, 12
    );
    const __m256i v_step = _mm256_setr_epi32(0, 1, 2, 3, 4, 5, 6, 7);

    const __m256i pre_mid0 = _mm256_set1_epi32((int)midstate[0]);
    const __m256i pre_mid1 = _mm256_set1_epi32((int)midstate[1]);
    const __m256i pre_mid2 = _mm256_set1_epi32((int)midstate[2]);
    const __m256i pre_mid3 = _mm256_set1_epi32((int)midstate[3]);
    const __m256i pre_mid4 = _mm256_set1_epi32((int)midstate[4]);
    const __m256i pre_mid5 = _mm256_set1_epi32((int)midstate[5]);
    const __m256i pre_mid6 = _mm256_set1_epi32((int)midstate[6]);
    const __m256i pre_mid7 = _mm256_set1_epi32((int)midstate[7]);

    const __m256i v_W0 = _mm256_set1_epi32((int)W0);
    const __m256i v_W1 = _mm256_set1_epi32((int)W1);
    const __m256i v_W2 = _mm256_set1_epi32((int)W2);
    const __m256i v_W4 = _mm256_set1_epi32((int)0x80000000U);
    const __m256i v_W15 = _mm256_set1_epi32(0x00000280U);

    const __m256i v_init0 = _mm256_set1_epi32((int)H256_INIT[0]);
    const __m256i v_init1 = _mm256_set1_epi32((int)H256_INIT[1]);
    const __m256i v_init2 = _mm256_set1_epi32((int)H256_INIT[2]);
    const __m256i v_init3 = _mm256_set1_epi32((int)H256_INIT[3]);
    const __m256i v_init4 = _mm256_set1_epi32((int)H256_INIT[4]);
    const __m256i v_init5 = _mm256_set1_epi32((int)H256_INIT[5]);
    const __m256i v_init6 = _mm256_set1_epi32((int)H256_INIT[6]);
    const __m256i v_init7 = _mm256_set1_epi32((int)H256_INIT[7]);
    const __m256i v_pad256 = _mm256_set1_epi32(0x00000100U);

    uint32_t i = 0;
    for (; i + 8 <= count; i += 8) {
        uint32_t n = start_nonce + i;
        __m256i v_nonces = _mm256_add_epi32(_mm256_set1_epi32(n), v_step);
        __m256i v_W3 = _mm256_shuffle_epi8(v_nonces, BSWAP_MASK);

        __m256i W[16];
        W[0]  = v_W0; W[1] = v_W1; W[2] = v_W2; W[3] = v_W3;
        W[4]  = v_W4;
        W[5]  = _mm256_setzero_si256(); W[6]  = _mm256_setzero_si256();
        W[7]  = _mm256_setzero_si256(); W[8]  = _mm256_setzero_si256();
        W[9]  = _mm256_setzero_si256(); W[10] = _mm256_setzero_si256();
        W[11] = _mm256_setzero_si256(); W[12] = _mm256_setzero_si256();
        W[13] = _mm256_setzero_si256(); W[14] = _mm256_setzero_si256();
        W[15] = v_W15;

        __m256i va = pre_mid0, vb = pre_mid1, vc = pre_mid2, vd = pre_mid3;
        __m256i ve = pre_mid4, vf = pre_mid5, vg = pre_mid6, vh = pre_mid7;

        for (int t = 0; t < 16; ++t) {
            __m256i vT1 = _mm256_add_epi32(_mm256_add_epi32(_mm256_add_epi32(vh, Sigma1_256(ve)),
                                          _mm256_add_epi32(Ch256(ve, vf, vg), _mm256_set1_epi32(K256[t]))), W[t]);
            __m256i vT2 = _mm256_add_epi32(Sigma0_256(va), Maj256(va, vb, vc));
            vh = vg; vg = vf; vf = ve; ve = _mm256_add_epi32(vd, vT1); vd = vc; vc = vb; vb = va; va = _mm256_add_epi32(vT1, vT2);
        }
        for (int t = 16; t < 64; ++t) {
            __m256i w_t = _mm256_add_epi32(_mm256_add_epi32(sigma1_256(W[(t - 2) & 15]), W[(t - 7) & 15]),
                                          _mm256_add_epi32(sigma0_256(W[(t - 15) & 15]), W[(t - 16) & 15]));
            W[t & 15] = w_t;
            __m256i vT1 = _mm256_add_epi32(_mm256_add_epi32(_mm256_add_epi32(vh, Sigma1_256(ve)),
                                          _mm256_add_epi32(Ch256(ve, vf, vg), _mm256_set1_epi32(K256[t]))), w_t);
            __m256i vT2 = _mm256_add_epi32(Sigma0_256(va), Maj256(va, vb, vc));
            vh = vg; vg = vf; vf = ve; ve = _mm256_add_epi32(vd, vT1); vd = vc; vc = vb; vb = va; va = _mm256_add_epi32(vT1, vT2);
        }

        __m256i h1_0 = _mm256_add_epi32(va, pre_mid0);
        __m256i h1_1 = _mm256_add_epi32(vb, pre_mid1);
        __m256i h1_2 = _mm256_add_epi32(vc, pre_mid2);
        __m256i h1_3 = _mm256_add_epi32(vd, pre_mid3);
        __m256i h1_4 = _mm256_add_epi32(ve, pre_mid4);
        __m256i h1_5 = _mm256_add_epi32(vf, pre_mid5);
        __m256i h1_6 = _mm256_add_epi32(vg, pre_mid6);
        __m256i h1_7 = _mm256_add_epi32(vh, pre_mid7);

        __m256i W2[16];
        W2[0] = h1_0; W2[1] = h1_1; W2[2] = h1_2; W2[3] = h1_3;
        W2[4] = h1_4; W2[5] = h1_5; W2[6] = h1_6; W2[7] = h1_7;
        W2[8] = v_W4;
        W2[9]  = _mm256_setzero_si256(); W2[10] = _mm256_setzero_si256();
        W2[11] = _mm256_setzero_si256(); W2[12] = _mm256_setzero_si256();
        W2[13] = _mm256_setzero_si256(); W2[14] = _mm256_setzero_si256();
        W2[15] = v_pad256;

        va = v_init0; vb = v_init1; vc = v_init2; vd = v_init3;
        ve = v_init4; vf = v_init5; vg = v_init6; vh = v_init7;

        for (int t = 0; t < 16; ++t) {
            __m256i vT1 = _mm256_add_epi32(_mm256_add_epi32(_mm256_add_epi32(vh, Sigma1_256(ve)),
                                          _mm256_add_epi32(Ch256(ve, vf, vg), _mm256_set1_epi32(K256[t]))), W2[t]);
            __m256i vT2 = _mm256_add_epi32(Sigma0_256(va), Maj256(va, vb, vc));
            vh = vg; vg = vf; vf = ve; ve = _mm256_add_epi32(vd, vT1); vd = vc; vc = vb; vb = va; va = _mm256_add_epi32(vT1, vT2);
        }
        for (int t = 16; t < 64; ++t) {
            __m256i w_t = _mm256_add_epi32(_mm256_add_epi32(sigma1_256(W2[(t - 2) & 15]), W2[(t - 7) & 15]),
                                          _mm256_add_epi32(sigma0_256(W2[(t - 15) & 15]), W2[(t - 16) & 15]));
            W2[t & 15] = w_t;
            __m256i vT1 = _mm256_add_epi32(_mm256_add_epi32(_mm256_add_epi32(vh, Sigma1_256(ve)),
                                          _mm256_add_epi32(Ch256(ve, vf, vg), _mm256_set1_epi32(K256[t]))), w_t);
            __m256i vT2 = _mm256_add_epi32(Sigma0_256(va), Maj256(va, vb, vc));
            vh = vg; vg = vf; vf = ve; ve = _mm256_add_epi32(vd, vT1); vd = vc; vc = vb; vb = va; va = _mm256_add_epi32(vT1, vT2);
        }

        __m256i out0 = _mm256_add_epi32(va, v_init0);
        __m256i out1 = _mm256_add_epi32(vb, v_init1);
        __m256i out2 = _mm256_add_epi32(vc, v_init2);
        __m256i out3 = _mm256_add_epi32(vd, v_init3);
        __m256i out4 = _mm256_add_epi32(ve, v_init4);
        __m256i out5 = _mm256_add_epi32(vf, v_init5);
        __m256i out6 = _mm256_add_epi32(vg, v_init6);
        __m256i out7 = _mm256_add_epi32(vh, v_init7);

        uint32_t a_arr[8], b_arr[8], c_arr[8], d_arr[8], e_arr[8], f_arr[8], g_arr[8], h_arr[8];
        _mm256_storeu_si256((__m256i*)a_arr, out0);
        _mm256_storeu_si256((__m256i*)b_arr, out1);
        _mm256_storeu_si256((__m256i*)c_arr, out2);
        _mm256_storeu_si256((__m256i*)d_arr, out3);
        _mm256_storeu_si256((__m256i*)e_arr, out4);
        _mm256_storeu_si256((__m256i*)f_arr, out5);
        _mm256_storeu_si256((__m256i*)g_arr, out6);
        _mm256_storeu_si256((__m256i*)h_arr, out7);

        for (int lane = 0; lane < 8; ++lane) {
            uint32_t cand_nonce = n + lane;
            uint8_t digest[32];
            uint32_t words[8] = {a_arr[lane], b_arr[lane], c_arr[lane], d_arr[lane],
                                 e_arr[lane], f_arr[lane], g_arr[lane], h_arr[lane]};
            for (int w = 0; w < 8; ++w) {
                digest[4 * w]     = (uint8_t)(words[w] >> 24);
                digest[4 * w + 1] = (uint8_t)(words[w] >> 16);
                digest[4 * w + 2] = (uint8_t)(words[w] >> 8);
                digest[4 * w + 3] = (uint8_t)(words[w]);
            }
            if (check_target_le(digest, target)) {
                if (hit_count < max_hits) hits[hit_count] = cand_nonce;
                hit_count++;
            }
        }
    }

    if (i < count) {
        uint32_t rem_hits = scalar_scan_range(header, target, start_nonce + i, count - i,
                                              hits ? hits + hit_count : NULL,
                                              max_hits > hit_count ? max_hits - hit_count : 0);
        hit_count += rem_hits;
    }
    return hit_count;
}

static uint32_t avx2_scan_range(const uint8_t header[80], const uint8_t target[32],
                                uint32_t start_nonce, uint32_t count,
                                uint32_t *hits, uint32_t max_hits) {
    struct scalar_precomputed pre;
    scalar_precompute(header, &pre);

    int j = get_target_leading_zero_bytes(target);
    uint32_t filter_mask = get_filter_mask(j);
    uint32_t filter_target = get_filter_target(filter_mask);
    const __m256i v_filter_mask = _mm256_set1_epi32((int)filter_mask);
    const __m256i v_filter_target = _mm256_set1_epi32((int)filter_target);

    uint32_t hit_count = 0;

    const __m256i BSWAP_MASK = _mm256_setr_epi8(
        3, 2, 1, 0,  7, 6, 5, 4,  11, 10, 9, 8,  15, 14, 13, 12,
        3, 2, 1, 0,  7, 6, 5, 4,  11, 10, 9, 8,  15, 14, 13, 12
    );
    const __m256i v_step = _mm256_setr_epi32(0, 1, 2, 3, 4, 5, 6, 7);

    /* Broadcast precomputations */
    const __m256i pre_a = _mm256_set1_epi32(pre.state_after_round2[0]);
    const __m256i pre_b = _mm256_set1_epi32(pre.state_after_round2[1]);
    const __m256i pre_c = _mm256_set1_epi32(pre.state_after_round2[2]);
    const __m256i pre_d = _mm256_set1_epi32(pre.state_after_round2[3]);
    const __m256i pre_e = _mm256_set1_epi32(pre.state_after_round2[4]);
    const __m256i pre_f = _mm256_set1_epi32(pre.state_after_round2[5]);
    const __m256i pre_g = _mm256_set1_epi32(pre.state_after_round2[6]);
    const __m256i pre_h = _mm256_set1_epi32(pre.state_after_round2[7]);

    const __m256i pre_mid0 = _mm256_set1_epi32(pre.midstate[0]);
    const __m256i pre_mid1 = _mm256_set1_epi32(pre.midstate[1]);
    const __m256i pre_mid2 = _mm256_set1_epi32(pre.midstate[2]);
    const __m256i pre_mid3 = _mm256_set1_epi32(pre.midstate[3]);
    const __m256i pre_mid4 = _mm256_set1_epi32(pre.midstate[4]);
    const __m256i pre_mid5 = _mm256_set1_epi32(pre.midstate[5]);
    const __m256i pre_mid6 = _mm256_set1_epi32(pre.midstate[6]);
    const __m256i pre_mid7 = _mm256_set1_epi32(pre.midstate[7]);

    const __m256i v_W4  = _mm256_set1_epi32(0x80000000U);
    const __m256i v_W15 = _mm256_set1_epi32(0x00000280U);
    const __m256i v_W16 = _mm256_set1_epi32(pre.W16);
    const __m256i v_W17 = _mm256_set1_epi32(pre.W17);
    const __m256i v_C18 = _mm256_set1_epi32(pre.C18);
    const __m256i v_C19 = _mm256_set1_epi32(pre.C19);

    const __m256i v_init0 = _mm256_set1_epi32(H256_INIT[0]);
    const __m256i v_init1 = _mm256_set1_epi32(H256_INIT[1]);
    const __m256i v_init2 = _mm256_set1_epi32(H256_INIT[2]);
    const __m256i v_init3 = _mm256_set1_epi32(H256_INIT[3]);
    const __m256i v_init4 = _mm256_set1_epi32(H256_INIT[4]);
    const __m256i v_init5 = _mm256_set1_epi32(H256_INIT[5]);
    const __m256i v_init6 = _mm256_set1_epi32(H256_INIT[6]);
    const __m256i v_init7 = _mm256_set1_epi32(H256_INIT[7]);
    const __m256i v_pad256 = _mm256_set1_epi32(0x00000100U);

    uint32_t i = 0;
    for (; i + 8 <= count; i += 8) {
        uint32_t n = start_nonce + i;
        __m256i v_nonces = _mm256_add_epi32(_mm256_set1_epi32(n), v_step);
        __m256i v_W3 = _mm256_shuffle_epi8(v_nonces, BSWAP_MASK);

        /* Hash #1, Block 2 rolling window */
        __m256i W[16];
        W[3]  = v_W3;
        W[4]  = v_W4;
        W[5]  = _mm256_setzero_si256();
        W[6]  = _mm256_setzero_si256();
        W[7]  = _mm256_setzero_si256();
        W[8]  = _mm256_setzero_si256();
        W[9]  = _mm256_setzero_si256();
        W[10] = _mm256_setzero_si256();
        W[11] = _mm256_setzero_si256();
        W[12] = _mm256_setzero_si256();
        W[13] = _mm256_setzero_si256();
        W[14] = _mm256_setzero_si256();
        W[15] = v_W15;

        /* Rounds 3..15 */
        __m256i va = pre_a, vb = pre_b, vc = pre_c, vd = pre_d;
        __m256i ve = pre_e, vf = pre_f, vg = pre_g, vh = pre_h;

        for (int t = 3; t < 16; ++t) {
            __m256i vT1 = _mm256_add_epi32(_mm256_add_epi32(_mm256_add_epi32(vh, Sigma1_256(ve)),
                                          _mm256_add_epi32(Ch256(ve, vf, vg), _mm256_set1_epi32(K256[t]))), W[t]);
            __m256i vT2 = _mm256_add_epi32(Sigma0_256(va), Maj256(va, vb, vc));
            vh = vg; vg = vf; vf = ve; ve = _mm256_add_epi32(vd, vT1); vd = vc; vc = vb; vb = va; va = _mm256_add_epi32(vT1, vT2);
        }

        /* Rounds 16..19 using precomputed constant terms */
        W[0] = v_W16;
        __m256i vT1 = _mm256_add_epi32(_mm256_add_epi32(_mm256_add_epi32(vh, Sigma1_256(ve)),
                                      _mm256_add_epi32(Ch256(ve, vf, vg), _mm256_set1_epi32(K256[16]))), v_W16);
        __m256i vT2 = _mm256_add_epi32(Sigma0_256(va), Maj256(va, vb, vc));
        vh = vg; vg = vf; vf = ve; ve = _mm256_add_epi32(vd, vT1); vd = vc; vc = vb; vb = va; va = _mm256_add_epi32(vT1, vT2);

        W[1] = v_W17;
        vT1 = _mm256_add_epi32(_mm256_add_epi32(_mm256_add_epi32(vh, Sigma1_256(ve)),
                              _mm256_add_epi32(Ch256(ve, vf, vg), _mm256_set1_epi32(K256[17]))), v_W17);
        vT2 = _mm256_add_epi32(Sigma0_256(va), Maj256(va, vb, vc));
        vh = vg; vg = vf; vf = ve; ve = _mm256_add_epi32(vd, vT1); vd = vc; vc = vb; vb = va; va = _mm256_add_epi32(vT1, vT2);

        __m256i W18 = _mm256_add_epi32(sigma0_256(v_W3), v_C18);
        W[2] = W18;
        vT1 = _mm256_add_epi32(_mm256_add_epi32(_mm256_add_epi32(vh, Sigma1_256(ve)),
                              _mm256_add_epi32(Ch256(ve, vf, vg), _mm256_set1_epi32(K256[18]))), W18);
        vT2 = _mm256_add_epi32(Sigma0_256(va), Maj256(va, vb, vc));
        vh = vg; vg = vf; vf = ve; ve = _mm256_add_epi32(vd, vT1); vd = vc; vc = vb; vb = va; va = _mm256_add_epi32(vT1, vT2);

        __m256i W19 = _mm256_add_epi32(v_W3, v_C19);
        W[3] = W19;
        vT1 = _mm256_add_epi32(_mm256_add_epi32(_mm256_add_epi32(vh, Sigma1_256(ve)),
                              _mm256_add_epi32(Ch256(ve, vf, vg), _mm256_set1_epi32(K256[19]))), W19);
        vT2 = _mm256_add_epi32(Sigma0_256(va), Maj256(va, vb, vc));
        vh = vg; vg = vf; vf = ve; ve = _mm256_add_epi32(vd, vT1); vd = vc; vc = vb; vb = va; va = _mm256_add_epi32(vT1, vT2);

        /* Rounds 20..63 */
        for (int t = 20; t < 64; ++t) {
            __m256i w_t = _mm256_add_epi32(_mm256_add_epi32(sigma1_256(W[(t - 2) & 15]), W[(t - 7) & 15]),
                                          _mm256_add_epi32(sigma0_256(W[(t - 15) & 15]), W[(t - 16) & 15]));
            W[t & 15] = w_t;
            __m256i vT1_loop = _mm256_add_epi32(_mm256_add_epi32(_mm256_add_epi32(vh, Sigma1_256(ve)),
                                          _mm256_add_epi32(Ch256(ve, vf, vg), _mm256_set1_epi32(K256[t]))), w_t);
            __m256i vT2_loop = _mm256_add_epi32(Sigma0_256(va), Maj256(va, vb, vc));
            vh = vg; vg = vf; vf = ve; ve = _mm256_add_epi32(vd, vT1_loop); vd = vc; vc = vb; vb = va; va = _mm256_add_epi32(vT1_loop, vT2_loop);
        }

        /* Hash #1 output */
        __m256i h1_0 = _mm256_add_epi32(va, pre_mid0);
        __m256i h1_1 = _mm256_add_epi32(vb, pre_mid1);
        __m256i h1_2 = _mm256_add_epi32(vc, pre_mid2);
        __m256i h1_3 = _mm256_add_epi32(vd, pre_mid3);
        __m256i h1_4 = _mm256_add_epi32(ve, pre_mid4);
        __m256i h1_5 = _mm256_add_epi32(vf, pre_mid5);
        __m256i h1_6 = _mm256_add_epi32(vg, pre_mid6);
        __m256i h1_7 = _mm256_add_epi32(vh, pre_mid7);

        /* Hash #2 schedule */
        __m256i W2[16];
        W2[0] = h1_0; W2[1] = h1_1; W2[2] = h1_2; W2[3] = h1_3;
        W2[4] = h1_4; W2[5] = h1_5; W2[6] = h1_6; W2[7] = h1_7;
        W2[8] = v_W4;
        W2[9]  = _mm256_setzero_si256(); W2[10] = _mm256_setzero_si256();
        W2[11] = _mm256_setzero_si256(); W2[12] = _mm256_setzero_si256();
        W2[13] = _mm256_setzero_si256(); W2[14] = _mm256_setzero_si256();
        W2[15] = v_pad256;

        va = v_init0; vb = v_init1; vc = v_init2; vd = v_init3;
        ve = v_init4; vf = v_init5; vg = v_init6; vh = v_init7;

        for (int t = 0; t < 16; ++t) {
            __m256i vT1_loop = _mm256_add_epi32(_mm256_add_epi32(_mm256_add_epi32(vh, Sigma1_256(ve)),
                                          _mm256_add_epi32(Ch256(ve, vf, vg), _mm256_set1_epi32(K256[t]))), W2[t]);
            __m256i vT2_loop = _mm256_add_epi32(Sigma0_256(va), Maj256(va, vb, vc));
            vh = vg; vg = vf; vf = ve; ve = _mm256_add_epi32(vd, vT1_loop); vd = vc; vc = vb; vb = va; va = _mm256_add_epi32(vT1_loop, vT2_loop);
        }

        for (int t = 16; t < 60; ++t) {
            __m256i w_t = _mm256_add_epi32(_mm256_add_epi32(sigma1_256(W2[(t - 2) & 15]), W2[(t - 7) & 15]),
                                          _mm256_add_epi32(sigma0_256(W2[(t - 15) & 15]), W2[(t - 16) & 15]));
            W2[t & 15] = w_t;
            __m256i vT1_loop = _mm256_add_epi32(_mm256_add_epi32(_mm256_add_epi32(vh, Sigma1_256(ve)),
                                          _mm256_add_epi32(Ch256(ve, vf, vg), _mm256_set1_epi32(K256[t]))), w_t);
            __m256i vT2_loop = _mm256_add_epi32(Sigma0_256(va), Maj256(va, vb, vc));
            vh = vg; vg = vf; vf = ve; ve = _mm256_add_epi32(vd, vT1_loop); vd = vc; vc = vb; vb = va; va = _mm256_add_epi32(vT1_loop, vT2_loop);
        }

        /* Round 60 (1-based round 61) */
        __m256i w60 = _mm256_add_epi32(_mm256_add_epi32(sigma1_256(W2[(60 - 2) & 15]), W2[(60 - 7) & 15]),
                                      _mm256_add_epi32(sigma0_256(W2[(60 - 15) & 15]), W2[(60 - 16) & 15]));
        W2[60 & 15] = w60;
        vT1 = _mm256_add_epi32(_mm256_add_epi32(_mm256_add_epi32(vh, Sigma1_256(ve)),
                              _mm256_add_epi32(Ch256(ve, vf, vg), _mm256_set1_epi32(K256[60]))), w60);
        __m256i ve_61 = _mm256_add_epi32(vd, vT1);

        if (j > 0) {
            __m256i v_masked_e61 = _mm256_and_si256(ve_61, v_filter_mask);
            __m256i v_cmp = _mm256_cmpeq_epi32(v_masked_e61, v_filter_target);
            int mask = _mm256_movemask_ps(_mm256_castsi256_ps(v_cmp));
            if (mask == 0) {
                continue; /* Whole batch of 8 nonces discarded! */
            }

            for (int lane = 0; lane < 8; ++lane) {
                if ((mask >> lane) & 1) {
                    uint32_t cand_nonce = n + lane;
                    uint8_t local_header[80];
                    memcpy(local_header, header, 80);
                    local_header[76] = (uint8_t)(cand_nonce);
                    local_header[77] = (uint8_t)(cand_nonce >> 8);
                    local_header[78] = (uint8_t)(cand_nonce >> 16);
                    local_header[79] = (uint8_t)(cand_nonce >> 24);

                    uint8_t digest[32];
                    ref_sha256d(local_header, digest);

                    if (check_target_le(digest, target)) {
                        if (hit_count < max_hits) hits[hit_count] = cand_nonce;
                        hit_count++;
                    }
                }
            }
        } else {
            /* Full path: rounds 61..63 */
            vT2 = _mm256_add_epi32(Sigma0_256(va), Maj256(va, vb, vc));
            vh = vg; vg = vf; vf = ve; ve = ve_61; vd = vc; vc = vb; vb = va; va = _mm256_add_epi32(vT1, vT2);

            for (int t = 61; t < 64; ++t) {
                __m256i w_t = _mm256_add_epi32(_mm256_add_epi32(sigma1_256(W2[(t - 2) & 15]), W2[(t - 7) & 15]),
                                              _mm256_add_epi32(sigma0_256(W2[(t - 15) & 15]), W2[(t - 16) & 15]));
                W2[t & 15] = w_t;
                __m256i vT1_l = _mm256_add_epi32(_mm256_add_epi32(_mm256_add_epi32(vh, Sigma1_256(ve)),
                                              _mm256_add_epi32(Ch256(ve, vf, vg), _mm256_set1_epi32(K256[t]))), w_t);
                __m256i vT2_l = _mm256_add_epi32(Sigma0_256(va), Maj256(va, vb, vc));
                vh = vg; vg = vf; vf = ve; ve = _mm256_add_epi32(vd, vT1_l); vd = vc; vc = vb; vb = va; va = _mm256_add_epi32(vT1_l, vT2_l);
            }

            for (int lane = 0; lane < 8; ++lane) {
                uint32_t cand_nonce = n + lane;
                uint8_t local_header[80];
                memcpy(local_header, header, 80);
                local_header[76] = (uint8_t)(cand_nonce);
                local_header[77] = (uint8_t)(cand_nonce >> 8);
                local_header[78] = (uint8_t)(cand_nonce >> 16);
                local_header[79] = (uint8_t)(cand_nonce >> 24);

                uint8_t digest[32];
                ref_sha256d(local_header, digest);

                if (check_target_le(digest, target)) {
                    if (hit_count < max_hits) hits[hit_count] = cand_nonce;
                    hit_count++;
                }
            }
        }
    }

    if (i < count) {
        uint32_t rem_hits = scalar_scan_range(header, target, start_nonce + i, count - i,
                                              hits ? hits + hit_count : NULL,
                                              max_hits > hit_count ? max_hits - hit_count : 0);
        hit_count += rem_hits;
    }

    return hit_count;
}"""

# Replace old avx2_scan_range
avx2_pattern = re.compile(r'static uint32_t avx2_scan_range\(const uint8_t header\[80\].*?return hit_count;\s*\}', re.DOTALL)
assert avx2_pattern.search(content) is not None, "Could not find avx2_scan_range"
content = avx2_pattern.sub(avx2_scan_code, content, count=1)

with open('sha256_scanner.c', 'w', encoding='utf-8') as f:
    f.write(content)
print("Successfully updated avx2 section!")
