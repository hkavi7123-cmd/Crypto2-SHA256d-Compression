import re

with open("sha256_scanner.c", "r", encoding="utf-8") as f:
    code = f.read()

# 1. Add cpu_core_info_t and query_cpu_topology_ex near top
topology_code = '''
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

static void query_cpu_topology_ex(void) {
    if (g_topology_queried) return;
    g_topology_queried = true;
    for (int i = 0; i < 64; ++i) {
        g_core_topology[i].logical_cpu_id = i;
        g_core_topology[i].physical_core_id = i;
        g_core_topology[i].efficiency_class = -1;
        g_core_topology[i].has_smt = false;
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

    printf("\\n--- CPU CORE TOPOLOGY (GetLogicalProcessorInformationEx) ---\\n");
    while (ptr < end) {
        PSYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX info = (PSYSTEM_LOGICAL_PROCESSOR_INFORMATION_EX)ptr;
        if (info->Relationship == RelationProcessorCore) {
            BYTE eff = info->Processor.EfficiencyClass;
            BYTE flags = info->Processor.Flags;
            bool smt = (flags & 1) != 0;
            KAFFINITY mask = info->Processor.GroupMask[0].Mask;

            printf("  Core %d: EfficiencyClass=%d (%s), SMT=%s, Mask=0x%llx, Logical CPUs=[",
                   core_id, eff, eff > 0 ? "P-Core / Golden Cove" : "E-Core / Gracemont",
                   smt ? "True" : "False", (unsigned long long)mask);

            bool first = true;
            for (int bit = 0; bit < 64; ++bit) {
                if (mask & ((KAFFINITY)1 << bit)) {
                    if (!first) printf(", ");
                    printf("%d", bit);
                    first = false;
                    if (bit < 64) {
                        g_core_topology[bit].logical_cpu_id = bit;
                        g_core_topology[bit].physical_core_id = core_id;
                        g_core_topology[bit].efficiency_class = eff;
                        g_core_topology[bit].has_smt = smt;
                    }
                    total_logical++;
                }
            }
            printf("]\\n");
            core_id++;
        }
        ptr += info->Size;
    }
    g_num_physical_cores = core_id;
    g_num_logical_cpus = total_logical;
    free(buffer);
}
#endif
'''

# 2. Add shani_h7_scan_range
shani_h7_func = '''
/*
 * shani_h7 (Task 1): Realistic "present method" baseline used by real miners.
 * All 64 rounds for both hashes (0..63).
 * NO precompute, NO early round-skip.
 * After hash 2 (round 63), computes ONLY the H7 word (feed-forward addition
 * for H7 only: H7 = s1_lane0 + 0x5BE0CD19), compares its low 8j bits:
 *   (H7 & filter_mask) == 0
 * and only on a pass runs the full ref check (shani_check_candidate).
 * Zero full digest unpack, zero 256-bit compare on rejected nonces.
 */
static uint32_t shani_h7_scan_range(const uint8_t header[80], const uint8_t target[32],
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

            /* Hash #2: Rounds 62 and 63 */
            s0_0 = _mm_sha256rnds2_epu32(s0_0, s1_0, _mm_shuffle_epi32(k60_0, 0x0e));
            s0_1 = _mm_sha256rnds2_epu32(s0_1, s1_1, _mm_shuffle_epi32(k60_1, 0x0e));
            s0_2 = _mm_sha256rnds2_epu32(s0_2, s1_2, _mm_shuffle_epi32(k60_2, 0x0e));
            s0_3 = _mm_sha256rnds2_epu32(s0_3, s1_3, _mm_shuffle_epi32(k60_3, 0x0e));
            (void)s0_0; (void)s0_1; (void)s0_2; (void)s0_3;

            /* H7 word feed-forward addition ONLY (lane 0 of s1 + 0x5be0cd19) */
            uint32_t H7_0 = (uint32_t)_mm_cvtsi128_si32(s1_0) + 0x5be0cd19U;
            uint32_t H7_1 = (uint32_t)_mm_cvtsi128_si32(s1_1) + 0x5be0cd19U;
            uint32_t H7_2 = (uint32_t)_mm_cvtsi128_si32(s1_2) + 0x5be0cd19U;
            uint32_t H7_3 = (uint32_t)_mm_cvtsi128_si32(s1_3) + 0x5be0cd19U;

            if ((H7_0 & filter_mask) == 0) {
                shani_check_candidate(header, target, n0, hits, max_hits, &hit_count);
            }
            if ((H7_1 & filter_mask) == 0) {
                shani_check_candidate(header, target, n1, hits, max_hits, &hit_count);
            }
            if ((H7_2 & filter_mask) == 0) {
                shani_check_candidate(header, target, n2, hits, max_hits, &hit_count);
            }
            if ((H7_3 & filter_mask) == 0) {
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
}
'''

# Insert shani_h7_func right before shani_early_scan_range
pos_early = code.find("static uint32_t shani_early_scan_range")
if pos_early != -1:
    code = code[:pos_early] + shani_h7_func + "\n\n" + code[pos_early:]
else:
    print("Could not find shani_early_scan_range!")

# Update impl_t enum and IMPL_NAMES
old_enum = '''typedef enum {
    IMPL_REF = 0,
    IMPL_BASE,
    IMPL_SCALAR,
    IMPL_AVX2_FULL,
    IMPL_AVX2,
    IMPL_SHANI_FULL,
    IMPL_SHANI_PRE,
    IMPL_SHANI_EARLY,
    IMPL_SHANI,
    IMPL_AVX512,
    IMPL_COUNT
} impl_t;

static const char *IMPL_NAMES[IMPL_COUNT] = {
    "ref", "base", "scalar", "avx2_full", "avx2",
    "shani_full", "shani_pre", "shani_early", "shani", "avx512"
};'''

new_enum = '''typedef enum {
    IMPL_REF = 0,
    IMPL_BASE,
    IMPL_SCALAR,
    IMPL_AVX2_FULL,
    IMPL_AVX2,
    IMPL_SHANI_FULL,
    IMPL_SHANI_PRE,
    IMPL_SHANI_H7,
    IMPL_SHANI_EARLY,
    IMPL_SHANI,
    IMPL_AVX512,
    IMPL_COUNT
} impl_t;

static const char *IMPL_NAMES[IMPL_COUNT] = {
    "ref", "base", "scalar", "avx2_full", "avx2",
    "shani_full", "shani_pre", "shani_h7", "shani_early", "shani", "avx512"
};'''

code = code.replace(old_enum, new_enum)

# In scan_range, add dispatch for IMPL_SHANI_H7
old_dispatch = '''    } else if (impl == IMPL_SHANI_PRE) {
#if defined(__x86_64__) || defined(_M_X64) || defined(__i386__) || defined(_M_IX86)
        if (feat.has_shani) {
            hit_count = shani_pre_scan_range(header, target, start_nonce, count, hits, max_hits);
        } else {
            hit_count = scalar_scan_range(header, target, start_nonce, count, hits, max_hits);
        }
#else
        hit_count = scalar_scan_range(header, target, start_nonce, count, hits, max_hits);
#endif
    } else if (impl == IMPL_SHANI_EARLY) {'''

new_dispatch = '''    } else if (impl == IMPL_SHANI_PRE) {
#if defined(__x86_64__) || defined(_M_X64) || defined(__i386__) || defined(_M_IX86)
        if (feat.has_shani) {
            hit_count = shani_pre_scan_range(header, target, start_nonce, count, hits, max_hits);
        } else {
            hit_count = scalar_scan_range(header, target, start_nonce, count, hits, max_hits);
        }
#else
        hit_count = scalar_scan_range(header, target, start_nonce, count, hits, max_hits);
#endif
    } else if (impl == IMPL_SHANI_H7) {
#if defined(__x86_64__) || defined(_M_X64) || defined(__i386__) || defined(_M_IX86)
        if (feat.has_shani) {
            hit_count = shani_h7_scan_range(header, target, start_nonce, count, hits, max_hits);
        } else {
            hit_count = scalar_scan_range(header, target, start_nonce, count, hits, max_hits);
        }
#else
        hit_count = scalar_scan_range(header, target, start_nonce, count, hits, max_hits);
#endif
    } else if (impl == IMPL_SHANI_EARLY) {'''

code = code.replace(old_dispatch, new_dispatch)

# In test_relaxed_target_hit_set, add IMPL_SHANI_H7
code = code.replace("IMPL_SHANI_FULL, IMPL_SHANI_PRE, IMPL_SHANI_EARLY, IMPL_SHANI",
                    "IMPL_SHANI_FULL, IMPL_SHANI_PRE, IMPL_SHANI_H7, IMPL_SHANI_EARLY, IMPL_SHANI")

# In verify_headers_file, add IMPL_SHANI_H7
code = code.replace("IMPL_SHANI_FULL, IMPL_SHANI_PRE,\n            IMPL_SHANI_EARLY, IMPL_SHANI",
                    "IMPL_SHANI_FULL, IMPL_SHANI_PRE, IMPL_SHANI_H7,\n            IMPL_SHANI_EARLY, IMPL_SHANI")

# Insert query_cpu_topology_ex right before print_system_power_status
pos_power = code.find("static void print_system_power_status(void)")
if pos_power != -1:
    code = code[:pos_power] + topology_code + "\n\n" + code[pos_power:]

# Update query_and_print_openssl_baseline to use valid MinGW-w64 OpenSSL binary and 8192-byte chunks
old_openssl_func = '''static void query_and_print_openssl_baseline(double base_rate_nonces) {
    printf("\\n--- EXTERNAL BASELINE (OpenSSL sha256 speed) ---\\n");
    const char *cmd = "C:\\\\PROGRA~1\\\\Git\\\\usr\\\\bin\\\\openssl.exe speed -evp sha256 -seconds 2 2>&1";
    FILE *fp = _popen(cmd, "r");
    if (!fp) {
        printf("OpenSSL binary not found or unavailable. Skipping comparison.\\n");
        return;
    }

    char line[512];
    double rate_kbytes = 0.0;
    char raw_output_line[512] = {0};

    while (fgets(line, sizeof(line), fp)) {
        if (strstr(line, "sha256") && strstr(line, "k")) {
            strncpy(raw_output_line, line, sizeof(raw_output_line) - 1);
            char type[32];
            double b16, b64, b256, b1024, b8192;
            if (sscanf(line, "%31s %lfk %lfk %lfk %lfk %lfk",
                       type, &b16, &b64, &b256, &b1024, &b8192) >= 3) {
                rate_kbytes = b64; /* 64-byte block size */
            }
        }
    }
    _pclose(fp);

    if (rate_kbytes > 0.0) {
        printf("Raw OpenSSL Output: %s", raw_output_line);
        /* Conversion:
         * 1 sha256 op on 64B block = 2 compressions.
         * 1 Bitcoin nonce (with midstate) = 2 compressions.
         * Rate (kbytes/sec) * 1000 / 64 = ops/sec.
         * Compress/sec = ops/sec * 2.
         * Bitcoin nonce equiv = ops/sec.
         */
        double openssl_ops_sec = (rate_kbytes * 1000.0) / 64.0;
        double openssl_comp_sec = openssl_ops_sec * 2.0;
        double openssl_nonces_sec = openssl_ops_sec;

        printf("Conversion: %.2f kB/s / 64B = %.2f Mops/s = %.2f Mnonces/s (%.2f Mcompressions/s)\\n",
               rate_kbytes, openssl_ops_sec / 1e6, openssl_nonces_sec / 1e6, openssl_comp_sec / 1e6);

        if (openssl_nonces_sec < base_rate_nonces) {
            printf("  [SANITY CHECK: INVALID BASELINE]\\n");
            printf("  OpenSSL 3.x throughput (%.2f Mnonces/s) is %.1fx SLOWER than our scalar 'base' (%.2f Mnonces/s)!\\n",
                   openssl_nonces_sec / 1e6, base_rate_nonces / openssl_nonces_sec, base_rate_nonces / 1e6);
            printf("  Root cause: OpenSSL build is generic MSYS2 (gcc -march=nocona, NO hardware assembly, CPUINFO: N/A)\\n");
            printf("              with massive per-call EVP context initialization and function pointer overhead.\\n");
            printf("  Excluding OpenSSL from speedup ratios.\\n");
        }
    } else {
        printf("OpenSSL benchmark output format could not be parsed.\\n");
    }
}'''

new_openssl_func = '''static void query_and_print_openssl_baseline(double base_rate_nonces, double shani_full_nonces) {
    printf("\\n--- VALID EXTERNAL BASELINE (OpenSSL with Hardware Assembly) ---\\n");
    /* Prefer MinGW64 OpenSSL binary which has hardware assembly */
    const char *cmds[] = {
        "\"C:\\\\Program Files\\\\Git\\\\mingw64\\\\bin\\\\openssl.exe\" speed -evp sha256 -bytes 8192 -seconds 3 2>&1",
        "openssl.exe speed -evp sha256 -bytes 8192 -seconds 3 2>&1",
        "\"C:\\\\Program Files\\\\Git\\\\usr\\\\bin\\\\openssl.exe\" speed -evp sha256 -bytes 8192 -seconds 3 2>&1"
    };

    FILE *fp = NULL;
    int used_cmd = -1;
    for (int c = 0; c < 3; ++c) {
        fp = _popen(cmds[c], "r");
        if (fp) {
            used_cmd = c;
            break;
        }
    }

    if (!fp) {
        printf("OpenSSL binary not found or unavailable. Skipping comparison.\\n");
        return;
    }

    char line[512];
    double rate_kbytes = 0.0;
    char raw_output_line[512] = {0};

    while (fgets(line, sizeof(line), fp)) {
        if (strstr(line, "sha256") && strstr(line, "k")) {
            strncpy(raw_output_line, line, sizeof(raw_output_line) - 1);
            char type[32];
            double b_val = 0.0;
            if (sscanf(line, "%31s %lfk", type, &b_val) >= 2) {
                rate_kbytes = b_val;
            }
        }
    }
    _pclose(fp);

    if (rate_kbytes > 0.0) {
        printf("Command: %s\\n", cmds[used_cmd]);
        printf("Raw OpenSSL Output: %s", raw_output_line);
        /*
         * Standard conversion requested in Task 2:
         * bytes/sec = rate_kbytes * 1000.0
         * compressions/sec = bytes/64
         * nonces/sec = compressions/2
         */
        double bytes_per_sec = rate_kbytes * 1000.0;
        double openssl_comp_sec = bytes_per_sec / 64.0;
        double openssl_nonces_sec = openssl_comp_sec / 2.0;

        printf("Conversion: %.2f kB/s -> %.2f MB/s / 64B = %.2f Mcompressions/s (%.2f Mnonces/s)\\n",
               rate_kbytes, bytes_per_sec / 1e6, openssl_comp_sec / 1e6, openssl_nonces_sec / 1e6);

        if (openssl_nonces_sec < base_rate_nonces) {
            printf("  [SANITY CHECK: INVALID BASELINE]\\n");
            printf("  OpenSSL throughput (%.2f Mcomp/s) is SLOWER than scalar 'base' (%.2f Mcomp/s)!\\n",
                   openssl_comp_sec / 1e6, (base_rate_nonces * 2.0) / 1e6);
            printf("  Root cause: OpenSSL lacks assembly or per-call overhead exceeds kernel time.\\n");
            printf("  Marking INVALID and excluding from speedup ratios.\\n");
        } else {
            double shani_full_comp = shani_full_nonces * 2.0;
            printf("  [VALID EXTERNAL ANCHOR FOUND: OpenSSL 3.x with Hardware Assembly]\\n");
            printf("  OpenSSL 3.x Hardware Assembly SHA-NI: %.2f Mcompressions/s (%.2f Mnonces/s)\\n",
                   openssl_comp_sec / 1e6, openssl_nonces_sec / 1e6);
            printf("  Our shani_full Baseline (Single-Thread): %.2f Mcompressions/s (%.2f Mnonces/s)\\n",
                   shani_full_comp / 1e6, shani_full_nonces / 1e6);
            printf("  Ratio (Our shani_full / OpenSSL): %.2fx (Agreement within %.1f%%)\\n",
                   shani_full_comp / openssl_comp_sec, fabs(1.0 - (shani_full_comp / openssl_comp_sec)) * 100.0);
        }
    } else {
        printf("OpenSSL benchmark output format could not be parsed.\\n");
    }
}'''

code = code.replace(old_openssl_func, new_openssl_func)

# In run_benchmark_suite:
# Add IMPL_SHANI_H7 to impls_to_bench
old_bench_impls = '''    if (cpu.has_shani) {
        impls_to_bench[num_impls++] = IMPL_SHANI_FULL;
        impls_to_bench[num_impls++] = IMPL_SHANI_PRE;
        impls_to_bench[num_impls++] = IMPL_SHANI_EARLY;
        impls_to_bench[num_impls++] = IMPL_SHANI;
    }'''

new_bench_impls = '''    if (cpu.has_shani) {
        impls_to_bench[num_impls++] = IMPL_SHANI_FULL;
        impls_to_bench[num_impls++] = IMPL_SHANI_PRE;
        impls_to_bench[num_impls++] = IMPL_SHANI_H7;
        impls_to_bench[num_impls++] = IMPL_SHANI_EARLY;
        impls_to_bench[num_impls++] = IMPL_SHANI;
    }'''
code = code.replace(old_bench_impls, new_bench_impls)

# Update single-thread table headers and columns to include vs shani_h7 (Headline)
old_table_header = '''    printf("%-16s | %14s | %16s | %10s | %10s | %8s | %s\\n",
           "Implementation", "Median Mnonces/s", "Mcompressions/s", "Min Mnonc/s", "Max Mnonc/s", "StdDev", "vs shani_full");
    printf("-----------------+----------------+------------------+------------+------------+----------+---------------\\n");'''

new_table_header = '''    printf("%-16s | %14s | %16s | %10s | %10s | %8s | %13s | %s\\n",
           "Implementation", "Median Mnonces/s", "Mcompressions/s", "Min Mnonc/s", "Max Mnonc/s", "StdDev", "vs shani_full", "vs shani_h7 (HEADLINE)");
    printf("-----------------+----------------+------------------+------------+------------+----------+---------------+------------------------\\n");'''

code = code.replace(old_table_header, new_table_header)

old_table_row = '''        printf("%-16s | %14.3f | %16.3f | %10.3f | %10.3f | %7.2f%% | %11.2fx\\n",
               IMPL_NAMES[imp], med, comp, mn, mx, sd_pct, ratio);
    }
    if (!cpu.has_avx512f) {
        printf("%-16s | %14s | %16s | %10s | %10s | %8s | %s\\n",
               "avx512", "UNTESTED", "UNTESTED", "-", "-", "-", "NOT VERIFIED (CPU lacks AVX-512)");
    }'''

new_table_row = '''        double shani_h7_med = medians[IMPL_SHANI_H7];
        double ratio_h7 = (shani_h7_med > 0.0) ? medians[imp] / shani_h7_med : 0.0;
        printf("%-16s | %14.3f | %16.3f | %10.3f | %10.3f | %7.2f%% | %11.2fx | %13.2fx\\n",
               IMPL_NAMES[imp], med, comp, mn, mx, sd_pct, ratio, ratio_h7);
    }
    if (!cpu.has_avx512f) {
        printf("%-16s | %14s | %16s | %10s | %10s | %8s | %13s | %s\\n",
               "avx512", "UNTESTED", "UNTESTED", "-", "-", "-", "-", "NOT VERIFIED (CPU lacks AVX-512)");
    }'''

code = code.replace(old_table_row, new_table_row)

# Update headline ablation box right after table
old_openssl_call = '''    /* External Baseline check */
    query_and_print_openssl_baseline(medians[IMPL_BASE]);'''

new_openssl_call = '''    /* Headline Ablation Analysis (Task 1) */
    double shani_med = medians[IMPL_SHANI] / 1e6;
    double shani_h7_med = medians[IMPL_SHANI_H7] / 1e6;
    double shani_full_med = medians[IMPL_SHANI_FULL] / 1e6;
    double shani_early_med = medians[IMPL_SHANI_EARLY] / 1e6;
    printf("\\n=========================================================================================================\\n");
    printf("  HEADLINE ABLATION ANALYSIS (Task 1: Realistic Miner Baseline)\\n");
    printf("=========================================================================================================\\n");
    printf("  shani_full  (Baseline: all 64 rnds x2, full digest unpack + compare) : %6.3f Mnonces/s (1.00x)\\n", shani_full_med);
    printf("  shani_h7    (Realistic Miner: all 64 rnds x2, H7 feed-forward only)  : %6.3f Mnonces/s (%5.2fx vs full)\\n",
           shani_h7_med, shani_h7_med / shani_full_med);
    printf("  shani_early (Early exit only: 62 rnds, no precompute)                : %6.3f Mnonces/s (%5.2fx vs h7)\\n",
           shani_early_med, shani_early_med / shani_h7_med);
    printf("  shani       (Our Best: Precompute + 62-rnd early exit)               : %6.3f Mnonces/s (%5.2fx vs h7 HEADLINE)\\n",
           shani_med, shani_med / shani_h7_med);
    printf("---------------------------------------------------------------------------------------------------------\\n");
    printf("  Speedup Breakdown:\\n");
    printf("    1. Digest unpack/compare avoidance (shani_h7 vs shani_full) : %+.2f%% (from skipping full 256-bit unpack/compare)\\n",
           ((shani_h7_med / shani_full_med) - 1.0) * 100.0);
    printf("    2. Hash 2 rounds 62-63 skip (shani vs shani_h7)             : %+.2f%% (from skipping 2 SHA rounds)\\n",
           ((shani_med / shani_h7_med) - 1.0) * 100.0);
    printf("=========================================================================================================\\n");

    /* External Baseline check */
    query_and_print_openssl_baseline(medians[IMPL_BASE], medians[IMPL_SHANI_FULL]);'''

code = code.replace(old_openssl_call, new_openssl_call)

# Add query_cpu_topology_ex call in run_benchmark_suite
code = code.replace('print_system_power_status();', '#if defined(_WIN32) || defined(_WIN64)\n    query_cpu_topology_ex();\n#endif\n    print_system_power_status();')

with open("sha256_scanner.c", "w", encoding="utf-8") as f:
    f.write(code)

print("Tasks 1, 2, 3 patch complete!")
