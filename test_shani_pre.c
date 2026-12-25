#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <immintrin.h>

static const uint32_t K256[4] = { 0x428a2f98U, 0x71374491U, 0xb5c0fbcfU, 0xe9b5dba5U };

int main() {
    uint32_t mid0_u[4] = { 0x6a09e667U, 0xbb67ae85U, 0x510e527fU, 0x9b05688cU };
    uint32_t mid1_u[4] = { 0x3c6ef372U, 0xa54ff53aU, 0x1f83d9abU, 0x5be0cd19U };
    __m128i mid0 = _mm_loadu_si128((__m128i*)mid0_u);
    __m128i mid1 = _mm_loadu_si128((__m128i*)mid1_u);

    uint32_t W0 = 0x12345678, W1 = 0xabcdef01, W2 = 0x99887766, W3 = 0x55443322;
    __m128i m0 = _mm_set_epi32(W3, W2, W1, W0);
    __m128i kv = _mm_loadu_si128((__m128i*)K256);

    /* Method 1: standard 2-step */
    __m128i k_msg = _mm_add_epi32(m0, kv);
    __m128i s1_std = _mm_sha256rnds2_epu32(mid1, mid0, k_msg);
    __m128i s0_std = _mm_sha256rnds2_epu32(mid0, s1_std, _mm_shuffle_epi32(k_msg, 0x0e));

    /* Method 2: precompute rounds 0-1 */
    __m128i m0_const = _mm_set_epi32(0, 0, W1, W0);
    __m128i k_msg_const = _mm_add_epi32(m0_const, kv);
    __m128i pre_s1 = _mm_sha256rnds2_epu32(mid1, mid0, k_msg_const);

    __m128i s1_pre = pre_s1;
    __m128i s0_pre = _mm_sha256rnds2_epu32(mid0, pre_s1, _mm_shuffle_epi32(k_msg, 0x0e));

    uint32_t r0[4], r1[4], p0[4], p1[4];
    _mm_storeu_si128((__m128i*)r0, s0_std);
    _mm_storeu_si128((__m128i*)r1, s1_std);
    _mm_storeu_si128((__m128i*)p0, s0_pre);
    _mm_storeu_si128((__m128i*)p1, s1_pre);

    int diff = memcmp(r0, p0, 16) || memcmp(r1, p1, 16);
    printf("Precompute match: %s\n", diff == 0 ? "EXACT MATCH!" : "MISMATCH!");
    return diff;
}
