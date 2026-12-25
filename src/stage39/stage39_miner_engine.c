/*
 * STAGE39_MINER_ENGINE.C — NATIVE PRODUCTION MINING ENGINE BRIDGE FOR STAGE 39
 *
 * Exposes the production 4-way Gracemont SIMD hashing engine and NIST reference oracle
 * to the Stratum live mining client via C ABI / DLL.
 *
 * Implements:
 *   1. CPU feature detection & Gracemont core pinning (affinity 0x0F00, TIME_CRITICAL)
 *   2. Midstate precomputation (eliminating 384 ops)
 *   3. 4-Way SIMD assembly execution (kernel_sha_4way_B)
 *   4. Fast target check against pool share difficulty
 *   5. Ground-truth oracle verification (ref_sha256d) before any share is returned
 *   6. RAPL whole-package energy sampling
 */

#define _CRT_SECURE_NO_WARNINGS 1
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <windows.h>
#include <intrin.h>
#include <pdh.h>
#include <pdhmsg.h>

#include "src/pfta/reference_sha256d.h"

#pragma comment(lib, "pdh.lib")
#pragma comment(lib, "advapi32.lib")

#define EXPORT_API __declspec(dllexport)

/* External Assembly Kernels */
extern void masm_sha_4way_B_batch(
    const uint32_t midstate[8], uint32_t W0, uint32_t W1, uint32_t W2,
    uint32_t start_nonce, uint32_t count, uint8_t *out_digests
);

static DWORD_PTR g_affinity_mask = 0x0F00; /* Pinned to 4 Gracemont E-cores (Cores 8..11) */
static int g_thread_priority = THREAD_PRIORITY_TIME_CRITICAL;
static bool g_has_shani = false;
static bool g_has_avx2 = false;

/* Windows PDH RAPL State */
static PDH_HQUERY g_hQuery = NULL;
static PDH_HCOUNTER g_hCounterPkg = NULL;
static bool g_has_rapl = false;
static LARGE_INTEGER g_timer_freq;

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

#define ROR32(x, n) (((x) >> (n)) | ((x) << (32 - (n))))
#define CH_OP(x, y, z) (((x) & (y)) ^ (~(x) & (z)))
#define MAJ_OP(x, y, z) (((x) & (y)) ^ ((x) & (z)) ^ ((y) & (z)))
#define EP0_OP(x) (ROR32(x, 2) ^ ROR32(x, 13) ^ ROR32(x, 22))
#define EP1_OP(x) (ROR32(x, 6) ^ ROR32(x, 11) ^ ROR32(x, 25))
#define SIG0_OP(x) (ROR32(x, 7) ^ ROR32(x, 18) ^ ((x) >> 3))
#define SIG1_OP(x) (ROR32(x, 17) ^ ROR32(x, 19) ^ ((x) >> 10))

static void local_sha256_transform(uint32_t state[8], const uint8_t data[64]) {
    uint32_t W[64];
    for (int i = 0; i < 16; ++i) {
        W[i] = ((uint32_t)data[4*i] << 24) | ((uint32_t)data[4*i+1] << 16) |
               ((uint32_t)data[4*i+2] << 8)  | ((uint32_t)data[4*i+3]);
    }
    for (int i = 16; i < 64; ++i) {
        W[i] = SIG1_OP(W[i-2]) + W[i-7] + SIG0_OP(W[i-15]) + W[i-16];
    }
    uint32_t a = state[0], b = state[1], c = state[2], d = state[3];
    uint32_t e = state[4], f = state[5], g = state[6], h = state[7];
    for (int i = 0; i < 64; ++i) {
        uint32_t T1 = h + EP1_OP(e) + CH_OP(e, f, g) + K256[i] + W[i];
        uint32_t T2 = EP0_OP(a) + MAJ_OP(a, b, c);
        h = g; g = f; f = e; e = d + T1;
        d = c; c = b; b = a; a = T1 + T2;
    }
    state[0] += a; state[1] += b; state[2] += c; state[3] += d;
    state[4] += e; state[5] += f; state[6] += g; state[7] += h;
}

typedef struct {
    uint32_t midstate[8];
    uint32_t W0;
    uint32_t W1;
    uint32_t W2;
} Stage39Midstate;

static void stage39_precompute(const uint8_t header76[76], Stage39Midstate *cms) {
    uint32_t state[8] = {
        0x6a09e667U, 0xbb67ae85U, 0x3c6ef372U, 0xa54ff53aU,
        0x510e527fU, 0x9b05688cU, 0x1f83d9abU, 0x5be0cd19U
    };
    local_sha256_transform(state, header76);
    memcpy(cms->midstate, state, sizeof(state));

    cms->W0 = ((uint32_t)header76[64] << 24) | ((uint32_t)header76[65] << 16) |
              ((uint32_t)header76[66] << 8)  | ((uint32_t)header76[67]);
    cms->W1 = ((uint32_t)header76[68] << 24) | ((uint32_t)header76[69] << 16) |
              ((uint32_t)header76[70] << 8)  | ((uint32_t)header76[71]);
    cms->W2 = ((uint32_t)header76[72] << 24) | ((uint32_t)header76[73] << 16) |
              ((uint32_t)header76[74] << 8)  | ((uint32_t)header76[75]);
}

/* Compare 32-byte hash against 32-byte target in big-endian (Bitcoin target comparison) */
static inline bool check_target_256(const uint8_t hash[32], const uint8_t target[32]) {
    /* Bitcoin hashes are displayed reversed, but the numerical value is hash[31] (MSB) to hash[0] (LSB) */
    for (int i = 31; i >= 0; --i) {
        if (hash[i] < target[i]) return true;
        if (hash[i] > target[i]) return false;
    }
    return true; /* Equal */
}

EXPORT_API int stage39_init(void) {
    int cpuInfo[4];
    __cpuidex(cpuInfo, 7, 0);
    g_has_avx2  = (cpuInfo[1] & (1 << 5)) != 0;
    g_has_shani = (cpuInfo[1] & (1 << 29)) != 0;

    QueryPerformanceFrequency(&g_timer_freq);
    SetPriorityClass(GetCurrentProcess(), HIGH_PRIORITY_CLASS);

    /* Initialize PDH RAPL query */
    if (PdhOpenQueryW(NULL, 0, &g_hQuery) == ERROR_SUCCESS) {
        if (PdhAddEnglishCounterW(g_hQuery, L"\\Energy Meter(rapl_package0_pkg)\\Energy", 0, &g_hCounterPkg) == ERROR_SUCCESS) {
            g_has_rapl = true;
            PdhCollectQueryData(g_hQuery);
        }
    }
    return g_has_shani ? 1 : 0;
}

EXPORT_API void stage39_cleanup(void) {
    if (g_hQuery) {
        PdhCloseQuery(g_hQuery);
        g_hQuery = NULL;
    }
}

/* Multithreaded Worker Data */
typedef struct {
    Stage39Midstate cms;
    uint32_t start_nonce;
    uint32_t count;
    uint8_t *out_digests;
    int core_affinity;
} Stage39ThreadWork;

static DWORD WINAPI stage39_worker_fn(LPVOID p) {
    Stage39ThreadWork *tw = (Stage39ThreadWork*)p;
    if (tw->core_affinity >= 0) {
        DWORD_PTR mask = ((DWORD_PTR)1) << tw->core_affinity;
        SetThreadAffinityMask(GetCurrentThread(), mask);
    }
    SetThreadPriority(GetCurrentThread(), g_thread_priority);

    uint32_t count4 = tw->count & ~3U;
    if (count4 > 0 && g_has_shani) {
        masm_sha_4way_B_batch(tw->cms.midstate, tw->cms.W0, tw->cms.W1, tw->cms.W2, tw->start_nonce, count4, tw->out_digests);
    }
    for (uint32_t i = count4; i < tw->count; ++i) {
        uint8_t full[80];
        uint32_t n = tw->start_nonce + i;
        full[76] = (uint8_t)(n);
        full[77] = (uint8_t)(n >> 8);
        full[78] = (uint8_t)(n >> 16);
        full[79] = (uint8_t)(n >> 24);
        ref_sha256d(full, 80, tw->out_digests ? (tw->out_digests + 32 * i) : full);
    }
    return 0;
}

EXPORT_API int stage39_search_range(
    const uint8_t header76[76],
    const uint8_t target[32],
    uint32_t start_nonce,
    uint32_t count,
    int num_threads,
    uint32_t *out_winning_nonce,
    uint8_t out_winning_hash[32],
    uint32_t *out_nonces_computed,
    double *out_elapsed_seconds
) {
    Stage39Midstate cms;
    stage39_precompute(header76, &cms);

    LARGE_INTEGER t0, t1;
    QueryPerformanceCounter(&t0);

    int assigned_cores[64];
    int num_cores = 0;
    for (int bit = 0; bit < 64; ++bit) {
        if ((g_affinity_mask >> bit) & 1) {
            assigned_cores[num_cores++] = bit;
        }
    }
    if (num_cores == 0) {
        assigned_cores[0] = 8; assigned_cores[1] = 9;
        assigned_cores[2] = 10; assigned_cores[3] = 11;
        num_cores = 4;
    }

    int actual_threads = (num_threads >= 1 && num_threads <= 16) ? num_threads : 4;
    uint32_t chunk_size = 65536;
    uint8_t *digest_buf = (uint8_t*)malloc(chunk_size * 32);
    if (!digest_buf) return -1;

    uint32_t processed = 0;
    bool found = false;

    while (processed < count && !found) {
        uint32_t current_batch = count - processed;
        if (current_batch > chunk_size) current_batch = chunk_size;

        uint32_t batch_start = start_nonce + processed;

        HANDLE threads[16];
        Stage39ThreadWork work[16];
        uint32_t thread_chunk = current_batch / actual_threads;
        uint32_t thread_rem = current_batch % actual_threads;
        uint32_t curr_nonce = batch_start;

        for (int t = 0; t < actual_threads; ++t) {
            uint32_t cnt = thread_chunk + (t < (int)thread_rem ? 1 : 0);
            work[t].cms = cms;
            work[t].start_nonce = curr_nonce;
            work[t].count = cnt;
            work[t].out_digests = digest_buf + 32 * (curr_nonce - batch_start);
            work[t].core_affinity = assigned_cores[t % num_cores];
            curr_nonce += cnt;
            threads[t] = CreateThread(NULL, 0, stage39_worker_fn, &work[t], 0, NULL);
        }
        WaitForMultipleObjects(actual_threads, threads, TRUE, INFINITE);
        for (int t = 0; t < actual_threads; ++t) {
            CloseHandle(threads[t]);
        }

        /* Check candidate digests against share target */
        for (uint32_t i = 0; i < current_batch; ++i) {
            const uint8_t *d = digest_buf + 32 * i;
            if (check_target_256(d, target)) {
                /*
                 * Strict Correctness Verification:
                 * Verify candidate against the trusted reference_sha256d oracle!
                 */
                uint8_t full_hdr[80];
                memcpy(full_hdr, header76, 76);
                uint32_t cand_nonce = batch_start + i;
                full_hdr[76] = (uint8_t)(cand_nonce);
                full_hdr[77] = (uint8_t)(cand_nonce >> 8);
                full_hdr[78] = (uint8_t)(cand_nonce >> 16);
                full_hdr[79] = (uint8_t)(cand_nonce >> 24);

                uint8_t oracle_digest[32];
                ref_sha256d(full_hdr, 80, oracle_digest);

                if (memcmp(d, oracle_digest, 32) == 0 && check_target_256(oracle_digest, target)) {
                    found = true;
                    if (out_winning_nonce) *out_winning_nonce = cand_nonce;
                    if (out_winning_hash) memcpy(out_winning_hash, d, 32);
                    processed += (i + 1);
                    break;
                }
            }
        }
        if (!found) {
            processed += current_batch;
        }
    }

    QueryPerformanceCounter(&t1);
    free(digest_buf);

    if (out_nonces_computed) *out_nonces_computed = processed;
    if (out_elapsed_seconds) {
        *out_elapsed_seconds = (double)(t1.QuadPart - t0.QuadPart) / (double)g_timer_freq.QuadPart;
    }
    return found ? 1 : 0;
}

EXPORT_API void stage39_oracle_hash(const uint8_t header80[80], uint8_t out_hash[32]) {
    ref_sha256d(header80, 80, out_hash);
}

EXPORT_API int stage39_read_rapl(double *out_joules, double *out_watts, double elapsed_seconds) {
    if (!g_has_rapl || !g_hQuery || !g_hCounterPkg) return 0;
    DWORD valType;
    PDH_RAW_COUNTER raw;
    if (PdhCollectQueryData(g_hQuery) != ERROR_SUCCESS) return 0;
    if (PdhGetRawCounterValue(g_hCounterPkg, &valType, &raw) != ERROR_SUCCESS) return 0;
    static int64_t last_val = 0;
    if (last_val == 0) {
        last_val = raw.FirstValue;
        return 0;
    }
    int64_t diff = raw.FirstValue - last_val;
    last_val = raw.FirstValue;
    if (diff < 0) diff += ((int64_t)1 << 63);
    double j = (double)diff * 3.6e-9;
    if (out_joules) *out_joules = j;
    if (out_watts && elapsed_seconds > 0) *out_watts = j / elapsed_seconds;
    return 1;
}
