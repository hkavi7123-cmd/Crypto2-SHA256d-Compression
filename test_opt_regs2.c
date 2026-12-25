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
