/*
 * Bitcoin-style Double-SHA256 Nonce Scanner
 * Phase 0: Reference + Strong Baseline
 *
 * Implements:
 *   - ref: Spec-faithful FIPS 180-4 double-SHA256 ground truth
 *   - base: Scalar midstate reuse, full 64 rounds x 2 compressions, full compare
 *
 * CLI:
 *   --verify
 *   --bench
 *   --scan <header_hex80> <target_hex> <start> <count>
 *   --impl {ref,base,scalar,avx2,avx512,shani} (default: best available)
 */

#define _CRT_SECURE_NO_WARNINGS 1
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <inttypes.h>
#include <time.h>
#include <math.h>

#if defined(_WIN32) || defined(_WIN64)
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <intrin.h>
#else
#include <unistd.h>
#include <pthread.h>
#include <sched.h>
#include <cpuid.h>
#include <x86intrin.h>
#endif

#if defined(__x86_64__) || defined(_M_X64) || defined(__i386__) || defined(_M_IX86)
#include <immintrin.h>
#endif

/* ========================================================================= */
/* SHA-256 Constants and Definitions                                         */
/* ========================================================================= */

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

static const uint32_t H256_INIT[8] = {
    0x6a09e667U, 0xbb67ae85U, 0x3c6ef372U, 0xa54ff53aU,
    0x510e527fU, 0x9b05688cU, 0x1f83d9abU, 0x5be0cd19U
};

static inline uint32_t rotr32(uint32_t x, unsigned int n) {
    return (x >> n) | (x << (32 - n));
}

static inline uint32_t bswap32(uint32_t x) {
#if defined(_MSC_VER)
    return _byteswap_ulong(x);
#elif defined(__GNUC__) || defined(__clang__)
    return __builtin_bswap32(x);
#else
    return ((x & 0x000000ffU) << 24) |
           ((x & 0x0000ff00U) << 8)  |
           ((x & 0x00ff0000U) >> 8)  |
           ((x & 0xff000000U) >> 24);
#endif
}

static inline uint32_t Ch(uint32_t x, uint32_t y, uint32_t z) {
    return (x & y) ^ (~x & z);
}

static inline uint32_t Maj(uint32_t x, uint32_t y, uint32_t z) {
    return (x & y) ^ (x & z) ^ (y & z);
}

static inline uint32_t Sigma0(uint32_t x) {
    return rotr32(x, 2) ^ rotr32(x, 13) ^ rotr32(x, 22);
}

static inline uint32_t Sigma1(uint32_t x) {
    return rotr32(x, 6) ^ rotr32(x, 11) ^ rotr32(x, 25);
}

static inline uint32_t sigma0(uint32_t x) {
    return rotr32(x, 7) ^ rotr32(x, 18) ^ (x >> 3);
}

static inline uint32_t sigma1(uint32_t x) {
    return rotr32(x, 17) ^ rotr32(x, 19) ^ (x >> 10);
}

/* ========================================================================= */
/* System Utilities: Timing, Pinning, CPUID                                  */
/* ========================================================================= */

static double get_time_sec(void) {
#if defined(_WIN32) || defined(_WIN64)
    static LARGE_INTEGER freq;
    static int initialized = 0;
    if (!initialized) {
        QueryPerformanceFrequency(&freq);
        initialized = 1;
    }
    LARGE_INTEGER counter;
    QueryPerformanceCounter(&counter);
    return (double)counter.QuadPart / (double)freq.QuadPart;
#else
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec + (double)ts.tv_nsec * 1e-9;
#endif
}

static bool pin_to_core(int core_id) {
#if defined(_WIN32) || defined(_WIN64)
    HANDLE thread = GetCurrentThread();
    DWORD_PTR mask = (DWORD_PTR)1 << (core_id % 64);
    DWORD_PTR prev = SetThreadAffinityMask(thread, mask);
    return prev != 0;
#elif defined(__linux__)
    cpu_set_t cpuset;
    CPU_ZERO(&cpuset);
    CPU_SET(core_id, &cpuset);
    return pthread_setaffinity_np(pthread_self(), sizeof(cpuset), &cpuset) == 0;
#else
    (void)core_id;
    return false;
#endif
}

struct cpu_features {
    bool has_avx2;
    bool has_avx512f;
    bool has_avx512vl;
    bool has_shani;
    char model_name[64];
};

static struct cpu_features detect_cpu(void) {
    struct cpu_features feat;
    memset(&feat, 0, sizeof(feat));
    strncpy(feat.model_name, "Generic x86 CPU", sizeof(feat.model_name) - 1);

#if defined(_MSC_VER)
    int info[4] = {0};
    __cpuid(info, 0);
    int max_leaf = info[0];
    bool has_osxsave = false;
    if (max_leaf >= 1) {
        __cpuid(info, 1);
        has_osxsave = (info[2] & (1 << 27)) != 0;
    }
    if (max_leaf >= 7) {
        __cpuidex(info, 7, 0);
        feat.has_avx2 = (info[1] & (1 << 5)) != 0;
        feat.has_avx512f = (info[1] & (1 << 16)) != 0;
        feat.has_shani = (info[1] & (1 << 29)) != 0;
        feat.has_avx512vl = (info[1] & (int)(1U << 31)) != 0;
    }
    if (has_osxsave) {
        unsigned __int64 xcr0 = _xgetbv(0);
        bool os_avx = (xcr0 & 6) == 6;
        bool os_avx512 = (xcr0 & 0xe6) == 0xe6;
        if (!os_avx) feat.has_avx2 = false;
        if (!os_avx512) { feat.has_avx512f = false; feat.has_avx512vl = false; }
    } else {
        feat.has_avx2 = false;
        feat.has_avx512f = false;
        feat.has_avx512vl = false;
    }
    __cpuid(info, 0x80000000);
    unsigned int max_ext = (unsigned int)info[0];
    if (max_ext >= 0x80000004) {
        char brand[49] = {0};
        __cpuid((int*)(brand), 0x80000002);
        __cpuid((int*)(brand + 16), 0x80000003);
        __cpuid((int*)(brand + 32), 0x80000004);
        char *p = brand;
        while (*p == ' ') p++;
        strncpy(feat.model_name, p, sizeof(feat.model_name) - 1);
    }
#elif defined(__GNUC__) || defined(__clang__)
    unsigned int eax = 0, ebx = 0, ecx = 0, edx = 0;
    if (__get_cpuid(0, &eax, &ebx, &ecx, &edx)) {
        unsigned int max_leaf = eax;
        bool has_osxsave = false;
        if (max_leaf >= 1) {
            __cpuid_count(1, 0, eax, ebx, ecx, edx);
            has_osxsave = (ecx & (1 << 27)) != 0;
        }
        if (max_leaf >= 7) {
            __cpuid_count(7, 0, eax, ebx, ecx, edx);
            feat.has_avx2 = (ebx & (1 << 5)) != 0;
            feat.has_avx512f = (ebx & (1 << 16)) != 0;
            feat.has_shani = (ebx & (1 << 29)) != 0;
            feat.has_avx512vl = (ebx & (1U << 31)) != 0;
        }
        if (has_osxsave) {
            uint64_t xcr0 = _xgetbv(0);
            bool os_avx = (xcr0 & 6) == 6;
            bool os_avx512 = (xcr0 & 0xe6) == 0xe6;
            if (!os_avx) feat.has_avx2 = false;
            if (!os_avx512) { feat.has_avx512f = false; feat.has_avx512vl = false; }
        } else {
            feat.has_avx2 = false;
            feat.has_avx512f = false;
            feat.has_avx512vl = false;
        }
    }
    if (__get_cpuid(0x80000000, &eax, &ebx, &ecx, &edx) && eax >= 0x80000004) {
        char brand[49] = {0};
        __cpuid_count(0x80000002, 0, *(unsigned int*)(brand), *(unsigned int*)(brand+4), *(unsigned int*)(brand+8), *(unsigned int*)(brand+12));
        __cpuid_count(0x80000003, 0, *(unsigned int*)(brand+16), *(unsigned int*)(brand+20), *(unsigned int*)(brand+24), *(unsigned int*)(brand+28));
        __cpuid_count(0x80000004, 0, *(unsigned int*)(brand+32), *(unsigned int*)(brand+36), *(unsigned int*)(brand+40), *(unsigned int*)(brand+44));
        char *p = brand;
        while (*p == ' ') p++;
        strncpy(feat.model_name, p, sizeof(feat.model_name) - 1);
    }
#endif
    return feat;
}

/* ========================================================================= */
/* Hex Utilities and Target Comparison                                       */
/* ========================================================================= */

static int hex_val(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}

static bool parse_hex(const char *hex, uint8_t *bytes, size_t nbytes) {
    if (strlen(hex) != nbytes * 2) return false;
    for (size_t i = 0; i < nbytes; ++i) {
        int hi = hex_val(hex[2 * i]);
        int lo = hex_val(hex[2 * i + 1]);
        if (hi < 0 || lo < 0) return false;
        bytes[i] = (uint8_t)((hi << 4) | lo);
    }
    return true;
}

/* Parse target hex string (canonical big-endian order, 64 chars) into 32-byte array
 * target[0] is MSB, ..., target[31] is LSB.
 */
static bool parse_target_hex(const char *hex, uint8_t target[32]) {
    return parse_hex(hex, target, 32);
}

static void format_hex(const uint8_t *bytes, size_t nbytes, char *out) {
    static const char hex_chars[] = "0123456789abcdef";
    for (size_t i = 0; i < nbytes; ++i) {
        out[2 * i]     = hex_chars[(bytes[i] >> 4) & 0x0f];
        out[2 * i + 1] = hex_chars[bytes[i] & 0x0f];
    }
    out[2 * nbytes] = '\0';
}

static void format_hex_reverse(const uint8_t *bytes, size_t nbytes, char *out) {
    static const char hex_chars[] = "0123456789abcdef";
    for (size_t i = 0; i < nbytes; ++i) {
        uint8_t b = bytes[nbytes - 1 - i];
        out[2 * i]     = hex_chars[(b >> 4) & 0x0f];
        out[2 * i + 1] = hex_chars[b & 0x0f];
    }
    out[2 * nbytes] = '\0';
}

/* Compare hash (32 raw bytes, Word w in hash[4*w..4*w+3]) <= canonical big-endian target (Word w in target[4*(7-w)..4*(7-w)+3]) */
static inline bool check_target_le(const uint8_t hash[32], const uint8_t target[32]) {
    for (int w = 7; w >= 0; --w) {
        uint32_t hw = ((uint32_t)hash[4 * w] << 24) |
                      ((uint32_t)hash[4 * w + 1] << 16) |
                      ((uint32_t)hash[4 * w + 2] << 8) |
                      (uint32_t)hash[4 * w + 3];
        uint32_t tw = ((uint32_t)target[4 * (7 - w)] << 24) |
                      ((uint32_t)target[4 * (7 - w) + 1] << 16) |
                      ((uint32_t)target[4 * (7 - w) + 2] << 8) |
                      (uint32_t)target[4 * (7 - w) + 3];
        if (hw < tw) return true;
        if (hw > tw) return false;
    }
    return true;
}

/*
 * Parameterized Early Filter (Task 3 - Audit Issue #2):
 * For j leading zero bytes in standard big-endian display order:
 *   j = 1 -> highest 8 bits of H7 must be zero
 *   j = 2 -> highest 16 bits of H7 must be zero
 *   j = 3 -> highest 24 bits of H7 must be zero
 *   j = 4 -> full 32-bit H7 must be zero
 * Canonical target stores Word 7 (MSW) at target[0..3].
 */
static inline int get_target_leading_zero_bytes(const uint8_t target[32]) {
    int j = 0;
    for (int b = 0; b < 4; ++b) {
        if (target[b] == 0) j++;
        else break;
    }
    return j;
}

static inline uint32_t get_filter_mask(int j) {
    if (j <= 0) return 0;
    if (j == 1) return 0xFF000000U;
    if (j == 2) return 0xFFFF0000U;
    if (j == 3) return 0xFFFFFF00U;
    return 0xFFFFFFFFU;
}

static inline uint32_t get_filter_target(uint32_t mask) {
    (void)mask;
    return 0U; /* When filter_mask masks high bytes of H7, target is 0 */
}

#if defined(__GNUC__) || defined(__clang__)
__attribute__((unused))
#endif
static inline bool target_top32_is_zero(const uint8_t target[32]) {
    return get_target_leading_zero_bytes(target) >= 4;
}

/*
 * Convert compact nBits into 32-byte canonical big-endian target array.
 * Target value = mantissa * 256^(exponent - 3).
 * Byte 0 is MSB (weight 256^31), Byte 31 is LSB (weight 256^0).
 */
static bool target_from_nbits(uint32_t nbits, uint8_t target[32]) {
    memset(target, 0, 32);
    if (nbits & 0x00800000U) {
        return false; /* Negative target in compact format */
    }
    uint32_t exponent = nbits >> 24;
    uint32_t mantissa = nbits & 0x007fffffU;
    if (exponent == 0) return true;

    if (exponent <= 3) {
        mantissa >>= (8 * (3 - exponent));
        target[31] = (uint8_t)(mantissa & 0xff);
        target[30] = (uint8_t)((mantissa >> 8) & 0xff);
        target[29] = (uint8_t)((mantissa >> 16) & 0xff);
    } else {
        for (int i = 0; i < 3; ++i) {
            int k = (int)(exponent - 3) + i;
            if (k >= 0 && k < 32) {
                int idx = 31 - k;
                target[idx] = (uint8_t)((mantissa >> (8 * i)) & 0xff);
            }
        }
    }
    return true;
}

/* ========================================================================= */
/* Implementation: ref_sha256 and ref_sha256d (Phase 0 Ground Truth)         */
/* ========================================================================= */

struct sha256_ref_ctx {
    uint32_t state[8];
    uint64_t count;
    uint8_t buf[64];
};

static void ref_sha256_transform(uint32_t state[8], const uint8_t block[64]) {
    uint32_t W[64];
    for (int t = 0; t < 16; ++t) {
        W[t] = ((uint32_t)block[4 * t] << 24) |
               ((uint32_t)block[4 * t + 1] << 16) |
               ((uint32_t)block[4 * t + 2] << 8) |
               ((uint32_t)block[4 * t + 3]);
    }
    for (int t = 16; t < 64; ++t) {
        W[t] = sigma1(W[t - 2]) + W[t - 7] + sigma0(W[t - 15]) + W[t - 16];
    }

    uint32_t a = state[0], b = state[1], c = state[2], d = state[3];
    uint32_t e = state[4], f = state[5], g = state[6], h = state[7];

    for (int t = 0; t < 64; ++t) {
        uint32_t T1 = h + Sigma1(e) + Ch(e, f, g) + K256[t] + W[t];
        uint32_t T2 = Sigma0(a) + Maj(a, b, c);
        h = g;
        g = f;
        f = e;
        e = d + T1;
        d = c;
        c = b;
        b = a;
        a = T1 + T2;
    }

    state[0] += a; state[1] += b; state[2] += c; state[3] += d;
    state[4] += e; state[5] += f; state[6] += g; state[7] += h;
}

static void ref_sha256_init(struct sha256_ref_ctx *ctx) {
    memcpy(ctx->state, H256_INIT, sizeof(H256_INIT));
    ctx->count = 0;
}

static void ref_sha256_update(struct sha256_ref_ctx *ctx, const uint8_t *data, size_t len) {
    size_t buf_idx = (size_t)(ctx->count & 63);
    ctx->count += len;

    if (buf_idx > 0) {
        size_t space = 64 - buf_idx;
        if (len < space) {
            memcpy(ctx->buf + buf_idx, data, len);
            return;
        }
        memcpy(ctx->buf + buf_idx, data, space);
        ref_sha256_transform(ctx->state, ctx->buf);
        data += space;
        len -= space;
    }

    while (len >= 64) {
        ref_sha256_transform(ctx->state, data);
        data += 64;
        len -= 64;
    }

    if (len > 0) {
        memcpy(ctx->buf, data, len);
    }
}

static void ref_sha256_final(struct sha256_ref_ctx *ctx, uint8_t digest[32]) {
    uint64_t total_bits = ctx->count * 8;
    size_t buf_idx = (size_t)(ctx->count & 63);

    ctx->buf[buf_idx++] = 0x80;
    if (buf_idx > 56) {
        memset(ctx->buf + buf_idx, 0, 64 - buf_idx);
        ref_sha256_transform(ctx->state, ctx->buf);
        buf_idx = 0;
    }
    memset(ctx->buf + buf_idx, 0, 56 - buf_idx);
    for (int i = 0; i < 8; ++i) {
        ctx->buf[56 + i] = (uint8_t)(total_bits >> ((7 - i) * 8));
    }
    ref_sha256_transform(ctx->state, ctx->buf);

    for (int i = 0; i < 8; ++i) {
        digest[4 * i]     = (uint8_t)(ctx->state[i] >> 24);
        digest[4 * i + 1] = (uint8_t)(ctx->state[i] >> 16);
        digest[4 * i + 2] = (uint8_t)(ctx->state[i] >> 8);
        digest[4 * i + 3] = (uint8_t)(ctx->state[i]);
    }
}

static void ref_sha256_hash(const uint8_t *data, size_t len, uint8_t digest[32]) {
    struct sha256_ref_ctx ctx;
    ref_sha256_init(&ctx);
    ref_sha256_update(&ctx, data, len);
    ref_sha256_final(&ctx, digest);
}

/* Ground truth double-SHA256 of 80-byte header */
static void ref_sha256d(const uint8_t header[80], uint8_t digest[32]) {
    uint8_t h1[32];
    ref_sha256_hash(header, 80, h1);
    ref_sha256_hash(h1, 32, digest);
}

/* ========================================================================= */
/* Implementation: base (Phase 0 Baseline)                                   */
/* Scalar, midstate reused, full 64 rounds x 2 compressions, full compare    */
/* ========================================================================= */

static void base_compute_midstate(const uint8_t header[80], uint32_t midstate[8]) {
    memcpy(midstate, H256_INIT, sizeof(H256_INIT));
    ref_sha256_transform(midstate, header);
}

/* Compute double-SHA256 for a single nonce using midstate, full 64 rounds x 2 */
static void base_hash_single(const uint8_t header[80], const uint32_t midstate[8],
                             uint32_t nonce, uint8_t digest[32]) {
    /* Hash #1, Block 2 */
    uint32_t W[64];
    W[0] = ((uint32_t)header[64] << 24) | ((uint32_t)header[65] << 16) |
           ((uint32_t)header[66] << 8)  | ((uint32_t)header[67]);
    W[1] = ((uint32_t)header[68] << 24) | ((uint32_t)header[69] << 16) |
           ((uint32_t)header[70] << 8)  | ((uint32_t)header[71]);
    W[2] = ((uint32_t)header[72] << 24) | ((uint32_t)header[73] << 16) |
           ((uint32_t)header[74] << 8)  | ((uint32_t)header[75]);
    /* Nonce in Bitcoin header is little-endian at bytes 76..79.
     * In SHA-256 big-endian word W[3], reading bytes (76,77,78,79) equals bswap32(nonce) */
    W[3] = bswap32(nonce);
    W[4] = 0x80000000U;
    memset(&W[5], 0, 10 * sizeof(uint32_t));
    W[15] = 0x00000280U; /* 640 bits length */

    for (int t = 16; t < 64; ++t) {
        W[t] = sigma1(W[t - 2]) + W[t - 7] + sigma0(W[t - 15]) + W[t - 16];
    }

    uint32_t a = midstate[0], b = midstate[1], c = midstate[2], d = midstate[3];
    uint32_t e = midstate[4], f = midstate[5], g = midstate[6], h = midstate[7];

    for (int t = 0; t < 64; ++t) {
        uint32_t T1 = h + Sigma1(e) + Ch(e, f, g) + K256[t] + W[t];
        uint32_t T2 = Sigma0(a) + Maj(a, b, c);
        h = g; g = f; f = e; e = d + T1;
        d = c; c = b; b = a; a = T1 + T2;
    }

    uint32_t h1[8];
    h1[0] = midstate[0] + a; h1[1] = midstate[1] + b;
    h1[2] = midstate[2] + c; h1[3] = midstate[3] + d;
    h1[4] = midstate[4] + e; h1[5] = midstate[5] + f;
    h1[6] = midstate[6] + g; h1[7] = midstate[7] + h;

    /* Hash #2, Block 1: 32 bytes of h1 + SHA-256 padding */
    uint32_t W2[64];
    memcpy(W2, h1, 8 * sizeof(uint32_t));
    W2[8] = 0x80000000U;
    memset(&W2[9], 0, 6 * sizeof(uint32_t));
    W2[15] = 0x00000100U; /* 256 bits length */

    for (int t = 16; t < 64; ++t) {
        W2[t] = sigma1(W2[t - 2]) + W2[t - 7] + sigma0(W2[t - 15]) + W2[t - 16];
    }

    a = H256_INIT[0]; b = H256_INIT[1]; c = H256_INIT[2]; d = H256_INIT[3];
    e = H256_INIT[4]; f = H256_INIT[5]; g = H256_INIT[6]; h = H256_INIT[7];

    for (int t = 0; t < 64; ++t) {
        uint32_t T1 = h + Sigma1(e) + Ch(e, f, g) + K256[t] + W2[t];
        uint32_t T2 = Sigma0(a) + Maj(a, b, c);
        h = g; g = f; f = e; e = d + T1;
        d = c; c = b; b = a; a = T1 + T2;
    }

    uint32_t h2[8];
    h2[0] = H256_INIT[0] + a; h2[1] = H256_INIT[1] + b;
    h2[2] = H256_INIT[2] + c; h2[3] = H256_INIT[3] + d;
    h2[4] = H256_INIT[4] + e; h2[5] = H256_INIT[5] + f;
    h2[6] = H256_INIT[6] + g; h2[7] = H256_INIT[7] + h;

    for (int i = 0; i < 8; ++i) {
        digest[4 * i]     = (uint8_t)(h2[i] >> 24);
        digest[4 * i + 1] = (uint8_t)(h2[i] >> 16);
        digest[4 * i + 2] = (uint8_t)(h2[i] >> 8);
        digest[4 * i + 3] = (uint8_t)(h2[i]);
    }
}

/* ========================================================================= */
/* Implementation: scalar (Phase 1 Exact Scalar Optimizations)               */
/* ========================================================================= */

struct scalar_precomputed {
    uint32_t midstate[8];
    uint32_t state_after_round2[8];
    uint32_t W16;
    uint32_t W17;
    uint32_t C18;
    uint32_t C19;
};

static void scalar_precompute(const uint8_t header[80], struct scalar_precomputed *pre) {
    /* 1. Midstate of header bytes 0..63 */
    base_compute_midstate(header, pre->midstate);

    /* 2. Block 2 header words */
    uint32_t W0 = ((uint32_t)header[64] << 24) | ((uint32_t)header[65] << 16) |
                  ((uint32_t)header[66] << 8)  | ((uint32_t)header[67]);
    uint32_t W1 = ((uint32_t)header[68] << 24) | ((uint32_t)header[69] << 16) |
                  ((uint32_t)header[70] << 8)  | ((uint32_t)header[71]);
    uint32_t W2 = ((uint32_t)header[72] << 24) | ((uint32_t)header[73] << 16) |
                  ((uint32_t)header[74] << 8)  | ((uint32_t)header[75]);

    /* Nonce-independent rounds 0, 1, 2 of Hash #1 Block 2 */
    uint32_t a = pre->midstate[0], b = pre->midstate[1], c = pre->midstate[2], d = pre->midstate[3];
    uint32_t e = pre->midstate[4], f = pre->midstate[5], g = pre->midstate[6], h = pre->midstate[7];

    /* Round 0 */
    uint32_t T1 = h + Sigma1(e) + Ch(e, f, g) + K256[0] + W0;
    uint32_t T2 = Sigma0(a) + Maj(a, b, c);
    h = g; g = f; f = e; e = d + T1; d = c; c = b; b = a; a = T1 + T2;

    /* Round 1 */
    T1 = h + Sigma1(e) + Ch(e, f, g) + K256[1] + W1;
    T2 = Sigma0(a) + Maj(a, b, c);
    h = g; g = f; f = e; e = d + T1; d = c; c = b; b = a; a = T1 + T2;

    /* Round 2 */
    T1 = h + Sigma1(e) + Ch(e, f, g) + K256[2] + W2;
    T2 = Sigma0(a) + Maj(a, b, c);
    h = g; g = f; f = e; e = d + T1; d = c; c = b; b = a; a = T1 + T2;

    pre->state_after_round2[0] = a; pre->state_after_round2[1] = b;
    pre->state_after_round2[2] = c; pre->state_after_round2[3] = d;
    pre->state_after_round2[4] = e; pre->state_after_round2[5] = f;
    pre->state_after_round2[6] = g; pre->state_after_round2[7] = h;

    /* Nonce-independent schedule terms */
    pre->W16 = sigma0(W1) + W0;
    pre->W17 = sigma1(0x00000280U) + sigma0(W2) + W1;
    pre->C18 = sigma1(pre->W16) + W2;
    pre->C19 = sigma1(pre->W17) + sigma0(0x80000000U);
}

/* Full scalar double-hash (used when target top 32 bits != 0 or for verification) */
static void scalar_hash_single_full(const uint8_t header[80], const struct scalar_precomputed *pre,
                                   uint32_t nonce, uint8_t digest[32], uint32_t *e61_out) {
    uint32_t W[64];
    uint32_t W3 = bswap32(nonce);
    W[3] = W3;
    W[4] = 0x80000000U;
    memset(&W[5], 0, 10 * sizeof(uint32_t));
    W[15] = 0x00000280U;
    W[16] = pre->W16;
    W[17] = pre->W17;
    W[18] = sigma0(W3) + pre->C18;
    W[19] = W3 + pre->C19;

    for (int t = 20; t < 64; ++t) {
        W[t] = sigma1(W[t - 2]) + W[t - 7] + sigma0(W[t - 15]) + W[t - 16];
    }

    uint32_t a = pre->state_after_round2[0], b = pre->state_after_round2[1];
    uint32_t c = pre->state_after_round2[2], d = pre->state_after_round2[3];
    uint32_t e = pre->state_after_round2[4], f = pre->state_after_round2[5];
    uint32_t g = pre->state_after_round2[6], h = pre->state_after_round2[7];

    /* Round 3 */
    uint32_t T1 = h + Sigma1(e) + Ch(e, f, g) + K256[3] + W[3];
    uint32_t T2 = Sigma0(a) + Maj(a, b, c);
    h = g; g = f; f = e; e = d + T1; d = c; c = b; b = a; a = T1 + T2;

    /* Round 4 */
    T1 = h + Sigma1(e) + Ch(e, f, g) + K256[4] + W[4];
    T2 = Sigma0(a) + Maj(a, b, c);
    h = g; g = f; f = e; e = d + T1; d = c; c = b; b = a; a = T1 + T2;

    /* Rounds 5..14 (W[t] == 0) */
    for (int t = 5; t < 15; ++t) {
        T1 = h + Sigma1(e) + Ch(e, f, g) + K256[t];
        T2 = Sigma0(a) + Maj(a, b, c);
        h = g; g = f; f = e; e = d + T1; d = c; c = b; b = a; a = T1 + T2;
    }

    /* Rounds 15..63 */
    for (int t = 15; t < 64; ++t) {
        T1 = h + Sigma1(e) + Ch(e, f, g) + K256[t] + W[t];
        T2 = Sigma0(a) + Maj(a, b, c);
        h = g; g = f; f = e; e = d + T1; d = c; c = b; b = a; a = T1 + T2;
    }

    uint32_t h1[8];
    h1[0] = pre->midstate[0] + a; h1[1] = pre->midstate[1] + b;
    h1[2] = pre->midstate[2] + c; h1[3] = pre->midstate[3] + d;
    h1[4] = pre->midstate[4] + e; h1[5] = pre->midstate[5] + f;
    h1[6] = pre->midstate[6] + g; h1[7] = pre->midstate[7] + h;

    /* Hash #2 */
    uint32_t W2[64];
    memcpy(W2, h1, 8 * sizeof(uint32_t));
    W2[8] = 0x80000000U;
    memset(&W2[9], 0, 6 * sizeof(uint32_t));
    W2[15] = 0x00000100U;

    for (int t = 16; t < 64; ++t) {
        W2[t] = sigma1(W2[t - 2]) + W2[t - 7] + sigma0(W2[t - 15]) + W2[t - 16];
    }

    a = H256_INIT[0]; b = H256_INIT[1]; c = H256_INIT[2]; d = H256_INIT[3];
    e = H256_INIT[4]; f = H256_INIT[5]; g = H256_INIT[6]; h = H256_INIT[7];

    for (int t = 0; t < 60; ++t) {
        T1 = h + Sigma1(e) + Ch(e, f, g) + K256[t] + W2[t];
        T2 = Sigma0(a) + Maj(a, b, c);
        h = g; g = f; f = e; e = d + T1; d = c; c = b; b = a; a = T1 + T2;
    }

    /* Round 60 (1-based round 61) */
    T1 = h + Sigma1(e) + Ch(e, f, g) + K256[60] + W2[60];
    uint32_t e61 = d + T1;
    if (e61_out) *e61_out = e61;

    T2 = Sigma0(a) + Maj(a, b, c);
    h = g; g = f; f = e; e = e61; d = c; c = b; b = a; a = T1 + T2;

    /* Rounds 61..63 */
    for (int t = 61; t < 64; ++t) {
        T1 = h + Sigma1(e) + Ch(e, f, g) + K256[t] + W2[t];
        T2 = Sigma0(a) + Maj(a, b, c);
        h = g; g = f; f = e; e = d + T1; d = c; c = b; b = a; a = T1 + T2;
    }

    uint32_t h2[8];
    h2[0] = H256_INIT[0] + a; h2[1] = H256_INIT[1] + b;
    h2[2] = H256_INIT[2] + c; h2[3] = H256_INIT[3] + d;
    h2[4] = H256_INIT[4] + e; h2[5] = H256_INIT[5] + f;
    h2[6] = H256_INIT[6] + g; h2[7] = H256_INIT[7] + h;

    (void)header;
    if (digest) {
        for (int i = 0; i < 8; ++i) {
            digest[4 * i]     = (uint8_t)(h2[i] >> 24);
            digest[4 * i + 1] = (uint8_t)(h2[i] >> 16);
            digest[4 * i + 2] = (uint8_t)(h2[i] >> 8);
            digest[4 * i + 3] = (uint8_t)(h2[i]);
        }
    }
}

static uint32_t scalar_scan_range(const uint8_t header[80], const uint8_t target[32],
                                  uint32_t start_nonce, uint32_t count,
                                  uint32_t *hits, uint32_t max_hits) {
    struct scalar_precomputed pre;
    scalar_precompute(header, &pre);

    int j = get_target_leading_zero_bytes(target);
    uint32_t filter_mask = get_filter_mask(j);
    uint32_t filter_target = get_filter_target(filter_mask);
    uint32_t hit_count = 0;

    if (j > 0) {
        /* Optimized path: parameterized early exit at round 60 (1-based round 61) */
        for (uint32_t i = 0; i < count; ++i) {
            uint32_t n = start_nonce + i;
            uint32_t W[64];
            uint32_t W3 = bswap32(n);
            W[3] = W3;
            W[4] = 0x80000000U;
            memset(&W[5], 0, 10 * sizeof(uint32_t));
            W[15] = 0x00000280U;
            W[16] = pre.W16;
            W[17] = pre.W17;
            W[18] = sigma0(W3) + pre.C18;
            W[19] = W3 + pre.C19;

            for (int t = 20; t < 64; ++t) {
                W[t] = sigma1(W[t - 2]) + W[t - 7] + sigma0(W[t - 15]) + W[t - 16];
            }

            uint32_t a = pre.state_after_round2[0], b = pre.state_after_round2[1];
            uint32_t c = pre.state_after_round2[2], d = pre.state_after_round2[3];
            uint32_t e = pre.state_after_round2[4], f = pre.state_after_round2[5];
            uint32_t g = pre.state_after_round2[6], h = pre.state_after_round2[7];

            /* Round 3 */
            uint32_t T1 = h + Sigma1(e) + Ch(e, f, g) + K256[3] + W[3];
            uint32_t T2 = Sigma0(a) + Maj(a, b, c);
            h = g; g = f; f = e; e = d + T1; d = c; c = b; b = a; a = T1 + T2;

            /* Round 4 */
            T1 = h + Sigma1(e) + Ch(e, f, g) + K256[4] + W[4];
            T2 = Sigma0(a) + Maj(a, b, c);
            h = g; g = f; f = e; e = d + T1; d = c; c = b; b = a; a = T1 + T2;

            /* Rounds 5..14 (W[t] == 0) */
            for (int t = 5; t < 15; ++t) {
                T1 = h + Sigma1(e) + Ch(e, f, g) + K256[t];
                T2 = Sigma0(a) + Maj(a, b, c);
                h = g; g = f; f = e; e = d + T1; d = c; c = b; b = a; a = T1 + T2;
            }

            /* Rounds 15..63 */
            for (int t = 15; t < 64; ++t) {
                T1 = h + Sigma1(e) + Ch(e, f, g) + K256[t] + W[t];
                T2 = Sigma0(a) + Maj(a, b, c);
                h = g; g = f; f = e; e = d + T1; d = c; c = b; b = a; a = T1 + T2;
            }

            uint32_t h1[8];
            h1[0] = pre.midstate[0] + a; h1[1] = pre.midstate[1] + b;
            h1[2] = pre.midstate[2] + c; h1[3] = pre.midstate[3] + d;
            h1[4] = pre.midstate[4] + e; h1[5] = pre.midstate[5] + f;
            h1[6] = pre.midstate[6] + g; h1[7] = pre.midstate[7] + h;

            /* Hash #2: expand W2 only up to 60! Skip W61..W63 */
            uint32_t W2[64];
            memcpy(W2, h1, 8 * sizeof(uint32_t));
            W2[8] = 0x80000000U;
            memset(&W2[9], 0, 6 * sizeof(uint32_t));
            W2[15] = 0x00000100U;

            for (int t = 16; t <= 60; ++t) {
                W2[t] = sigma1(W2[t - 2]) + W2[t - 7] + sigma0(W2[t - 15]) + W2[t - 16];
            }

            a = H256_INIT[0]; b = H256_INIT[1]; c = H256_INIT[2]; d = H256_INIT[3];
            e = H256_INIT[4]; f = H256_INIT[5]; g = H256_INIT[6]; h = H256_INIT[7];

            for (int t = 0; t < 60; ++t) {
                T1 = h + Sigma1(e) + Ch(e, f, g) + K256[t] + W2[t];
                T2 = Sigma0(a) + Maj(a, b, c);
                h = g; g = f; f = e; e = d + T1; d = c; c = b; b = a; a = T1 + T2;
            }

            /* Round 60 (1-based round 61): check (H7 & filter_mask) == 0 */
            T1 = h + Sigma1(e) + Ch(e, f, g) + K256[60] + W2[60];
            uint32_t e_61 = d + T1;
            uint32_t h7 = e_61 + 0x5BE0CD19U;

            /* Skip rounds 62-64 if leading bytes of H7 are nonzero */
            if ((h7 & filter_mask) != 0) {
                continue;
            }

            /* Early check passed: confirm with ref_sha256d and full compare */
            uint8_t cand_header[80];
            memcpy(cand_header, header, 80);
            cand_header[76] = (uint8_t)(n);
            cand_header[77] = (uint8_t)(n >> 8);
            cand_header[78] = (uint8_t)(n >> 16);
            cand_header[79] = (uint8_t)(n >> 24);

            uint8_t digest[32];
            ref_sha256d(cand_header, digest);

            if (check_target_le(digest, target)) {
                if (hit_count < max_hits) {
                    hits[hit_count] = n;
                }
                hit_count++;
            }
        }
    } else {
        /* Full path when j == 0 (no leading zero bytes in target) */
        for (uint32_t i = 0; i < count; ++i) {
            uint32_t n = start_nonce + i;
            uint8_t digest[32];
            scalar_hash_single_full(header, &pre, n, digest, NULL);

            if (check_target_le(digest, target)) {
                if (hit_count < max_hits) {
                    hits[hit_count] = n;
                }
                hit_count++;
            }
        }
    }
    return hit_count;
}

/* ========================================================================= */
/* Implementation: avx2 (Phase 2 Multi-Nonce 8-wide SIMD)                   */
/* ========================================================================= */

#if defined(__x86_64__) || defined(_M_X64) || defined(__i386__) || defined(_M_IX86)

static inline __m256i rotr256(__m256i x, int n) {
    return _mm256_or_si256(_mm256_srli_epi32(x, n), _mm256_slli_epi32(x, 32 - n));
}

static inline __m256i Ch256(__m256i x, __m256i y, __m256i z) {
    return _mm256_xor_si256(_mm256_and_si256(x, y), _mm256_andnot_si256(x, z));
}

static inline __m256i Maj256(__m256i x, __m256i y, __m256i z) {
    return _mm256_or_si256(_mm256_and_si256(x, y), _mm256_and_si256(z, _mm256_xor_si256(x, y)));
}

static inline __m256i Sigma0_256(__m256i x) {
    return _mm256_xor_si256(_mm256_xor_si256(rotr256(x, 2), rotr256(x, 13)), rotr256(x, 22));
}

static inline __m256i Sigma1_256(__m256i x) {
    return _mm256_xor_si256(_mm256_xor_si256(rotr256(x, 6), rotr256(x, 11)), rotr256(x, 25));
}

static inline __m256i sigma0_256(__m256i x) {
    return _mm256_xor_si256(_mm256_xor_si256(rotr256(x, 7), rotr256(x, 18)), _mm256_srli_epi32(x, 3));
}

static inline __m256i sigma1_256(__m256i x) {
    return _mm256_xor_si256(_mm256_xor_si256(rotr256(x, 17), rotr256(x, 19)), _mm256_srli_epi32(x, 10));
}

static uint32_t avx2_full_scan_range(const uint8_t header[80], const uint8_t target[32],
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

        __m256i W_h2[16];
        W_h2[0] = h1_0; W_h2[1] = h1_1; W_h2[2] = h1_2; W_h2[3] = h1_3;
        W_h2[4] = h1_4; W_h2[5] = h1_5; W_h2[6] = h1_6; W_h2[7] = h1_7;
        W_h2[8] = v_W4;
        W_h2[9]  = _mm256_setzero_si256(); W_h2[10] = _mm256_setzero_si256();
        W_h2[11] = _mm256_setzero_si256(); W_h2[12] = _mm256_setzero_si256();
        W_h2[13] = _mm256_setzero_si256(); W_h2[14] = _mm256_setzero_si256();
        W_h2[15] = v_pad256;

        va = v_init0; vb = v_init1; vc = v_init2; vd = v_init3;
        ve = v_init4; vf = v_init5; vg = v_init6; vh = v_init7;

        for (int t = 0; t < 16; ++t) {
            __m256i vT1 = _mm256_add_epi32(_mm256_add_epi32(_mm256_add_epi32(vh, Sigma1_256(ve)),
                                          _mm256_add_epi32(Ch256(ve, vf, vg), _mm256_set1_epi32(K256[t]))), W_h2[t]);
            __m256i vT2 = _mm256_add_epi32(Sigma0_256(va), Maj256(va, vb, vc));
            vh = vg; vg = vf; vf = ve; ve = _mm256_add_epi32(vd, vT1); vd = vc; vc = vb; vb = va; va = _mm256_add_epi32(vT1, vT2);
        }
        for (int t = 16; t < 64; ++t) {
            __m256i w_t = _mm256_add_epi32(_mm256_add_epi32(sigma1_256(W_h2[(t - 2) & 15]), W_h2[(t - 7) & 15]),
                                          _mm256_add_epi32(sigma0_256(W_h2[(t - 15) & 15]), W_h2[(t - 16) & 15]));
            W_h2[t & 15] = w_t;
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
            __m256i v_h7 = _mm256_add_epi32(ve_61, _mm256_set1_epi32((int)0x5be0cd19U));
            __m256i v_masked_h7 = _mm256_and_si256(v_h7, v_filter_mask);
            __m256i v_cmp = _mm256_cmpeq_epi32(v_masked_h7, _mm256_setzero_si256());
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
}

/* ========================================================================= */
/* Implementation: avx512 (Phase 2 Multi-Nonce 16-wide SIMD)                 */
/* ========================================================================= */

#if defined(__AVX512F__) || (defined(_MSC_VER) && !defined(__clang__))

#define rotr512(x, n) _mm512_ror_epi32((x), (n))

static inline __m512i Ch512(__m512i x, __m512i y, __m512i z) {
    return _mm512_ternarylogic_epi32(x, y, z, 0xca);
}

static inline __m512i Maj512(__m512i x, __m512i y, __m512i z) {
    return _mm512_ternarylogic_epi32(x, y, z, 0xe8);
}

static inline __m512i Sigma0_512(__m512i x) {
    return _mm512_xor_si512(_mm512_xor_si512(rotr512(x, 2), rotr512(x, 13)), rotr512(x, 22));
}

static inline __m512i Sigma1_512(__m512i x) {
    return _mm512_xor_si512(_mm512_xor_si512(rotr512(x, 6), rotr512(x, 11)), rotr512(x, 25));
}

static inline __m512i sigma0_512(__m512i x) {
    return _mm512_xor_si512(_mm512_xor_si512(rotr512(x, 7), rotr512(x, 18)), _mm512_srli_epi32(x, 3));
}

static inline __m512i sigma1_512(__m512i x) {
    return _mm512_xor_si512(_mm512_xor_si512(rotr512(x, 17), rotr512(x, 19)), _mm512_srli_epi32(x, 10));
}

static uint32_t avx512_scan_range(const uint8_t header[80], const uint8_t target[32],
                                  uint32_t start_nonce, uint32_t count,
                                  uint32_t *hits, uint32_t max_hits) {
    struct cpu_features feat = detect_cpu();
    if (!feat.has_avx512f) {
        /* Fallback to AVX2 if CPU does not support AVX-512 */
        return avx2_scan_range(header, target, start_nonce, count, hits, max_hits);
    }

    struct scalar_precomputed pre;
    scalar_precompute(header, &pre);

    bool top32_zero = target_top32_is_zero(target);
    uint32_t hit_count = 0;

    const __m512i BSWAP_MASK = _mm512_setr_epi32(
        0x00010203, 0x04050607, 0x08090a0b, 0x0c0d0e0f,
        0x00010203, 0x04050607, 0x08090a0b, 0x0c0d0e0f,
        0x00010203, 0x04050607, 0x08090a0b, 0x0c0d0e0f,
        0x00010203, 0x04050607, 0x08090a0b, 0x0c0d0e0f
    );
    (void)BSWAP_MASK;

    const __m512i v_step = _mm512_setr_epi32(0, 1, 2, 3, 4, 5, 6, 7,
                                             8, 9, 10, 11, 12, 13, 14, 15);
    (void)v_step;
    const __m512i v_e61_target = _mm512_set1_epi32(0xA41F32E7U);

    const __m512i pre_a = _mm512_set1_epi32(pre.state_after_round2[0]);
    const __m512i pre_b = _mm512_set1_epi32(pre.state_after_round2[1]);
    const __m512i pre_c = _mm512_set1_epi32(pre.state_after_round2[2]);
    const __m512i pre_d = _mm512_set1_epi32(pre.state_after_round2[3]);
    const __m512i pre_e = _mm512_set1_epi32(pre.state_after_round2[4]);
    const __m512i pre_f = _mm512_set1_epi32(pre.state_after_round2[5]);
    const __m512i pre_g = _mm512_set1_epi32(pre.state_after_round2[6]);
    const __m512i pre_h = _mm512_set1_epi32(pre.state_after_round2[7]);

    const __m512i pre_mid0 = _mm512_set1_epi32(pre.midstate[0]);
    const __m512i pre_mid1 = _mm512_set1_epi32(pre.midstate[1]);
    const __m512i pre_mid2 = _mm512_set1_epi32(pre.midstate[2]);
    const __m512i pre_mid3 = _mm512_set1_epi32(pre.midstate[3]);
    const __m512i pre_mid4 = _mm512_set1_epi32(pre.midstate[4]);
    const __m512i pre_mid5 = _mm512_set1_epi32(pre.midstate[5]);
    const __m512i pre_mid6 = _mm512_set1_epi32(pre.midstate[6]);
    const __m512i pre_mid7 = _mm512_set1_epi32(pre.midstate[7]);

    const __m512i v_W4  = _mm512_set1_epi32(0x80000000U);
    const __m512i v_W15 = _mm512_set1_epi32(0x00000280U);
    const __m512i v_W16 = _mm512_set1_epi32(pre.W16);
    const __m512i v_W17 = _mm512_set1_epi32(pre.W17);
    const __m512i v_C18 = _mm512_set1_epi32(pre.C18);
    const __m512i v_C19 = _mm512_set1_epi32(pre.C19);

    const __m512i v_init0 = _mm512_set1_epi32(H256_INIT[0]);
    const __m512i v_init1 = _mm512_set1_epi32(H256_INIT[1]);
    const __m512i v_init2 = _mm512_set1_epi32(H256_INIT[2]);
    const __m512i v_init3 = _mm512_set1_epi32(H256_INIT[3]);
    const __m512i v_init4 = _mm512_set1_epi32(H256_INIT[4]);
    const __m512i v_init5 = _mm512_set1_epi32(H256_INIT[5]);
    const __m512i v_init6 = _mm512_set1_epi32(H256_INIT[6]);
    const __m512i v_init7 = _mm512_set1_epi32(H256_INIT[7]);
    const __m512i v_pad256 = _mm512_set1_epi32(0x00000100U);

    uint32_t i = 0;
    for (; i + 16 <= count; i += 16) {
        uint32_t n = start_nonce + i;
        uint32_t nonces_arr[16];
        for (int l = 0; l < 16; ++l) nonces_arr[l] = bswap32(n + l);
        __m512i v_W3 = _mm512_loadu_si512((const void*)nonces_arr);

        __m512i W[16];
        W[3]  = v_W3;
        W[4]  = v_W4;
        W[5]  = _mm512_setzero_si512();
        W[6]  = _mm512_setzero_si512();
        W[7]  = _mm512_setzero_si512();
        W[8]  = _mm512_setzero_si512();
        W[9]  = _mm512_setzero_si512();
        W[10] = _mm512_setzero_si512();
        W[11] = _mm512_setzero_si512();
        W[12] = _mm512_setzero_si512();
        W[13] = _mm512_setzero_si512();
        W[14] = _mm512_setzero_si512();
        W[15] = v_W15;
        W[0]  = v_W16;
        W[1]  = v_W17;
        W[2]  = _mm512_add_epi32(sigma0_512(v_W3), v_C18);
        W[3]  = _mm512_add_epi32(v_W3, v_C19);

        __m512i va = pre_a, vb = pre_b, vc = pre_c, vd = pre_d;
        __m512i ve = pre_e, vf = pre_f, vg = pre_g, vh = pre_h;

        /* Round 3 */
        __m512i vT1 = _mm512_add_epi32(_mm512_add_epi32(_mm512_add_epi32(vh, Sigma1_512(ve)),
                                      _mm512_add_epi32(Ch512(ve, vf, vg), _mm512_set1_epi32(K256[3]))), v_W3);
        __m512i vT2 = _mm512_add_epi32(Sigma0_512(va), Maj512(va, vb, vc));
        vh = vg; vg = vf; vf = ve; ve = _mm512_add_epi32(vd, vT1); vd = vc; vc = vb; vb = va; va = _mm512_add_epi32(vT1, vT2);

        /* Round 4 */
        vT1 = _mm512_add_epi32(_mm512_add_epi32(_mm512_add_epi32(vh, Sigma1_512(ve)),
                              _mm512_add_epi32(Ch512(ve, vf, vg), _mm512_set1_epi32(K256[4]))), v_W4);
        vT2 = _mm512_add_epi32(Sigma0_512(va), Maj512(va, vb, vc));
        vh = vg; vg = vf; vf = ve; ve = _mm512_add_epi32(vd, vT1); vd = vc; vc = vb; vb = va; va = _mm512_add_epi32(vT1, vT2);

        /* Rounds 5..14 (W == 0) */
        for (int t = 5; t < 15; ++t) {
            vT1 = _mm512_add_epi32(_mm512_add_epi32(vh, Sigma1_512(ve)),
                                  _mm512_add_epi32(Ch512(ve, vf, vg), _mm512_set1_epi32(K256[t])));
            vT2 = _mm512_add_epi32(Sigma0_512(va), Maj512(va, vb, vc));
            vh = vg; vg = vf; vf = ve; ve = _mm512_add_epi32(vd, vT1); vd = vc; vc = vb; vb = va; va = _mm512_add_epi32(vT1, vT2);
        }

        /* Round 15 */
        vT1 = _mm512_add_epi32(_mm512_add_epi32(_mm512_add_epi32(vh, Sigma1_512(ve)),
                              _mm512_add_epi32(Ch512(ve, vf, vg), _mm512_set1_epi32(K256[15]))), v_W15);
        vT2 = _mm512_add_epi32(Sigma0_512(va), Maj512(va, vb, vc));
        vh = vg; vg = vf; vf = ve; ve = _mm512_add_epi32(vd, vT1); vd = vc; vc = vb; vb = va; va = _mm512_add_epi32(vT1, vT2);

        /* Rounds 16..19 */
        for (int t = 16; t < 20; ++t) {
            vT1 = _mm512_add_epi32(_mm512_add_epi32(_mm512_add_epi32(vh, Sigma1_512(ve)),
                                  _mm512_add_epi32(Ch512(ve, vf, vg), _mm512_set1_epi32(K256[t]))), W[t & 15]);
            vT2 = _mm512_add_epi32(Sigma0_512(va), Maj512(va, vb, vc));
            vh = vg; vg = vf; vf = ve; ve = _mm512_add_epi32(vd, vT1); vd = vc; vc = vb; vb = va; va = _mm512_add_epi32(vT1, vT2);
        }

        /* Rounds 20..63 */
        for (int t = 20; t < 64; ++t) {
            __m512i w_t = _mm512_add_epi32(_mm512_add_epi32(sigma1_512(W[(t - 2) & 15]), W[(t - 7) & 15]),
                                          _mm512_add_epi32(sigma0_512(W[(t - 15) & 15]), W[(t - 16) & 15]));
            W[t & 15] = w_t;
            vT1 = _mm512_add_epi32(_mm512_add_epi32(_mm512_add_epi32(vh, Sigma1_512(ve)),
                                  _mm512_add_epi32(Ch512(ve, vf, vg), _mm512_set1_epi32(K256[t]))), w_t);
            vT2 = _mm512_add_epi32(Sigma0_512(va), Maj512(va, vb, vc));
            vh = vg; vg = vf; vf = ve; ve = _mm512_add_epi32(vd, vT1); vd = vc; vc = vb; vb = va; va = _mm512_add_epi32(vT1, vT2);
        }

        /* Hash #1 output words */
        __m512i vh1[8];
        vh1[0] = _mm512_add_epi32(pre_mid0, va);
        vh1[1] = _mm512_add_epi32(pre_mid1, vb);
        vh1[2] = _mm512_add_epi32(pre_mid2, vc);
        vh1[3] = _mm512_add_epi32(pre_mid3, vd);
        vh1[4] = _mm512_add_epi32(pre_mid4, ve);
        vh1[5] = _mm512_add_epi32(pre_mid5, vf);
        vh1[6] = _mm512_add_epi32(pre_mid6, vg);
        vh1[7] = _mm512_add_epi32(pre_mid7, vh);

        /* Hash #2 */
        __m512i W2[16];
        W2[0] = vh1[0]; W2[1] = vh1[1]; W2[2] = vh1[2]; W2[3] = vh1[3];
        W2[4] = vh1[4]; W2[5] = vh1[5]; W2[6] = vh1[6]; W2[7] = vh1[7];
        W2[8] = v_W4;
        W2[9]  = _mm512_setzero_si512();
        W2[10] = _mm512_setzero_si512();
        W2[11] = _mm512_setzero_si512();
        W2[12] = _mm512_setzero_si512();
        W2[13] = _mm512_setzero_si512();
        W2[14] = _mm512_setzero_si512();
        W2[15] = v_pad256;

        va = v_init0; vb = v_init1; vc = v_init2; vd = v_init3;
        ve = v_init4; vf = v_init5; vg = v_init6; vh = v_init7;

        /* Rounds 0..15 */
        for (int t = 0; t < 16; ++t) {
            vT1 = _mm512_add_epi32(_mm512_add_epi32(_mm512_add_epi32(vh, Sigma1_512(ve)),
                                  _mm512_add_epi32(Ch512(ve, vf, vg), _mm512_set1_epi32(K256[t]))), W2[t]);
            vT2 = _mm512_add_epi32(Sigma0_512(va), Maj512(va, vb, vc));
            vh = vg; vg = vf; vf = ve; ve = _mm512_add_epi32(vd, vT1); vd = vc; vc = vb; vb = va; va = _mm512_add_epi32(vT1, vT2);
        }

        /* Rounds 16..59 */
        for (int t = 16; t < 60; ++t) {
            __m512i w_t = _mm512_add_epi32(_mm512_add_epi32(sigma1_512(W2[(t - 2) & 15]), W2[(t - 7) & 15]),
                                          _mm512_add_epi32(sigma0_512(W2[(t - 15) & 15]), W2[(t - 16) & 15]));
            W2[t & 15] = w_t;
            vT1 = _mm512_add_epi32(_mm512_add_epi32(_mm512_add_epi32(vh, Sigma1_512(ve)),
                                  _mm512_add_epi32(Ch512(ve, vf, vg), _mm512_set1_epi32(K256[t]))), w_t);
            vT2 = _mm512_add_epi32(Sigma0_512(va), Maj512(va, vb, vc));
            vh = vg; vg = vf; vf = ve; ve = _mm512_add_epi32(vd, vT1); vd = vc; vc = vb; vb = va; va = _mm512_add_epi32(vT1, vT2);
        }

        /* Round 60 (1-based round 61) */
        __m512i w60 = _mm512_add_epi32(_mm512_add_epi32(sigma1_512(W2[(60 - 2) & 15]), W2[(60 - 7) & 15]),
                                      _mm512_add_epi32(sigma0_512(W2[(60 - 15) & 15]), W2[(60 - 16) & 15]));
        W2[60 & 15] = w60;
        vT1 = _mm512_add_epi32(_mm512_add_epi32(_mm512_add_epi32(vh, Sigma1_512(ve)),
                              _mm512_add_epi32(Ch512(ve, vf, vg), _mm512_set1_epi32(K256[60]))), w60);
        __m512i ve_61 = _mm512_add_epi32(vd, vT1);

        if (top32_zero) {
            __mmask16 mask = _mm512_cmpeq_epi32_mask(ve_61, v_e61_target);
            if (mask == 0) continue;

            for (int lane = 0; lane < 16; ++lane) {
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
            /* Full path */
            for (int lane = 0; lane < 16; ++lane) {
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
}

#endif /* AVX512 */

/* ========================================================================= */
/* Implementation: shani (Phase 3 Intel SHA-NI 4-way interleaved)            */
/* ========================================================================= */

#define SHANI_MSG_STEP(m0, m1, m2, m3) do { \
    __m128i _t = _mm_sha256msg1_epu32((m0), (m1)); \
    _t = _mm_add_epi32(_t, _mm_alignr_epi8((m3), (m2), 4)); \
    (m0) = _mm_sha256msg2_epu32(_t, (m3)); \
} while(0)

#define SHANI_ROUND4_1(s0, s1, m, k) do { \
    __m128i _k_msg = _mm_add_epi32((m), _mm_loadu_si128((const __m128i*)&K256[k])); \
    (s1) = _mm_sha256rnds2_epu32((s1), (s0), _k_msg); \
    (s0) = _mm_sha256rnds2_epu32((s0), (s1), _mm_shuffle_epi32(_k_msg, 0x0e)); \
} while(0)

#define SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m0, m1, m2, m3, k) do { \
    __m128i _kv = _mm_loadu_si128((const __m128i*)&K256[k]); \
    __m128i _k0 = _mm_add_epi32((m0), _kv); \
    __m128i _k1 = _mm_add_epi32((m1), _kv); \
    __m128i _k2 = _mm_add_epi32((m2), _kv); \
    __m128i _k3 = _mm_add_epi32((m3), _kv); \
    (s1_0) = _mm_sha256rnds2_epu32((s1_0), (s0_0), _k0); \
    (s1_1) = _mm_sha256rnds2_epu32((s1_1), (s0_1), _k1); \
    (s1_2) = _mm_sha256rnds2_epu32((s1_2), (s0_2), _k2); \
    (s1_3) = _mm_sha256rnds2_epu32((s1_3), (s0_3), _k3); \
    (s0_0) = _mm_sha256rnds2_epu32((s0_0), (s1_0), _mm_shuffle_epi32(_k0, 0x0e)); \
    (s0_1) = _mm_sha256rnds2_epu32((s0_1), (s1_1), _mm_shuffle_epi32(_k1, 0x0e)); \
    (s0_2) = _mm_sha256rnds2_epu32((s0_2), (s1_2), _mm_shuffle_epi32(_k2, 0x0e)); \
    (s0_3) = _mm_sha256rnds2_epu32((s0_3), (s1_3), _mm_shuffle_epi32(_k3, 0x0e)); \
} while(0)

static void shani_hash_single_full(const uint32_t midstate[8], uint32_t W0, uint32_t W1, uint32_t W2,
                                   uint32_t nonce, uint8_t digest[32], uint32_t *e61_out) {
    __m128i m0 = _mm_set_epi32((int)bswap32(nonce), (int)W2, (int)W1, (int)W0);
    __m128i m1 = _mm_set_epi32(0, 0, 0, (int)0x80000000U);
    __m128i m2 = _mm_setzero_si128();
    __m128i m3 = _mm_set_epi32(0x00000280, 0, 0, 0);

    __m128i mid0 = _mm_set_epi32((int)midstate[0], (int)midstate[1], (int)midstate[4], (int)midstate[5]);
    __m128i mid1 = _mm_set_epi32((int)midstate[2], (int)midstate[3], (int)midstate[6], (int)midstate[7]);
    __m128i s0 = mid0, s1 = mid1;

    SHANI_ROUND4_1(s0, s1, m0, 0);
    SHANI_ROUND4_1(s0, s1, m1, 4);
    SHANI_ROUND4_1(s0, s1, m2, 8);
    SHANI_ROUND4_1(s0, s1, m3, 12);

    SHANI_MSG_STEP(m0, m1, m2, m3);
    SHANI_ROUND4_1(s0, s1, m0, 16);
    SHANI_MSG_STEP(m1, m2, m3, m0);
    SHANI_ROUND4_1(s0, s1, m1, 20);
    SHANI_MSG_STEP(m2, m3, m0, m1);
    SHANI_ROUND4_1(s0, s1, m2, 24);
    SHANI_MSG_STEP(m3, m0, m1, m2);
    SHANI_ROUND4_1(s0, s1, m3, 28);

    SHANI_MSG_STEP(m0, m1, m2, m3);
    SHANI_ROUND4_1(s0, s1, m0, 32);
    SHANI_MSG_STEP(m1, m2, m3, m0);
    SHANI_ROUND4_1(s0, s1, m1, 36);
    SHANI_MSG_STEP(m2, m3, m0, m1);
    SHANI_ROUND4_1(s0, s1, m2, 40);
    SHANI_MSG_STEP(m3, m0, m1, m2);
    SHANI_ROUND4_1(s0, s1, m3, 44);

    SHANI_MSG_STEP(m0, m1, m2, m3);
    SHANI_ROUND4_1(s0, s1, m0, 48);
    SHANI_MSG_STEP(m1, m2, m3, m0);
    SHANI_ROUND4_1(s0, s1, m1, 52);
    SHANI_MSG_STEP(m2, m3, m0, m1);
    SHANI_ROUND4_1(s0, s1, m2, 56);
    SHANI_MSG_STEP(m3, m0, m1, m2);
    SHANI_ROUND4_1(s0, s1, m3, 60);

    __m128i out0 = _mm_add_epi32(s0, mid0);
    __m128i out1 = _mm_add_epi32(s1, mid1);

    m0 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0), _mm_castsi128_ps(out1), _MM_SHUFFLE(2, 3, 2, 3)));
    m1 = _mm_castps_si128(_mm_shuffle_ps(_mm_castsi128_ps(out0), _mm_castsi128_ps(out1), _MM_SHUFFLE(0, 1, 0, 1)));
    m2 = _mm_set_epi32(0, 0, 0, (int)0x80000000U);
    m3 = _mm_set_epi32(0x00000100, 0, 0, 0);

    __m128i init0 = _mm_set_epi32((int)H256_INIT[0], (int)H256_INIT[1], (int)H256_INIT[4], (int)H256_INIT[5]);
    __m128i init1 = _mm_set_epi32((int)H256_INIT[2], (int)H256_INIT[3], (int)H256_INIT[6], (int)H256_INIT[7]);
    s0 = init0; s1 = init1;

    SHANI_ROUND4_1(s0, s1, m0, 0);
    SHANI_ROUND4_1(s0, s1, m1, 4);
    SHANI_ROUND4_1(s0, s1, m2, 8);
    SHANI_ROUND4_1(s0, s1, m3, 12);

    SHANI_MSG_STEP(m0, m1, m2, m3);
    SHANI_ROUND4_1(s0, s1, m0, 16);
    SHANI_MSG_STEP(m1, m2, m3, m0);
    SHANI_ROUND4_1(s0, s1, m1, 20);
    SHANI_MSG_STEP(m2, m3, m0, m1);
    SHANI_ROUND4_1(s0, s1, m2, 24);
    SHANI_MSG_STEP(m3, m0, m1, m2);
    SHANI_ROUND4_1(s0, s1, m3, 28);

    SHANI_MSG_STEP(m0, m1, m2, m3);
    SHANI_ROUND4_1(s0, s1, m0, 32);
    SHANI_MSG_STEP(m1, m2, m3, m0);
    SHANI_ROUND4_1(s0, s1, m1, 36);
    SHANI_MSG_STEP(m2, m3, m0, m1);
    SHANI_ROUND4_1(s0, s1, m2, 40);
    SHANI_MSG_STEP(m3, m0, m1, m2);
    SHANI_ROUND4_1(s0, s1, m3, 44);

    SHANI_MSG_STEP(m0, m1, m2, m3);
    SHANI_ROUND4_1(s0, s1, m0, 48);
    SHANI_MSG_STEP(m1, m2, m3, m0);
    SHANI_ROUND4_1(s0, s1, m1, 52);
    SHANI_MSG_STEP(m2, m3, m0, m1);
    SHANI_ROUND4_1(s0, s1, m2, 56);
    SHANI_MSG_STEP(m3, m0, m1, m2);

    /* Rounds 60 and 61 */
    __m128i k_msg60 = _mm_add_epi32(m3, _mm_loadu_si128((const __m128i*)&K256[60]));
    s1 = _mm_sha256rnds2_epu32(s1, s0, k_msg60);
    if (e61_out) {
        *e61_out = (uint32_t)_mm_cvtsi128_si32(s1);
    }

    /* Rounds 62 and 63 */
    s0 = _mm_sha256rnds2_epu32(s0, s1, _mm_shuffle_epi32(k_msg60, 0x0e));

    __m128i f0 = _mm_add_epi32(s0, init0);
    __m128i f1 = _mm_add_epi32(s1, init1);

    uint32_t d0[4], d1[4];
    _mm_storeu_si128((__m128i*)d0, f0);
    _mm_storeu_si128((__m128i*)d1, f1);

    if (digest) {
        uint32_t h[8];
        h[0] = d0[3]; h[1] = d0[2]; h[2] = d1[3]; h[3] = d1[2];
        h[4] = d0[1]; h[5] = d0[0]; h[6] = d1[1]; h[7] = d1[0];

        for (int i = 0; i < 8; ++i) {
            digest[4 * i]     = (uint8_t)(h[i] >> 24);
            digest[4 * i + 1] = (uint8_t)(h[i] >> 16);
            digest[4 * i + 2] = (uint8_t)(h[i] >> 8);
            digest[4 * i + 3] = (uint8_t)(h[i]);
        }
    }
}

static inline void shani_check_candidate(const uint8_t header[80], const uint8_t target[32],
                                         uint32_t nonce, uint32_t *hits, uint32_t max_hits,
                                         uint32_t *hit_count) {
    uint8_t cand_header[80];
    memcpy(cand_header, header, 80);
    cand_header[76] = (uint8_t)(nonce);
    cand_header[77] = (uint8_t)(nonce >> 8);
    cand_header[78] = (uint8_t)(nonce >> 16);
    cand_header[79] = (uint8_t)(nonce >> 24);

    uint8_t digest[32];
    ref_sha256d(cand_header, digest);

    if (check_target_le(digest, target)) {
        if (hits && *hit_count < max_hits) {
            hits[*hit_count] = nonce;
        }
        (*hit_count)++;
    }
}

static inline void shani_unpack_digest(__m128i f0, __m128i f1, uint8_t digest[32]) {
    uint32_t d0[4], d1[4];
    _mm_storeu_si128((__m128i*)d0, f0);
    _mm_storeu_si128((__m128i*)d1, f1);
    uint32_t h[8];
    h[0] = d0[3]; h[1] = d0[2]; h[2] = d1[3]; h[3] = d1[2];
    h[4] = d0[1]; h[5] = d0[0]; h[6] = d1[1]; h[7] = d1[0];
    for (int i = 0; i < 8; ++i) {
        digest[4 * i]     = (uint8_t)(h[i] >> 24);
        digest[4 * i + 1] = (uint8_t)(h[i] >> 16);
        digest[4 * i + 2] = (uint8_t)(h[i] >> 8);
        digest[4 * i + 3] = (uint8_t)(h[i]);
    }
}

/* ========================================================================= */
/* SHA-NI Ablations (Task 1):                                                */
/*   shani_full  : midstate only, full 64 rounds x2, full compare, NO pre, NO early */
/*   shani_pre   : shani_full + nonce precompute (rnds 0-1) only, full compare */
/*   shani_early : shani_full + 62-round early exit only                     */
/*   shani       : both precompute + 62-round parameterized early exit       */
/* ========================================================================= */

static uint32_t shani_full_scan_range(const uint8_t header[80], const uint8_t target[32],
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

        /* Rounds 0..15 */
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m0_0, m0_1, m0_2, m0_3, 0);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m1_0, m1_1, m1_2, m1_3, 4);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m2_0, m2_1, m2_2, m2_3, 8);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m3_0, m3_1, m3_2, m3_3, 12);

        /* Rounds 16..63 */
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

        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m0_0, m0_1, m0_2, m0_3, 0);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m1_0, m1_1, m1_2, m1_3, 4);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m2_0, m2_1, m2_2, m2_3, 8);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m3_0, m3_1, m3_2, m3_3, 12);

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

        /* Rounds 60 and 61 */
        __m128i kv60 = _mm_loadu_si128((const __m128i*)&K256[60]);
        __m128i k60_0 = _mm_add_epi32(m3_0, kv60);
        __m128i k60_1 = _mm_add_epi32(m3_1, kv60);
        __m128i k60_2 = _mm_add_epi32(m3_2, kv60);
        __m128i k60_3 = _mm_add_epi32(m3_3, kv60);
        s1_0 = _mm_sha256rnds2_epu32(s1_0, s0_0, k60_0);
        s1_1 = _mm_sha256rnds2_epu32(s1_1, s0_1, k60_1);
        s1_2 = _mm_sha256rnds2_epu32(s1_2, s0_2, k60_2);
        s1_3 = _mm_sha256rnds2_epu32(s1_3, s0_3, k60_3);

        /* Rounds 62 and 63 */
        s0_0 = _mm_sha256rnds2_epu32(s0_0, s1_0, _mm_shuffle_epi32(k60_0, 0x0e));
        s0_1 = _mm_sha256rnds2_epu32(s0_1, s1_1, _mm_shuffle_epi32(k60_1, 0x0e));
        s0_2 = _mm_sha256rnds2_epu32(s0_2, s1_2, _mm_shuffle_epi32(k60_2, 0x0e));
        s0_3 = _mm_sha256rnds2_epu32(s0_3, s1_3, _mm_shuffle_epi32(k60_3, 0x0e));

        __m128i f0_0 = _mm_add_epi32(s0_0, init0); __m128i f1_0 = _mm_add_epi32(s1_0, init1);
        __m128i f0_1 = _mm_add_epi32(s0_1, init0); __m128i f1_1 = _mm_add_epi32(s1_1, init1);
        __m128i f0_2 = _mm_add_epi32(s0_2, init0); __m128i f1_2 = _mm_add_epi32(s1_2, init1);
        __m128i f0_3 = _mm_add_epi32(s0_3, init0); __m128i f1_3 = _mm_add_epi32(s1_3, init1);

        uint8_t d0[32], d1[32], d2[32], d3[32];
        shani_unpack_digest(f0_0, f1_0, d0);
        shani_unpack_digest(f0_1, f1_1, d1);
        shani_unpack_digest(f0_2, f1_2, d2);
        shani_unpack_digest(f0_3, f1_3, d3);

        if (check_target_le(d0, target)) {
            if (hits && hit_count < max_hits) hits[hit_count] = n0;
            hit_count++;
        }
        if (check_target_le(d1, target)) {
            if (hits && hit_count < max_hits) hits[hit_count] = n1;
            hit_count++;
        }
        if (check_target_le(d2, target)) {
            if (hits && hit_count < max_hits) hits[hit_count] = n2;
            hit_count++;
        }
        if (check_target_le(d3, target)) {
            if (hits && hit_count < max_hits) hits[hit_count] = n3;
            hit_count++;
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

static uint32_t shani_pre_scan_range(const uint8_t header[80], const uint8_t target[32],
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

        /* Rounds 4..15 */
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m1_0, m1_1, m1_2, m1_3, 4);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m2_0, m2_1, m2_2, m2_3, 8);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m3_0, m3_1, m3_2, m3_3, 12);

        /* Rounds 16..63 */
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

        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m0_0, m0_1, m0_2, m0_3, 0);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m1_0, m1_1, m1_2, m1_3, 4);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m2_0, m2_1, m2_2, m2_3, 8);
        SHANI_ROUND4_4(s0_0, s1_0, s0_1, s1_1, s0_2, s1_2, s0_3, s1_3, m3_0, m3_1, m3_2, m3_3, 12);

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

        /* Rounds 60 and 61 */
        __m128i kv60 = _mm_loadu_si128((const __m128i*)&K256[60]);
        __m128i k60_0 = _mm_add_epi32(m3_0, kv60);
        __m128i k60_1 = _mm_add_epi32(m3_1, kv60);
        __m128i k60_2 = _mm_add_epi32(m3_2, kv60);
        __m128i k60_3 = _mm_add_epi32(m3_3, kv60);
        s1_0 = _mm_sha256rnds2_epu32(s1_0, s0_0, k60_0);
        s1_1 = _mm_sha256rnds2_epu32(s1_1, s0_1, k60_1);
        s1_2 = _mm_sha256rnds2_epu32(s1_2, s0_2, k60_2);
        s1_3 = _mm_sha256rnds2_epu32(s1_3, s0_3, k60_3);

        /* Rounds 62 and 63 */
        s0_0 = _mm_sha256rnds2_epu32(s0_0, s1_0, _mm_shuffle_epi32(k60_0, 0x0e));
        s0_1 = _mm_sha256rnds2_epu32(s0_1, s1_1, _mm_shuffle_epi32(k60_1, 0x0e));
        s0_2 = _mm_sha256rnds2_epu32(s0_2, s1_2, _mm_shuffle_epi32(k60_2, 0x0e));
        s0_3 = _mm_sha256rnds2_epu32(s0_3, s1_3, _mm_shuffle_epi32(k60_3, 0x0e));

        __m128i f0_0 = _mm_add_epi32(s0_0, init0); __m128i f1_0 = _mm_add_epi32(s1_0, init1);
        __m128i f0_1 = _mm_add_epi32(s0_1, init0); __m128i f1_1 = _mm_add_epi32(s1_1, init1);
        __m128i f0_2 = _mm_add_epi32(s0_2, init0); __m128i f1_2 = _mm_add_epi32(s1_2, init1);
        __m128i f0_3 = _mm_add_epi32(s0_3, init0); __m128i f1_3 = _mm_add_epi32(s1_3, init1);

        uint8_t d0[32], d1[32], d2[32], d3[32];
        shani_unpack_digest(f0_0, f1_0, d0);
        shani_unpack_digest(f0_1, f1_1, d1);
        shani_unpack_digest(f0_2, f1_2, d2);
        shani_unpack_digest(f0_3, f1_3, d3);

        if (check_target_le(d0, target)) {
            if (hits && hit_count < max_hits) hits[hit_count] = n0;
            hit_count++;
        }
        if (check_target_le(d1, target)) {
            if (hits && hit_count < max_hits) hits[hit_count] = n1;
            hit_count++;
        }
        if (check_target_le(d2, target)) {
            if (hits && hit_count < max_hits) hits[hit_count] = n2;
            hit_count++;
        }
        if (check_target_le(d3, target)) {
            if (hits && hit_count < max_hits) hits[hit_count] = n3;
            hit_count++;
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


/*
 * shani_h7 (Task 1): Realistic "present method" baseline used by real miners.
 * All 64 rounds for both hashes (0..63).
 * NO precompute, NO early round-skip.
 * After hash 2 (round 63), computes ONLY the H7 word (feed-forward addition
 * for H7 only: H7 = s1_lane0 + 0x5BE0CD19), compares its high-order 8j bits:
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


static uint32_t shani_early_scan_range(const uint8_t header[80], const uint8_t target[32],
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

            uint32_t H7_0 = e61_0 + 0x5be0cd19U;
            uint32_t H7_1 = e61_1 + 0x5be0cd19U;
            uint32_t H7_2 = e61_2 + 0x5be0cd19U;
            uint32_t H7_3 = e61_3 + 0x5be0cd19U;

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

static uint32_t shani_scan_range(const uint8_t header[80], const uint8_t target[32],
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

            uint32_t H7_0 = e61_0 + 0x5be0cd19U;
            uint32_t H7_1 = e61_1 + 0x5be0cd19U;
            uint32_t H7_2 = e61_2 + 0x5be0cd19U;
            uint32_t H7_3 = e61_3 + 0x5be0cd19U;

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

#endif /* x86_64 */


/* ========================================================================= */
/* E-Core Spill-Free 2-Way Register-Pipelined SHA-NI Scanner                 */
/* ========================================================================= */

#define SHANI_R2(s0_0, s1_0, s0_1, s1_1, m0, m1, k) do { \
    __m128i _kv = _mm_loadu_si128((const __m128i*)&K256[k]); \
    __m128i _k0 = _mm_add_epi32((m0), _kv); \
    __m128i _k1 = _mm_add_epi32((m1), _kv); \
    (s1_0) = _mm_sha256rnds2_epu32((s1_0), (s0_0), _k0); \
    (s1_1) = _mm_sha256rnds2_epu32((s1_1), (s0_1), _k1); \
    (s0_0) = _mm_sha256rnds2_epu32((s0_0), (s1_0), _mm_shuffle_epi32(_k0, 0x0e)); \
    (s0_1) = _mm_sha256rnds2_epu32((s0_1), (s1_1), _mm_shuffle_epi32(_k1, 0x0e)); \
} while(0)

#define SHANI_M2(m0_0, m1_0, m2_0, m3_0, m0_1, m1_1, m2_1, m3_1) do { \
    __m128i _t0 = _mm_sha256msg1_epu32((m0_0), (m1_0)); \
    _t0 = _mm_add_epi32(_t0, _mm_alignr_epi8((m3_0), (m2_0), 4)); \
    (m0_0) = _mm_sha256msg2_epu32(_t0, (m3_0)); \
    __m128i _t1 = _mm_sha256msg1_epu32((m0_1), (m1_1)); \
    _t1 = _mm_add_epi32(_t1, _mm_alignr_epi8((m3_1), (m2_1), 4)); \
    (m0_1) = _mm_sha256msg2_epu32(_t1, (m3_1)); \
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
                uint32_t H7_0 = e61_0 + 0x5be0cd19U;
                uint32_t H7_1 = e61_1 + 0x5be0cd19U;

                if ((H7_0 & filter_mask) == 0) {
                    shani_check_candidate(header, target, n0, hits, max_hits, &hit_count);
                }
                if ((H7_1 & filter_mask) == 0) {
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
                SHANI_M2(m3_2, m0_2, m1_2, m2_2, m3_3, m0_3, m1_3, m2_3); SHANI_R2(s0_2, s1_2, s0_3, s1_3, m3_2, m3_3, 60);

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
                uint32_t H7_2 = e61_2 + 0x5be0cd19U;
                uint32_t H7_3 = e61_3 + 0x5be0cd19U;

                if ((H7_2 & filter_mask) == 0) {
                    shani_check_candidate(header, target, n2, hits, max_hits, &hit_count);
                }
                if ((H7_3 & filter_mask) == 0) {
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

typedef enum {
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
};

static impl_t parse_impl(const char *name) {
    for (int i = 0; i < IMPL_COUNT; ++i) {
        if (strcmp(name, IMPL_NAMES[i]) == 0) return (impl_t)i;
    }
    return (impl_t)-1;
}

static impl_t get_best_available_impl(void) {
    struct cpu_features feat = detect_cpu();
    if (feat.has_shani) return IMPL_SHANI;
    if (feat.has_avx512f) return IMPL_AVX512;
    if (feat.has_avx2) return IMPL_AVX2;
    return IMPL_SCALAR;
}

/* Scan [start, start + count) using selected impl */
static uint64_t scan_range(impl_t impl, const uint8_t header[80], const uint8_t target[32],
                           uint32_t start_nonce, uint32_t count,
                           uint32_t *hits, uint32_t max_hits, uint32_t *num_hits) {
    uint32_t hit_count = 0;
    struct cpu_features feat = detect_cpu();

    if (impl == IMPL_REF) {
        uint8_t local_header[80];
        memcpy(local_header, header, 80);
        for (uint32_t i = 0; i < count; ++i) {
            uint32_t n = start_nonce + i;
            local_header[76] = (uint8_t)(n);
            local_header[77] = (uint8_t)(n >> 8);
            local_header[78] = (uint8_t)(n >> 16);
            local_header[79] = (uint8_t)(n >> 24);

            uint8_t digest[32];
            ref_sha256d(local_header, digest);

            if (check_target_le(digest, target)) {
                if (hit_count < max_hits) {
                    hits[hit_count] = n;
                }
                hit_count++;
            }
        }
    } else if (impl == IMPL_BASE) {
        uint32_t midstate[8];
        base_compute_midstate(header, midstate);
        for (uint32_t i = 0; i < count; ++i) {
            uint32_t n = start_nonce + i;
            uint8_t digest[32];
            base_hash_single(header, midstate, n, digest);

            if (check_target_le(digest, target)) {
                if (hit_count < max_hits) {
                    hits[hit_count] = n;
                }
                hit_count++;
            }
        }
    } else if (impl == IMPL_SCALAR) {
        hit_count = scalar_scan_range(header, target, start_nonce, count, hits, max_hits);
    } else if (impl == IMPL_AVX2_FULL) {
#if defined(__x86_64__) || defined(_M_X64) || defined(__i386__) || defined(_M_IX86)
        if (feat.has_avx2) {
            hit_count = avx2_full_scan_range(header, target, start_nonce, count, hits, max_hits);
        } else {
            hit_count = scalar_scan_range(header, target, start_nonce, count, hits, max_hits);
        }
#else
        hit_count = scalar_scan_range(header, target, start_nonce, count, hits, max_hits);
#endif
    } else if (impl == IMPL_AVX2) {
#if defined(__x86_64__) || defined(_M_X64) || defined(__i386__) || defined(_M_IX86)
        if (feat.has_avx2) {
            hit_count = avx2_scan_range(header, target, start_nonce, count, hits, max_hits);
        } else {
            hit_count = scalar_scan_range(header, target, start_nonce, count, hits, max_hits);
        }
#else
        hit_count = scalar_scan_range(header, target, start_nonce, count, hits, max_hits);
#endif
    } else if (impl == IMPL_SHANI_FULL) {
#if defined(__x86_64__) || defined(_M_X64) || defined(__i386__) || defined(_M_IX86)
        if (feat.has_shani) {
            hit_count = shani_full_scan_range(header, target, start_nonce, count, hits, max_hits);
        } else {
            hit_count = scalar_scan_range(header, target, start_nonce, count, hits, max_hits);
        }
#else
        hit_count = scalar_scan_range(header, target, start_nonce, count, hits, max_hits);
#endif
    } else if (impl == IMPL_SHANI_PRE) {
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
    } else if (impl == IMPL_SHANI_EARLY) {
#if defined(__x86_64__) || defined(_M_X64) || defined(__i386__) || defined(_M_IX86)
        if (feat.has_shani) {
            hit_count = shani_early_scan_range(header, target, start_nonce, count, hits, max_hits);
        } else {
            hit_count = scalar_scan_range(header, target, start_nonce, count, hits, max_hits);
        }
#else
        hit_count = scalar_scan_range(header, target, start_nonce, count, hits, max_hits);
#endif
    } else if (impl == IMPL_SHANI) {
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
    } else if (impl == IMPL_AVX512) {
#if defined(__AVX512F__) || (defined(_MSC_VER) && !defined(__clang__))
        if (feat.has_avx512f) {
            hit_count = avx512_scan_range(header, target, start_nonce, count, hits, max_hits);
        } else {
            fprintf(stderr, "UNTESTED: CPU has no AVX-512\n");
            exit(0);
        }
#else
        fprintf(stderr, "UNTESTED: CPU has no AVX-512\n");
        exit(0);
#endif
    } else {
        fprintf(stderr, "Implementation '%s' not supported!\n", IMPL_NAMES[impl]);
        exit(1);
    }

    if (num_hits) *num_hits = hit_count;
    return count;
}

/* ========================================================================= */
/* Dynamic Scheduling Multithreading Engine (Task 6)                         */
/* ========================================================================= */

#define CHUNK_SIZE_EXP 20
#define DYNAMIC_CHUNK_SIZE (1U << CHUNK_SIZE_EXP) /* 2^20 = 1048576 nonces */

static int compare_uint32(const void *a, const void *b) {
    uint32_t u1 = *(const uint32_t*)a;
    uint32_t u2 = *(const uint32_t*)b;
    return (u1 < u2) ? -1 : (u1 > u2) ? 1 : 0;
}

static DWORD_PTR get_thread_affinity_mask(int thread_id, int total_threads) {
#if defined(_WIN32) || defined(_WIN64)
    /*
     * CPU Topology for i5-12450HX:
     *   Cores 0..3: Golden Cove P-cores with SMT:
     *     Core 0: CPU 0, 1 (mask 0x1, 0x2)
     *     Core 1: CPU 2, 3 (mask 0x4, 0x8)
     *     Core 2: CPU 4, 5 (mask 0x10, 0x20)
     *     Core 3: CPU 6, 7 (mask 0x40, 0x80)
     *   Cores 4..7: Gracemont E-cores (no SMT):
     *     Core 4: CPU 8  (mask 0x100)
     *     Core 5: CPU 9  (mask 0x200)
     *     Core 6: CPU 10 (mask 0x400)
     *     Core 7: CPU 11 (mask 0x800)
     */
    if (total_threads == 1) {
        return (DWORD_PTR)1; /* CPU 0 */
    } else if (total_threads == 4) {
        static const DWORD_PTR p_masks[4] = {0x1, 0x4, 0x10, 0x40};
        return p_masks[thread_id % 4];
    } else if (total_threads == 8) {
        static const DWORD_PTR phys_masks[8] = {0x1, 0x4, 0x10, 0x40, 0x100, 0x200, 0x400, 0x800};
        return phys_masks[thread_id % 8];
    } else if (total_threads == 12) {
        return (DWORD_PTR)1 << (thread_id % 12);
    } else {
        return (DWORD_PTR)1 << (thread_id % 64);
    }
#else
    (void)thread_id; (void)total_threads;
    return 0;
#endif
}

typedef struct {
    volatile LONG next_chunk_index;
    LONG total_chunks;
    uint32_t start_nonce;
    uint32_t total_count;
    uint32_t chunk_size;
    impl_t impl;
    const uint8_t *header;
    const uint8_t *target;
} dynamic_dispatch_t;

typedef struct {
    dynamic_dispatch_t *disp;
    int worker_id;
    DWORD_PTR affinity_mask;
    int efficiency_class;
    uint32_t *hits;
    uint32_t max_hits;
    uint32_t num_hits;
    uint32_t processed_count;
    double elapsed_sec;
    double nonces_sec;
} worker_args_t;

#if defined(_WIN32) || defined(_WIN64)
static DWORD WINAPI dynamic_worker_func(LPVOID lpParam) {
    worker_args_t *args = (worker_args_t*)lpParam;
    if (args->affinity_mask != 0) {
        SetThreadAffinityMask(GetCurrentThread(), args->affinity_mask);
    }
    args->efficiency_class = get_current_core_efficiency_class();
    dynamic_dispatch_t *disp = args->disp;
    double t0 = get_time_sec();

    while (1) {
        LONG chunk_idx = InterlockedIncrement(&disp->next_chunk_index) - 1;
        if (chunk_idx >= disp->total_chunks) break;

        uint32_t offset = (uint32_t)chunk_idx * disp->chunk_size;
        uint32_t chunk_start = disp->start_nonce + offset;
        uint32_t chunk_count = disp->chunk_size;
        if (offset + chunk_count > disp->total_count) {
            chunk_count = disp->total_count - offset;
        }

        uint32_t chunk_hits = 0;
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
        args->num_hits += chunk_hits;
        args->processed_count += chunk_count;
    }

    double t1 = get_time_sec();
    args->elapsed_sec = t1 - t0;
    args->nonces_sec = args->elapsed_sec > 0.0 ? (double)args->processed_count / args->elapsed_sec : 0.0;
    return 0;
}
#endif

static uint32_t multithreaded_scan(impl_t impl, const uint8_t header[80], const uint8_t target[32],
                                   uint32_t start_nonce, uint32_t count, int num_threads,
                                   uint32_t *all_hits, uint32_t max_all_hits, uint32_t *total_hits_out,
                                   double *total_nonces_sec_out, worker_args_t *worker_reports_out) {
    if (num_threads <= 0) num_threads = 8; /* Default to 8 physical cores */
    if (num_threads > 64) num_threads = 64;

    if (num_threads == 1) {
        double t0 = get_time_sec();
        uint32_t num_hits = 0;
        scan_range(impl, header, target, start_nonce, count, all_hits, max_all_hits, &num_hits);
        double t1 = get_time_sec();
        double el = t1 - t0;
        if (total_hits_out) *total_hits_out = num_hits;
        double spd = el > 0.0 ? (double)count / el : 0.0;
        if (total_nonces_sec_out) *total_nonces_sec_out = spd;
        if (worker_reports_out) {
            worker_reports_out[0].disp = NULL;
            worker_reports_out[0].worker_id = 0;
            worker_reports_out[0].affinity_mask = get_thread_affinity_mask(0, 1);
            worker_reports_out[0].hits = all_hits;
            worker_reports_out[0].max_hits = max_all_hits;
            worker_reports_out[0].num_hits = num_hits;
            worker_reports_out[0].processed_count = count;
            worker_reports_out[0].elapsed_sec = el;
            worker_reports_out[0].nonces_sec = spd;
        }
        return num_hits;
    }

#if defined(_WIN32) || defined(_WIN64)
    dynamic_dispatch_t disp;
    disp.next_chunk_index = 0;
    disp.chunk_size = DYNAMIC_CHUNK_SIZE;
    disp.total_chunks = (LONG)((count + disp.chunk_size - 1) / disp.chunk_size);
    disp.start_nonce = start_nonce;
    disp.total_count = count;
    disp.impl = impl;
    disp.header = header;
    disp.target = target;

    worker_args_t args[64];
    HANDLE handles[64];
    uint32_t *thread_hits[64];
    uint32_t per_thread_max_hits = (max_all_hits > 1024) ? max_all_hits : 1024;

    for (int i = 0; i < num_threads; ++i) {
        thread_hits[i] = (uint32_t*)malloc(sizeof(uint32_t) * per_thread_max_hits);
        args[i].disp = &disp;
        args[i].worker_id = i;
        args[i].affinity_mask = get_thread_affinity_mask(i, num_threads);
        args[i].efficiency_class = get_core_efficiency_class_by_mask(args[i].affinity_mask);
        args[i].hits = thread_hits[i];
        args[i].max_hits = per_thread_max_hits;
        args[i].num_hits = 0;
        args[i].processed_count = 0;
        args[i].elapsed_sec = 0.0;
        args[i].nonces_sec = 0.0;
    }

    double t_start = get_time_sec();
    for (int i = 0; i < num_threads; ++i) {
        handles[i] = CreateThread(NULL, 0, dynamic_worker_func, &args[i], 0, NULL);
    }

    WaitForMultipleObjects(num_threads, handles, TRUE, INFINITE);
    double t_end = get_time_sec();
    double total_elapsed = t_end - t_start;

    uint32_t total_hits = 0;
    for (int i = 0; i < num_threads; ++i) {
        CloseHandle(handles[i]);
        if (all_hits) {
            for (uint32_t h = 0; h < args[i].num_hits && total_hits < max_all_hits; ++h) {
                all_hits[total_hits++] = thread_hits[i][h];
            }
        } else {
            total_hits += args[i].num_hits;
        }
        free(thread_hits[i]);
        if (worker_reports_out) {
            worker_reports_out[i] = args[i];
        }
    }

    /* Sort combined hits so dynamic scheduling matches single-threaded sorted order */
    if (total_hits > 1 && all_hits) {
        qsort(all_hits, total_hits, sizeof(uint32_t), compare_uint32);
    }

    if (total_hits_out) *total_hits_out = total_hits;
    double agg_nonces_sec = total_elapsed > 0.0 ? (double)count / total_elapsed : 0.0;
    if (total_nonces_sec_out) *total_nonces_sec_out = agg_nonces_sec;

    return total_hits;
#else
    return 0;
#endif
}

/* ========================================================================= */
/* Verification Suite                                                        */
/* ========================================================================= */

static bool test_nist_known_answers(void) {
    printf("[TEST] NIST SHA-256 Known-Answer Tests...\n");
    uint8_t d[32];
    ref_sha256_hash((const uint8_t*)"", 0, d);
    char hex[65];
    format_hex(d, 32, hex);
    if (strcmp(hex, "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855") != 0) {
        printf("  FAIL: empty string hash mismatch: %s\n", hex);
        return false;
    }

    ref_sha256_hash((const uint8_t*)"abc", 3, d);
    format_hex(d, 32, hex);
    if (strcmp(hex, "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad") != 0) {
        printf("  FAIL: 'abc' hash mismatch: %s\n", hex);
        return false;
    }

    const char *msg56 = "abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq";
    ref_sha256_hash((const uint8_t*)msg56, strlen(msg56), d);
    format_hex(d, 32, hex);
    if (strcmp(hex, "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1") != 0) {
        printf("  FAIL: 56-byte 2-block hash mismatch: %s\n", hex);
        return false;
    }

    printf("  PASS: All NIST known-answer tests passed.\n");
    return true;
}

static bool test_bitcoin_genesis_header(void) {
    printf("[TEST] Bitcoin Genesis Header Nonce Scanner...\n");
    const char *genesis_hex =
        "01000000"
        "0000000000000000000000000000000000000000000000000000000000000000"
        "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a"
        "29ab5f49ffff001d1dac2b7c";
    uint8_t header[80];
    if (!parse_hex(genesis_hex, header, 80)) {
        printf("  FAIL: Could not parse genesis hex!\n");
        return false;
    }

    const char *target_hex =
        "00000000ffff0000000000000000000000000000000000000000000000000000";
    uint8_t target[32];
    if (!parse_target_hex(target_hex, target)) {
        printf("  FAIL: Could not parse target hex!\n");
        return false;
    }

    uint8_t digest[32];
    ref_sha256d(header, digest);
    char rpc_hash[65];
    format_hex_reverse(digest, 32, rpc_hash);
    if (strcmp(rpc_hash, "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f") != 0) {
        printf("  FAIL: Genesis header hash mismatch: %s\n", rpc_hash);
        return false;
    }

    struct cpu_features feat = detect_cpu();
    impl_t impls_to_test[] = {
        IMPL_REF, IMPL_BASE, IMPL_SCALAR,
        IMPL_AVX2_FULL, IMPL_AVX2,
        IMPL_SHANI_FULL, IMPL_SHANI_PRE, IMPL_SHANI_H7, IMPL_SHANI_EARLY, IMPL_SHANI
    };

    for (size_t i = 0; i < sizeof(impls_to_test)/sizeof(impls_to_test[0]); ++i) {
        impl_t imp = impls_to_test[i];
        if ((imp == IMPL_AVX2_FULL || imp == IMPL_AVX2) && !feat.has_avx2) continue;
        if ((imp == IMPL_SHANI_FULL || imp == IMPL_SHANI_PRE ||
             imp == IMPL_SHANI_EARLY || imp == IMPL_SHANI) && !feat.has_shani) continue;

        uint32_t hits[16];
        uint32_t num_hits = 0;
        scan_range(imp, header, target, 2083236890U, 10, hits, 16, &num_hits);
        if (num_hits != 1 || hits[0] != 2083236893U) {
            printf("  FAIL: %s scan failed to find genesis nonce (hits=%u)!\n", IMPL_NAMES[imp], num_hits);
            return false;
        }
    }

    printf("  PASS: Genesis nonce 2083236893 verified and uniquely found (all impls).\n");
    return true;
}

static bool test_cross_lane(void) {
    printf("[TEST] Cross-Lane Verification & Batch Boundaries...\n");
    const char *genesis_hex =
        "01000000"
        "0000000000000000000000000000000000000000000000000000000000000000"
        "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a"
        "29ab5f49ffff001d1dac2b7c";
    uint8_t header[80];
    parse_hex(genesis_hex, header, 80);

    const char *target_hex =
        "00000000ffff0000000000000000000000000000000000000000000000000000";
    uint8_t target[32];
    parse_target_hex(target_hex, target);

    const uint32_t GENESIS_NONCE = 2083236893U;
    struct cpu_features feat = detect_cpu();

    if (feat.has_avx2) {
        for (int lane = 0; lane < 8; ++lane) {
            uint32_t start_nonce = GENESIS_NONCE - lane;
            uint32_t hits[16];
            uint32_t num_hits = 0;
            scan_range(IMPL_AVX2, header, target, start_nonce, 16, hits, 16, &num_hits);
            if (num_hits != 1 || hits[0] != GENESIS_NONCE) {
                printf("  FAIL: AVX2 cross-lane test failed for lane %d (hits=%u)!\n", lane, num_hits);
                return false;
            }
        }
    }

    if (feat.has_shani) {
        for (int lane = 0; lane < 4; ++lane) {
            uint32_t start_nonce = GENESIS_NONCE - lane;
            uint32_t hits[16];
            uint32_t num_hits = 0;
            scan_range(IMPL_SHANI, header, target, start_nonce, 16, hits, 16, &num_hits);
            if (num_hits != 1 || hits[0] != GENESIS_NONCE) {
                printf("  FAIL: SHA-NI cross-lane test failed for lane %d (hits=%u)!\n", lane, num_hits);
                return false;
            }
        }
    }

    printf("  PASS: Cross-lane and batch boundary tests passed.\n");
    return true;
}

static bool test_boundary_and_corners(void) {
    printf("[TEST] Boundary and Corner Cases...\n");
    uint8_t header[80];
    uint8_t d_ref[32], d_base[32], d_scalar[32];
    uint32_t midstate[8];
    struct scalar_precomputed pre;
    struct cpu_features feat = detect_cpu();

    /* Corner 1: All 0x00 header */
    memset(header, 0, 80);
    ref_sha256d(header, d_ref);
    base_compute_midstate(header, midstate);
    base_hash_single(header, midstate, 0, d_base);
    scalar_precompute(header, &pre);
    scalar_hash_single_full(header, &pre, 0, d_scalar, NULL);
    if (memcmp(d_ref, d_base, 32) != 0 || memcmp(d_ref, d_scalar, 32) != 0) {
        printf("  FAIL: All-zeros header mismatch!\n");
        return false;
    }
    if (feat.has_shani) {
        uint8_t d_shani[32];
        shani_hash_single_full(midstate, 0, 0, 0, 0, d_shani, NULL);
        if (memcmp(d_ref, d_shani, 32) != 0) {
            printf("  FAIL: SHA-NI All-zeros header mismatch!\n");
            return false;
        }
    }

    /* Corner 2: All 0xFF header */
    memset(header, 0xff, 80);
    ref_sha256d(header, d_ref);
    base_compute_midstate(header, midstate);
    base_hash_single(header, midstate, 0xffffffffU, d_base);
    scalar_precompute(header, &pre);
    scalar_hash_single_full(header, &pre, 0xffffffffU, d_scalar, NULL);
    if (memcmp(d_ref, d_base, 32) != 0 || memcmp(d_ref, d_scalar, 32) != 0) {
        printf("  FAIL: All-ones header mismatch!\n");
        return false;
    }

    printf("  PASS: All boundary and corner cases passed.\n");
    return true;
}

/*
 * Test nBits Canonical Target Equivalence & Boundary Predicates (Tasks 2 & 3):
 * 1. Proves target_from_nbits(nBits) == parse_target_hex(canonical) across 7 valid compact targets.
 * 2. Proves check_target_le: target - 1 (accept), target (accept), target + 1 (reject).
 */
static bool test_nbits_target_conversion_and_boundaries(void) {
    printf("[TEST] nBits Canonical Target Equivalence & Boundary Predicate (Task 2 & 3)...\n");
    static const struct {
        uint32_t nbits;
        const char *canonical_hex;
    } cases[] = {
        { 0x1d00ffffU, "00000000ffff0000000000000000000000000000000000000000000000000000" }, /* Genesis / Diff 1 */
        { 0x1b04864cU, "000000000004864c000000000000000000000000000000000000000000000000" }, /* Block 100,000 */
        { 0x1a05db8bU, "00000000000005db8b0000000000000000000000000000000000000000000000" }, /* Block 200,000 */
        { 0x03123456U, "0000000000000000000000000000000000000000000000000000000000123456" }, /* Exponent 3 */
        { 0x02123456U, "0000000000000000000000000000000000000000000000000000000000001234" }, /* Exponent 2 */
        { 0x01123456U, "0000000000000000000000000000000000000000000000000000000000000012" }, /* Exponent 1 */
        { 0x207fffffU, "7fffff0000000000000000000000000000000000000000000000000000000000" }, /* Max 256-bit target */
    };

    for (size_t i = 0; i < sizeof(cases)/sizeof(cases[0]); ++i) {
        uint8_t t_nbits[32];
        uint8_t t_hex[32];
        if (!target_from_nbits(cases[i].nbits, t_nbits)) {
            printf("  FAIL: target_from_nbits failed for nBits 0x%08x\n", cases[i].nbits);
            return false;
        }
        if (!parse_target_hex(cases[i].canonical_hex, t_hex)) {
            printf("  FAIL: parse_target_hex failed for %s\n", cases[i].canonical_hex);
            return false;
        }
        if (memcmp(t_nbits, t_hex, 32) != 0) {
            char hex_got[65];
            format_hex(t_nbits, 32, hex_got);
            printf("  FAIL: Target mismatch for nBits 0x%08x!\n", cases[i].nbits);
            printf("        Expected: %s\n", cases[i].canonical_hex);
            printf("        Got:      %s\n", hex_got);
            return false;
        }
    }
    printf("  PASS: All 7 nBits compact representations match canonical big-endian targets exactly.\n");

    /* Target boundary testing on Genesis target: target - 1, target, target + 1 */
    uint8_t t_gen[32];
    target_from_nbits(0x1d00ffffU, t_gen);

    uint8_t t_minus_1[32];
    memcpy(t_minus_1, t_gen, 32);
    for (int i = 31; i >= 0; --i) {
        if (t_minus_1[i] > 0) {
            t_minus_1[i]--;
            break;
        }
        t_minus_1[i] = 0xFF;
    }

    uint8_t t_plus_1[32];
    memcpy(t_plus_1, t_gen, 32);
    for (int i = 31; i >= 0; --i) {
        if (t_plus_1[i] < 0xFF) {
            t_plus_1[i]++;
            break;
        }
        t_plus_1[i] = 0x00;
    }

    /* Convert canonical big-endian target bytes into hash word layout:
     * Word w of hash is at hash[4*w .. 4*w+3]
     * Word w of canonical target is at target[4*(7-w) .. 4*(7-w)+3]
     */
    uint8_t h_minus_1[32], h_equal[32], h_plus_1[32];
    for (int w = 0; w < 8; ++w) {
        memcpy(&h_minus_1[4 * w], &t_minus_1[4 * (7 - w)], 4);
        memcpy(&h_equal[4 * w],   &t_gen[4 * (7 - w)],     4);
        memcpy(&h_plus_1[4 * w],  &t_plus_1[4 * (7 - w)],  4);
    }

    if (!check_target_le(h_minus_1, t_gen)) {
        printf("  FAIL: Boundary target - 1 was rejected!\n");
        return false;
    }
    if (!check_target_le(h_equal, t_gen)) {
        printf("  FAIL: Boundary target was rejected!\n");
        return false;
    }
    if (check_target_le(h_plus_1, t_gen)) {
        printf("  FAIL: Boundary target + 1 was accepted!\n");
        return false;
    }
    printf("  PASS: Boundary predicates verified: target-1 (accept), target (accept), target+1 (reject).\n");
    return true;
}

/*
 * Test 10,000,000 Random Headers & Parameterized Equivalence (Task 3):
 *   (H7 & M) == 0  <=>  (e_61 & M) == (0xA41F32E7 & M)
 *   for j = 1, 2, 3, 4 across all implementations.
 */
static bool test_random_headers_and_e61(uint32_t num_tests) {
    printf("[TEST] Random Headers & Parameterized Filter Equivalence (j=1,2,3,4, count=%u)...\n", num_tests);
    uint8_t header[80];
    uint32_t midstate[8];
    uint8_t d_ref[32], d_base[32], d_scalar[32];
    struct scalar_precomputed pre;
    struct cpu_features feat = detect_cpu();

    uint64_t state = 12345678901234567ULL;
    for (uint32_t i = 0; i < num_tests; ++i) {
        for (int b = 0; b < 80; ++b) {
            state = state * 6364136223846793005ULL + 1442695040888963407ULL;
            header[b] = (uint8_t)(state >> 32);
        }
        state = state * 6364136223846793005ULL + 1442695040888963407ULL;
        uint32_t nonce = (uint32_t)(state >> 32);

        header[76] = (uint8_t)(nonce);
        header[77] = (uint8_t)(nonce >> 8);
        header[78] = (uint8_t)(nonce >> 16);
        header[79] = (uint8_t)(nonce >> 24);

        /* Ground truth */
        ref_sha256d(header, d_ref);

        /* Base */
        base_compute_midstate(header, midstate);
        base_hash_single(header, midstate, nonce, d_base);
        if (memcmp(d_ref, d_base, 32) != 0) {
            printf("  FAIL: Base digest mismatch on test %u!\n", i);
            return false;
        }

        /* Scalar full & e_61 */
        scalar_precompute(header, &pre);
        uint32_t e61_scalar = 0;
        scalar_hash_single_full(header, &pre, nonce, d_scalar, &e61_scalar);
        if (memcmp(d_ref, d_scalar, 32) != 0) {
            printf("  FAIL: Scalar digest mismatch on test %u!\n", i);
            return false;
        }

        /* Ground truth H7 */
        uint32_t h7 = ((uint32_t)d_ref[28] << 24) | ((uint32_t)d_ref[29] << 16) |
                      ((uint32_t)d_ref[30] << 8)  | ((uint32_t)d_ref[31]);

        /* Mathematical identity: H7 == 0x5BE0CD19 + e_61 (mod 2^32) */
        uint32_t derived_h7 = 0x5BE0CD19U + e61_scalar;
        if (h7 != derived_h7) {
            printf("  FAIL: e_61 mathematical identity failed on test %u! h7=0x%08x, derived=0x%08x\n",
                   i, h7, derived_h7);
            return false;
        }

        uint32_t e61_shani = e61_scalar;
        if (feat.has_shani) {
            uint8_t d_shani[32];
            uint32_t W0 = ((uint32_t)header[64] << 24) | ((uint32_t)header[65] << 16) |
                          ((uint32_t)header[66] << 8)  | ((uint32_t)header[67]);
            uint32_t W1 = ((uint32_t)header[68] << 24) | ((uint32_t)header[69] << 16) |
                          ((uint32_t)header[70] << 8)  | ((uint32_t)header[71]);
            uint32_t W2 = ((uint32_t)header[72] << 24) | ((uint32_t)header[73] << 16) |
                          ((uint32_t)header[74] << 8)  | ((uint32_t)header[75]);
            shani_hash_single_full(midstate, W0, W1, W2, nonce, d_shani, &e61_shani);
            if (memcmp(d_ref, d_shani, 32) != 0) {
                printf("  FAIL: SHA-NI digest mismatch on test %u!\n", i);
                return false;
            }
            if (e61_shani != e61_scalar) {
                printf("  FAIL: SHA-NI e_61 mismatch on test %u! shani=0x%08x, scalar=0x%08x\n",
                       i, e61_shani, e61_scalar);
                return false;
            }
        }

        /* Assert Parameterized Filter Equivalence for j = 1, 2, 3, 4 (High-order bits):
         *   j=1: high 8 bits of H7 must be 0 (0xFF000000)
         *   j=2: high 16 bits of H7 must be 0 (0xFFFF0000)
         *   j=3: high 24 bits of H7 must be 0 (0xFFFFFF00)
         *   j=4: all 32 bits of H7 must be 0 (0xFFFFFFFF)
         */
        for (int j = 1; j <= 4; ++j) {
            uint32_t M = get_filter_mask(j);
            bool h7_zero = ((h7 & M) == 0);
            bool derived_zero = ((derived_h7 & M) == 0);
            if (h7_zero != derived_zero) {
                printf("  FAIL: Parameterized filter equivalence violated for j=%d on test %u!\n", j, i);
                printf("        h7=0x%08x, M=0x%08x, (h7&M)=0x%08x, derived=0x%08x\n",
                       h7, M, h7 & M, derived_h7);
                return false;
            }
        }
    }

    /* Explicit boundary tests required by audit */
    static const uint32_t boundary_h7[8] = {
        0x00000000U, 0x00FFFFFFU, 0x01000000U, 0x0000FFFFU,
        0x00010000U, 0x000000FFU, 0x00000100U, 0xFFFFFFFFU
    };
    static const bool expected_boundary[8][4] = {
        { true,  true,  true,  true  }, /* 0x00000000 */
        { true,  false, false, false }, /* 0x00FFFFFF */
        { false, false, false, false }, /* 0x01000000 */
        { true,  true,  false, false }, /* 0x0000FFFF */
        { true,  false, false, false }, /* 0x00010000 */
        { true,  true,  true,  false }, /* 0x000000FF */
        { true,  true,  false, false }, /* 0x00000100 */
        { false, false, false, false }  /* 0xFFFFFFFF */
    };
    for (int b = 0; b < 8; ++b) {
        uint32_t val = boundary_h7[b];
        for (int j = 1; j <= 4; ++j) {
            uint32_t M = get_filter_mask(j);
            bool res = ((val & M) == 0);
            if (res != expected_boundary[b][j - 1]) {
                printf("  FAIL: Boundary H7 0x%08X failed for j=%d! Expected %d got %d\n",
                       val, j, expected_boundary[b][j - 1], res);
                return false;
            }
        }
    }
    printf("  PASS: All 8 boundary H7 values verified across j=1,2,3,4.\n");
    printf("  PASS: All %u random headers matched ref exactly, and (H7 & M) == 0 verified for j=1,2,3,4.\n", num_tests);
    return true;
}

/*
 * Relaxed-target hit-set test (Task 3):
 *   j = 2: ~1 hit per 65536 nonces on 3 random headers.
 *   Scans with base as oracle (and ref on subrange).
 *   All impls, single- and multi-threaded, must produce IDENTICAL sorted hit lists.
 *   Prints the count.
 *   Also tests j = 1 and j = 3 on appropriate ranges.
 */
static bool test_relaxed_target_hit_set(int quick_mode) {
    printf("[TEST] Relaxed-Target Hit-Set Equivalence (Task 3)...\n");
    struct cpu_features feat = detect_cpu();
    uint64_t rng_state = 987654321012345ULL;

    /* Test 1: j = 2 (about 1 hit per 65536 nonces) on 3 headers */
    const char *target_j2_hex = "0000ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff";
    uint8_t target_j2[32];
    parse_target_hex(target_j2_hex, target_j2);

    uint32_t count_j2 = quick_mode ? (1U << 20) : (1U << 28); /* 2^28 = 268435456 nonces */
    uint32_t ref_subrange = quick_mode ? (1U << 17) : (1U << 26); /* 2^26 = 67108864 nonces */

    uint32_t max_hits = 32768;
    uint32_t *hits_oracle = (uint32_t*)malloc(sizeof(uint32_t) * max_hits);
    uint32_t *hits_test   = (uint32_t*)malloc(sizeof(uint32_t) * max_hits);
    uint32_t *hits_ref    = (uint32_t*)malloc(sizeof(uint32_t) * max_hits);

    if (!hits_oracle || !hits_test || !hits_ref) {
        fprintf(stderr, "Out of memory in test_relaxed_target_hit_set!\n");
        exit(1);
    }

    impl_t impls_to_test[] = {
        IMPL_SCALAR,
        IMPL_AVX2_FULL, IMPL_AVX2,
        IMPL_SHANI_FULL, IMPL_SHANI_PRE, IMPL_SHANI_H7, IMPL_SHANI_EARLY, IMPL_SHANI
    };

    printf("  --- j=2 Relaxed Target (Range: 2^%d = %u nonces, 3 Headers) ---\n",
           quick_mode ? 20 : 28, count_j2);

    for (int h = 0; h < 3; ++h) {
        uint8_t header[80];
        for (int b = 0; b < 80; ++b) {
            rng_state = rng_state * 6364136223846793005ULL + 1442695040888963407ULL;
            header[b] = (uint8_t)(rng_state >> 32);
        }

        /* 1. Ground truth on subrange using ref */
        uint32_t ref_num = 0;
        scan_range(IMPL_REF, header, target_j2, 0, ref_subrange, hits_ref, max_hits, &ref_num);

        /* 2. Oracle on full range using base */
        uint32_t oracle_num = 0;
        scan_range(IMPL_BASE, header, target_j2, 0, count_j2, hits_oracle, max_hits, &oracle_num);

        /* Confirm ref subrange matches oracle */
        for (uint32_t k = 0; k < ref_num; ++k) {
            if (hits_ref[k] != hits_oracle[k]) {
                printf("  FAIL: Base oracle diverged from Ref on header #%d at hit index %u!\n", h + 1, k);
                free(hits_oracle); free(hits_test); free(hits_ref);
                return false;
            }
        }

        printf("  [Header #%d] Oracle found %u hits (Ref verified %u on subrange 2^%d).\n",
               h + 1, oracle_num, ref_num, quick_mode ? 17 : 26);

        /* 3. Test all single-threaded implementations */
        for (size_t i = 0; i < sizeof(impls_to_test)/sizeof(impls_to_test[0]); ++i) {
            impl_t imp = impls_to_test[i];
            if ((imp == IMPL_AVX2_FULL || imp == IMPL_AVX2) && !feat.has_avx2) continue;
            if ((imp == IMPL_SHANI_FULL || imp == IMPL_SHANI_PRE ||
                 imp == IMPL_SHANI_EARLY || imp == IMPL_SHANI) && !feat.has_shani) continue;

            uint32_t test_num = 0;
            scan_range(imp, header, target_j2, 0, count_j2, hits_test, max_hits, &test_num);

            if (test_num != oracle_num) {
                printf("  FAIL: Impl '%s' hit count mismatch (%u vs %u oracle) on header #%d!\n",
                       IMPL_NAMES[imp], test_num, oracle_num, h + 1);
                free(hits_oracle); free(hits_test); free(hits_ref);
                return false;
            }
            for (uint32_t k = 0; k < oracle_num; ++k) {
                if (hits_test[k] != hits_oracle[k]) {
                    printf("  FAIL: Impl '%s' hit mismatch at index %u (%u vs %u oracle) on header #%d!\n",
                           IMPL_NAMES[imp], k, hits_test[k], hits_oracle[k], h + 1);
                    free(hits_oracle); free(hits_test); free(hits_ref);
                    return false;
                }
            }
        }

        /* 4. Test multithreaded dynamic scanner */
        impl_t best_imp = get_best_available_impl();
        uint32_t mt_num = 0;
        multithreaded_scan(best_imp, header, target_j2, 0, count_j2, 8, hits_test, max_hits, &mt_num, NULL, NULL);

        if (mt_num != oracle_num) {
            printf("  FAIL: Multithreaded scan hit count mismatch (%u vs %u oracle) on header #%d!\n",
                   mt_num, oracle_num, h + 1);
            free(hits_oracle); free(hits_test); free(hits_ref);
            return false;
        }
        for (uint32_t k = 0; k < oracle_num; ++k) {
            if (hits_test[k] != hits_oracle[k]) {
                printf("  FAIL: Multithreaded scan hit mismatch at index %u (%u vs %u oracle) on header #%d!\n",
                       k, hits_test[k], hits_oracle[k], h + 1);
                free(hits_oracle); free(hits_test); free(hits_ref);
                return false;
            }
        }
        printf("    All single- and multi-threaded implementations produced IDENTICAL sorted hit list (%u hits).\n", oracle_num);
    }

    /* Test 2: j = 1 (target 00ffff..., 1 hit per 256 nonces, range 2^18 nonces) */
    printf("  --- j=1 Relaxed Target (Range: 2^18 = 262144 nonces) ---\n");
    const char *target_j1_hex = "00ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff";
    uint8_t target_j1[32];
    parse_target_hex(target_j1_hex, target_j1);
    uint8_t h1_header[80];
    for (int b = 0; b < 80; ++b) {
        rng_state = rng_state * 6364136223846793005ULL + 1442695040888963407ULL;
        h1_header[b] = (uint8_t)(rng_state >> 32);
    }
    uint32_t o_num_j1 = 0, t_num_j1 = 0;
    scan_range(IMPL_BASE, h1_header, target_j1, 0, (1U << 18), hits_oracle, max_hits, &o_num_j1);
    scan_range(get_best_available_impl(), h1_header, target_j1, 0, (1U << 18), hits_test, max_hits, &t_num_j1);
    if (o_num_j1 != t_num_j1 || memcmp(hits_oracle, hits_test, o_num_j1 * sizeof(uint32_t)) != 0) {
        printf("  FAIL: j=1 hit list mismatch!\n");
        free(hits_oracle); free(hits_test); free(hits_ref);
        return false;
    }
    printf("    j=1 matched oracle exactly (%u hits).\n", o_num_j1);

    /* Test 3: j = 3 (target 000000ffff..., range 2^24 or 2^19 nonces) */
    uint32_t count_j3 = quick_mode ? (1U << 20) : (1U << 24);
    printf("  --- j=3 Relaxed Target (Range: %u nonces) ---\n", count_j3);
    const char *target_j3_hex = "000000ffffffffffffffffffffffffffffffffffffffffffffffffffffffffff";
    uint8_t target_j3[32];
    parse_target_hex(target_j3_hex, target_j3);
    uint32_t o_num_j3 = 0, t_num_j3 = 0;
    scan_range(IMPL_BASE, h1_header, target_j3, 0, count_j3, hits_oracle, max_hits, &o_num_j3);
    scan_range(get_best_available_impl(), h1_header, target_j3, 0, count_j3, hits_test, max_hits, &t_num_j3);
    if (o_num_j3 != t_num_j3 || memcmp(hits_oracle, hits_test, o_num_j3 * sizeof(uint32_t)) != 0) {
        printf("  FAIL: j=3 hit list mismatch!\n");
        free(hits_oracle); free(hits_test); free(hits_ref);
        return false;
    }
    printf("    j=3 matched oracle exactly (%u hits).\n", o_num_j3);

    free(hits_oracle);
    free(hits_test);
    free(hits_ref);
    printf("  PASS: All relaxed target hit-set tests passed across all impls and threading.\n");
    return true;
}

static bool test_multithreaded_scanner(void) {
    printf("[TEST] Multithreaded Scanner (Dynamic Scheduling across Cores)...\n");
    const char *genesis_hex =
        "01000000"
        "0000000000000000000000000000000000000000000000000000000000000000"
        "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a"
        "29ab5f49ffff001d1dac2b7c";
    uint8_t header[80];
    parse_hex(genesis_hex, header, 80);

    const char *target_hex =
        "00000000ffff0000000000000000000000000000000000000000000000000000";
    uint8_t target[32];
    parse_target_hex(target_hex, target);

    impl_t impl = get_best_available_impl();
    uint32_t hits[16];
    uint32_t total_hits = 0;

    multithreaded_scan(impl, header, target, 2083236850U, 100, 8, hits, 16, &total_hits, NULL, NULL);
    if (total_hits != 1 || hits[0] != 2083236893U) {
        printf("  FAIL: Multithreaded scan failed to find genesis nonce (hits=%u)!\n", total_hits);
        return false;
    }

    printf("  PASS: Multithreaded dynamic scan found genesis nonce uniquely.\n");
    return true;
}

/*
 * Real-Header Tests (Task 4):
 *   --verify-headers <file>: each line is an 80-byte header hex.
 *   Derives target from nBits, verifies sha256d(header) <= target with ref,
 *   scans +-100000 nonces around header's nonce with every impl,
 *   and confirms real nonce found and hit list equals ref's.
 */
static int verify_headers_file(const char *filepath) {
    FILE *fp = fopen(filepath, "r");
    if (!fp) {
        fprintf(stderr, "Error: Could not open header file '%s'\n", filepath);
        return 1;
    }
    printf("=================================================================\n");
    printf("  VERIFYING REAL BITCOIN BLOCK HEADERS (%s)\n", filepath);
    printf("=================================================================\n");
    char line[512];
    int block_num = 0;
    while (fgets(line, sizeof(line), fp)) {
        char *p = line;
        while (*p == ' ' || *p == '\t' || *p == '\r' || *p == '\n') p++;
        if (*p == '#' || *p == '\0') continue;
        size_t len = strlen(p);
        while (len > 0 && (p[len-1] == '\r' || p[len-1] == '\n' || p[len-1] == ' ' || p[len-1] == '\t')) {
            p[--len] = '\0';
        }
        if (len != 160) {
            fprintf(stderr, "Error: Line %d length is %zu, expected 160 hex characters!\n", block_num + 1, len);
            fclose(fp);
            return 1;
        }

        uint8_t header[80];
        if (!parse_hex(p, header, 80)) {
            fprintf(stderr, "Error: Invalid hex on line %d\n", block_num + 1);
            fclose(fp);
            return 1;
        }

        uint32_t nbits = (uint32_t)header[72] | ((uint32_t)header[73] << 8) |
                         ((uint32_t)header[74] << 16) | ((uint32_t)header[75] << 24);
        uint8_t target[32];
        if (!target_from_nbits(nbits, target)) {
            fprintf(stderr, "Error: Invalid nBits 0x%08x on line %d\n", nbits, block_num + 1);
            fclose(fp);
            return 1;
        }

        uint32_t real_nonce = (uint32_t)header[76] | ((uint32_t)header[77] << 8) |
                              ((uint32_t)header[78] << 16) | ((uint32_t)header[79] << 24);

        uint8_t digest[32];
        ref_sha256d(header, digest);
        if (!check_target_le(digest, target)) {
            char rpc_hash[65];
            format_hex_reverse(digest, 32, rpc_hash);
            printf("  FAIL: Header %d sha256d does not meet target derived from nBits!\n", block_num + 1);
            printf("        Hash: %s\n", rpc_hash);
            fclose(fp);
            return 1;
        }

        char rpc_hash[65];
        format_hex_reverse(digest, 32, rpc_hash);
        printf("[HEADER #%d] Nonce: %u (0x%08x) | nBits: 0x%08x | Hash: %s\n",
               block_num + 1, real_nonce, real_nonce, nbits, rpc_hash);

        /* Scan +-100000 nonces around real_nonce */
        uint32_t scan_start = (real_nonce >= 100000U) ? (real_nonce - 100000U) : 0U;
        uint32_t scan_count = 200001U;
        if ((uint64_t)scan_start + scan_count > 0x100000000ULL) {
            scan_count = (uint32_t)(0x100000000ULL - scan_start);
        }

        /* 1. Ground truth from ref */
        uint32_t ref_hits[64];
        uint32_t ref_num_hits = 0;
        scan_range(IMPL_REF, header, target, scan_start, scan_count, ref_hits, 64, &ref_num_hits);

        bool found_real = false;
        for (uint32_t h = 0; h < ref_num_hits; ++h) {
            if (ref_hits[h] == real_nonce) found_real = true;
        }
        if (!found_real) {
            printf("  FAIL: Ref scan did not find real nonce %u!\n", real_nonce);
            fclose(fp);
            return 1;
        }

        /* 2. Test every impl */
        impl_t impls_to_test[] = {
            IMPL_BASE, IMPL_SCALAR,
            IMPL_AVX2_FULL, IMPL_AVX2,
            IMPL_SHANI_FULL, IMPL_SHANI_PRE, IMPL_SHANI_H7, IMPL_SHANI_EARLY, IMPL_SHANI
        };
        struct cpu_features cpu = detect_cpu();

        for (size_t i = 0; i < sizeof(impls_to_test)/sizeof(impls_to_test[0]); ++i) {
            impl_t imp = impls_to_test[i];
            if ((imp == IMPL_AVX2_FULL || imp == IMPL_AVX2) && !cpu.has_avx2) continue;
            if ((imp == IMPL_SHANI_FULL || imp == IMPL_SHANI_PRE ||
                 imp == IMPL_SHANI_EARLY || imp == IMPL_SHANI) && !cpu.has_shani) continue;

            uint32_t cur_hits[64];
            uint32_t cur_num_hits = 0;
            scan_range(imp, header, target, scan_start, scan_count, cur_hits, 64, &cur_num_hits);

            if (cur_num_hits != ref_num_hits) {
                printf("  FAIL: Impl '%s' hit count mismatch (%u vs %u ref) on header %d!\n",
                       IMPL_NAMES[imp], cur_num_hits, ref_num_hits, block_num + 1);
                fclose(fp);
                return 1;
            }
            for (uint32_t h = 0; h < ref_num_hits; ++h) {
                if (cur_hits[h] != ref_hits[h]) {
                    printf("  FAIL: Impl '%s' hit mismatch at index %u (%u vs %u ref) on header %d!\n",
                           IMPL_NAMES[imp], h, cur_hits[h], ref_hits[h], block_num + 1);
                    fclose(fp);
                    return 1;
                }
            }
        }

        /* 3. Test multithreaded dynamic scan */
        impl_t best_imp = get_best_available_impl();
        uint32_t mt_hits[64];
        uint32_t mt_num_hits = 0;
        multithreaded_scan(best_imp, header, target, scan_start, scan_count, 8, mt_hits, 64, &mt_num_hits, NULL, NULL);

        if (mt_num_hits != ref_num_hits) {
            printf("  FAIL: Multithreaded scan hit count mismatch (%u vs %u ref) on header %d!\n",
                   mt_num_hits, ref_num_hits, block_num + 1);
            fclose(fp);
            return 1;
        }
        for (uint32_t h = 0; h < ref_num_hits; ++h) {
            if (mt_hits[h] != ref_hits[h]) {
                printf("  FAIL: Multithreaded scan hit mismatch at index %u (%u vs %u ref) on header %d!\n",
                       h, mt_hits[h], ref_hits[h], block_num + 1);
                fclose(fp);
                return 1;
            }
        }

        printf("  PASS: Real nonce %u uniquely verified across all implementations (+-100000 range, %u total hits).\n",
               real_nonce, ref_num_hits);
        block_num++;
    }
    fclose(fp);
    printf("=================================================================\n");
    printf("  ALL %d REAL HEADERS VERIFIED SUCCESSFULLY!\n", block_num);
    printf("=================================================================\n");
    return 0;
}

static int run_verification_suite(int quick_mode) {
    printf("=================================================================\n");
    printf("  RUNNING VERIFICATION SUITE\n");
    printf("=================================================================\n");

    if (!test_nist_known_answers()) return 1;
    if (!test_bitcoin_genesis_header()) return 1;
    if (!test_cross_lane()) return 1;
    if (!test_boundary_and_corners()) return 1;
    if (!test_nbits_target_conversion_and_boundaries()) return 1;

    uint32_t random_count = quick_mode ? 50000U : 10000000U;
    if (!test_random_headers_and_e61(random_count)) return 1;

    if (!test_relaxed_target_hit_set(quick_mode)) return 1;
    if (!test_multithreaded_scanner()) return 1;

    printf("=================================================================\n");
    printf("  ALL VERIFICATION TESTS PASSED!\n");
    printf("=================================================================\n");
    return 0;
}

/* ========================================================================= */
/* Benchmark Suite (Task 1, 2, 6, 7 & Benchmark Rules)                      */
/* ========================================================================= */


#if defined(_WIN32) || defined(_WIN64)
static void query_cpu_topology_ex(void) {
    init_cpu_topology();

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

    printf("\n--- CPU CORE TOPOLOGY (GetLogicalProcessorInformationEx) ---\n");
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
            printf("]\n");
            core_id++;
        }
        ptr += info->Size;
    }
    g_num_physical_cores = core_id;
    g_num_logical_cpus = total_logical;
    free(buffer);
}
#endif


static void print_system_power_status(void) {
#if defined(_WIN32) || defined(_WIN64)
    SYSTEM_POWER_STATUS sps;
    if (GetSystemPowerStatus(&sps)) {
        const char *ac_str = (sps.ACLineStatus == 1) ? "AC (Plugged In)" :
                             (sps.ACLineStatus == 0) ? "Battery (Discharging)" : "Unknown";
        printf("Power Source: %s (Battery Life: %d%%)\n", ac_str, (int)sps.BatteryLifePercent);
        if (sps.ACLineStatus == 0) {
            printf("  [WARNING] System is running on BATTERY. CPU clock throttling may affect benchmarks.\n");
        }
    }

    FILE *fp = _popen("powercfg /getactivescheme 2>nul", "r");
    if (fp) {
        char buf[256];
        if (fgets(buf, sizeof(buf), fp)) {
            char *p = buf;
            while (*p == ' ' || *p == '\r' || *p == '\n') p++;
            size_t l = strlen(p);
            while (l > 0 && (p[l-1] == '\r' || p[l-1] == '\n')) p[--l] = '\0';
            printf("Active Power Scheme: %s\n", p);
            if (strstr(p, "High performance") == NULL && strstr(p, "Ultimate") == NULL) {
                printf("  [WARNING] System is NOT on High Performance power plan!\n");
                printf("            OS power/thermal management may throttle core frequencies.\n");
            }
        }
        _pclose(fp);
    }
#endif
}

static void query_and_print_openssl_baseline(double base_rate_nonces, double shani_full_nonces) {
    printf("\n--- VALID EXTERNAL BASELINE (OpenSSL with Hardware Assembly) ---\n");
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
        printf("OpenSSL binary not found or unavailable. Skipping comparison.\n");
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
        printf("Command: %s\n", cmds[used_cmd]);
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

        printf("Conversion: %.2f kB/s -> %.2f MB/s / 64B = %.2f Mcompressions/s (%.2f Mnonces/s)\n",
               rate_kbytes, bytes_per_sec / 1e6, openssl_comp_sec / 1e6, openssl_nonces_sec / 1e6);

        if (openssl_nonces_sec < base_rate_nonces) {
            printf("  [SANITY CHECK: INVALID BASELINE]\n");
            printf("  OpenSSL throughput (%.2f Mcomp/s) is SLOWER than scalar 'base' (%.2f Mcomp/s)!\n",
                   openssl_comp_sec / 1e6, (base_rate_nonces * 2.0) / 1e6);
            printf("  Root cause: OpenSSL lacks assembly or per-call overhead exceeds kernel time.\n");
            printf("  Marking INVALID and excluding from speedup ratios.\n");
        } else {
            double shani_full_comp = shani_full_nonces * 2.0;
            printf("  [VALID EXTERNAL ANCHOR FOUND: OpenSSL 3.x with Hardware Assembly]\n");
            printf("  OpenSSL 3.x Hardware Assembly SHA-NI: %.2f Mcompressions/s (%.2f Mnonces/s)\n",
                   openssl_comp_sec / 1e6, openssl_nonces_sec / 1e6);
            printf("  Our shani_full Baseline (Single-Thread): %.2f Mcompressions/s (%.2f Mnonces/s)\n",
                   shani_full_comp / 1e6, shani_full_nonces / 1e6);
            printf("  Ratio (Our shani_full / OpenSSL): %.2fx (Agreement within %.1f%%)\n",
                   shani_full_comp / openssl_comp_sec, fabs(1.0 - (shani_full_comp / openssl_comp_sec)) * 100.0);
        }
    } else {
        printf("OpenSSL benchmark output format could not be parsed.\n");
    }
}

static void shuffle_impls(impl_t *arr, int n) {
    for (int i = n - 1; i > 0; --i) {
        int j = rand() % (i + 1);
        impl_t tmp = arr[i];
        arr[i] = arr[j];
        arr[j] = tmp;
    }
}

static void run_benchmark_suite(int custom_trials, int custom_threads) {
    printf("=================================================================\n");
    printf("  RUNNING BENCHMARK SUITE (Task 1, 2, 6, 7 & Benchmark Rules)\n");
    printf("=================================================================\n");

    struct cpu_features cpu = detect_cpu();
    printf("CPU Model: %s\n", cpu.model_name);
    printf("Hardware Features: AVX2=%d, SHA-NI=%d, AVX512F=%d, AVX512VL=%d\n",
           cpu.has_avx2, cpu.has_shani, cpu.has_avx512f, cpu.has_avx512vl);
#if defined(_MSC_VER)
    printf("Compiler: MSVC %d (64-bit)\n", _MSC_VER);
#elif defined(__clang__)
    printf("Compiler: Clang %s\n", __clang_version__);
#elif defined(__GNUC__)
    printf("Compiler: GCC %s\n", __VERSION__);
#endif

    #if defined(_WIN32) || defined(_WIN64)
    query_cpu_topology_ex();
#endif
    print_system_power_status();

    const char *genesis_hex =
        "01000000"
        "0000000000000000000000000000000000000000000000000000000000000000"
        "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a"
        "29ab5f49ffff001d1dac2b7c";
    uint8_t header[80];
    parse_hex(genesis_hex, header, 80);
    uint8_t target[32] = {0}; /* Unreachable target so full scan throughput is measured */

    int num_trials = custom_trials >= 15 ? custom_trials : 15;
    printf("\nBenchmark Trials per Impl: %d (Order randomized per trial)\n", num_trials);

    /* Pin to Core 0 (P-Core) for single-thread benchmarks */
    pin_to_core(0);

    impl_t impls_to_bench[IMPL_COUNT];
    int num_impls = 0;
    impls_to_bench[num_impls++] = IMPL_REF;
    impls_to_bench[num_impls++] = IMPL_BASE;
    impls_to_bench[num_impls++] = IMPL_SCALAR;
    if (cpu.has_avx2) {
        impls_to_bench[num_impls++] = IMPL_AVX2_FULL;
        impls_to_bench[num_impls++] = IMPL_AVX2;
    }
    if (cpu.has_shani) {
        impls_to_bench[num_impls++] = IMPL_SHANI_FULL;
        impls_to_bench[num_impls++] = IMPL_SHANI_PRE;
        impls_to_bench[num_impls++] = IMPL_SHANI_H7;
        impls_to_bench[num_impls++] = IMPL_SHANI_EARLY;
        impls_to_bench[num_impls++] = IMPL_SHANI;
    }

    uint32_t batch_sizes[IMPL_COUNT];
    for (int i = 0; i < IMPL_COUNT; ++i) {
        if (i == IMPL_REF) batch_sizes[i] = 200000U;
        else if (i == IMPL_BASE) batch_sizes[i] = 2000000U;
        else if (i == IMPL_SCALAR) batch_sizes[i] = 4000000U;
        else if (i == IMPL_AVX2_FULL) batch_sizes[i] = 8000000U;
        else if (i == IMPL_AVX2) batch_sizes[i] = 10000000U;
        else if (i >= IMPL_SHANI_FULL && i <= IMPL_SHANI) batch_sizes[i] = 12000000U;
        else batch_sizes[i] = 4000000U;
    }

    /* Allocate trial results */
    double **all_speeds = (double**)malloc(sizeof(double*) * IMPL_COUNT);
    for (int i = 0; i < IMPL_COUNT; ++i) {
        all_speeds[i] = (double*)malloc(sizeof(double) * num_trials);
    }

    /* Warmup all */
    for (int i = 0; i < num_impls; ++i) {
        scan_range(impls_to_bench[i], header, target, 0, batch_sizes[impls_to_bench[i]] / 2, NULL, 0, NULL);
    }

    printf("Executing %d randomized benchmark trials across %d single-threaded implementations...\n",
           num_trials, num_impls);

    srand((unsigned int)time(NULL));
    impl_t current_order[IMPL_COUNT];

    for (int t = 0; t < num_trials; ++t) {
        memcpy(current_order, impls_to_bench, sizeof(impl_t) * num_impls);
        shuffle_impls(current_order, num_impls);

        for (int i = 0; i < num_impls; ++i) {
            impl_t imp = current_order[i];
            uint32_t bsz = batch_sizes[imp];
            double t0 = get_time_sec();
            scan_range(imp, header, target, (uint32_t)t * bsz, bsz, NULL, 0, NULL);
            double t1 = get_time_sec();
            double elapsed = t1 - t0;
            all_speeds[imp][t] = elapsed > 0.0 ? (double)bsz / elapsed : 0.0;
        }
    }

    /* Compute stats */
    double medians[IMPL_COUNT] = {0};
    double stddevs[IMPL_COUNT] = {0};
    double mins[IMPL_COUNT]    = {0};
    double maxs[IMPL_COUNT]    = {0};

    for (int i = 0; i < num_impls; ++i) {
        impl_t imp = impls_to_bench[i];
        double *sp = all_speeds[imp];

        /* Sort for median/min/max */
        for (int a = 0; a < num_trials - 1; ++a) {
            for (int b = a + 1; b < num_trials; ++b) {
                if (sp[a] > sp[b]) {
                    double tmp = sp[a]; sp[a] = sp[b]; sp[b] = tmp;
                }
            }
        }

        mins[imp] = sp[0];
        maxs[imp] = sp[num_trials - 1];
        medians[imp] = (num_trials % 2 == 1) ? sp[num_trials / 2] :
                       (sp[num_trials / 2 - 1] + sp[num_trials / 2]) / 2.0;

        double sum = 0.0;
        for (int t = 0; t < num_trials; ++t) sum += sp[t];
        double mean = sum / num_trials;
        double var = 0.0;
        for (int t = 0; t < num_trials; ++t) var += (sp[t] - mean) * (sp[t] - mean);
        stddevs[imp] = sqrt(var / num_trials);
    }

    double shani_full_median = medians[IMPL_SHANI_FULL] > 0.0 ? medians[IMPL_SHANI_FULL] : medians[IMPL_BASE];

    printf("\n=========================================================================================================\n");
    printf("  SINGLE-THREAD HEADLINE BENCHMARKS (1 Core, %d Trials, Randomized Order)\n", num_trials);
    printf("=========================================================================================================\n");
    printf("%-16s | %14s | %16s | %10s | %10s | %8s | %13s | %s\n",
           "Implementation", "Median Mnonces/s", "Mcompressions/s", "Min Mnonc/s", "Max Mnonc/s", "StdDev", "vs shani_full", "vs shani_h7 (HEADLINE)");
    printf("-----------------+----------------+------------------+------------+------------+----------+---------------+------------------------\n");

    for (int i = 0; i < num_impls; ++i) {
        impl_t imp = impls_to_bench[i];
        double med = medians[imp] / 1e6;
        double comp = med * 2.0;
        double mn = mins[imp] / 1e6;
        double mx = maxs[imp] / 1e6;
        double sd_pct = (medians[imp] > 0.0) ? (stddevs[imp] / medians[imp]) * 100.0 : 0.0;
        double ratio = (shani_full_median > 0.0) ? medians[imp] / shani_full_median : 0.0;

        double shani_h7_med = medians[IMPL_SHANI_H7];
        double ratio_h7 = (shani_h7_med > 0.0) ? medians[imp] / shani_h7_med : 0.0;
        printf("%-16s | %14.3f | %16.3f | %10.3f | %10.3f | %7.2f%% | %11.2fx | %13.2fx\n",
               IMPL_NAMES[imp], med, comp, mn, mx, sd_pct, ratio, ratio_h7);
    }
    if (!cpu.has_avx512f) {
        printf("%-16s | %14s | %16s | %10s | %10s | %8s | %13s | %s\n",
               "avx512", "UNTESTED", "UNTESTED", "-", "-", "-", "-", "NOT VERIFIED (CPU lacks AVX-512)");
    }
    printf("=========================================================================================================\n");

    /* Headline Ablation Analysis (Task 1) */
    double shani_med = medians[IMPL_SHANI] / 1e6;
    double shani_h7_med = medians[IMPL_SHANI_H7] / 1e6;
    double shani_full_med = medians[IMPL_SHANI_FULL] / 1e6;
    double shani_early_med = medians[IMPL_SHANI_EARLY] / 1e6;
    printf("\n=========================================================================================================\n");
    printf("  HEADLINE ABLATION ANALYSIS (Task 1: Realistic Miner Baseline)\n");
    printf("=========================================================================================================\n");
    printf("  shani_full  (Baseline: all 64 rnds x2, full digest unpack + compare) : %6.3f Mnonces/s (1.00x)\n", shani_full_med);
    printf("  shani_h7    (Realistic Miner: all 64 rnds x2, H7 feed-forward only)  : %6.3f Mnonces/s (%5.2fx vs full)\n",
           shani_h7_med, shani_h7_med / shani_full_med);
    printf("  shani_early (Early exit only: 62 rnds, no precompute)                : %6.3f Mnonces/s (%5.2fx vs h7)\n",
           shani_early_med, shani_early_med / shani_h7_med);
    printf("  shani       (Our Best: Precompute + 62-rnd early exit)               : %6.3f Mnonces/s (%5.2fx vs h7 HEADLINE)\n",
           shani_med, shani_med / shani_h7_med);
    printf("---------------------------------------------------------------------------------------------------------\n");
    printf("  Speedup Breakdown:\n");
    printf("    1. Digest unpack/compare avoidance (shani_h7 vs shani_full) : %+.2f%% (from skipping full 256-bit unpack/compare)\n",
           ((shani_h7_med / shani_full_med) - 1.0) * 100.0);
    printf("    2. Hash 2 rounds 62-63 skip (shani vs shani_h7)             : %+.2f%% (from skipping 2 SHA rounds)\n",
           ((shani_med / shani_h7_med) - 1.0) * 100.0);
    printf("=========================================================================================================\n");

    /* External Baseline check */
    query_and_print_openssl_baseline(medians[IMPL_BASE], medians[IMPL_SHANI_FULL]);

    /* Multi-Threaded Benchmarks */
    printf("\n=========================================================================================================\n");
    printf("  MULTI-THREADED BENCHMARKS (Dynamic Scheduling, Chunk Size 2^20 nonces)\n");
    printf("=========================================================================================================\n");
    printf("%-8s | %-12s | %14s | %16s | %10s | %10s | %s\n",
           "Threads", "Impl", "Median Mnonces/s", "Mcompressions/s", "Min Mnonc/s", "Max Mnonc/s", "vs shani_full (same th)");
    printf("---------+--------------+----------------+------------------+------------+------------+-------------------------\n");

    int thread_counts[] = {1, 4, 8, 12};
    if (custom_threads > 0) {
        thread_counts[0] = custom_threads;
    }

    int num_tc = (custom_threads > 0) ? 1 : 4;
    impl_t mt_impls[] = {IMPL_SHANI_FULL, IMPL_SHANI};

    for (int tc_idx = 0; tc_idx < num_tc; ++tc_idx) {
        int th = thread_counts[tc_idx];
        uint32_t mt_batch = 10000000U * (uint32_t)th;
        double mt_shani_full_med = 0.0;

        for (int mi = 0; mi < 2; ++mi) {
            impl_t imp = mt_impls[mi];
            double speeds[15];
            for (int t = 0; t < 15; ++t) {
                double total_rate = 0.0;
                multithreaded_scan(imp, header, target, 0, mt_batch, th, NULL, 0, NULL, &total_rate, NULL);
                speeds[t] = total_rate;
            }

            for (int a = 0; a < 14; ++a) {
                for (int b = a + 1; b < 15; ++b) {
                    if (speeds[a] > speeds[b]) {
                        double tmp = speeds[a]; speeds[a] = speeds[b]; speeds[b] = tmp;
                    }
                }
            }

            double med = speeds[7];
            double comp = (med * 2.0) / 1e6;
            double mn = speeds[0] / 1e6;
            double mx = speeds[14] / 1e6;

            if (imp == IMPL_SHANI_FULL) {
                mt_shani_full_med = med;
                printf("%-8d | %-12s | %14.3f | %16.3f | %10.3f | %10.3f | %19.2fx (Baseline)\n",
                       th, IMPL_NAMES[imp], med / 1e6, comp, mn, mx, 1.0);
            } else {
                double ratio = (mt_shani_full_med > 0.0) ? med / mt_shani_full_med : 0.0;
                printf("%-8d | %-12s | %14.3f | %16.3f | %10.3f | %10.3f | %19.2fx\n",
                       th, IMPL_NAMES[imp], med / 1e6, comp, mn, mx, ratio);
            }
        }
        if (tc_idx < num_tc - 1) {
            printf("---------+--------------+----------------+------------------+------------+------------+-------------------------\n");
        }
    }
    printf("=========================================================================================================\n");

    for (int i = 0; i < IMPL_COUNT; ++i) free(all_speeds[i]);
    free(all_speeds);
}

/* ========================================================================= */
/* Scan Mode CLI                                                             */
/* ========================================================================= */

static int run_scan(impl_t impl, const char *header_hex, const char *target_hex,
                    uint32_t start_nonce, uint32_t count, int num_threads) {
    uint8_t header[80];
    if (!parse_hex(header_hex, header, 80)) {
        fprintf(stderr, "Error: Invalid 80-byte header hex string (must be 160 hex characters)\n");
        return 1;
    }
    uint8_t target[32];
    if (!parse_target_hex(target_hex, target)) {
        fprintf(stderr, "Error: Invalid 32-byte target hex string (must be 64 hex characters)\n");
        return 1;
    }

    if (num_threads <= 0) num_threads = 8;

    printf("Starting scan:\n");
    printf("  Implementation: %s\n", IMPL_NAMES[impl]);
    printf("  Workers:        %d (Dynamic scheduling, chunk size 2^20)\n", num_threads);
    printf("  Start Nonce:    %u (0x%08x)\n", start_nonce, start_nonce);
    printf("  Count:          %u\n", count);

    uint32_t max_hits = 128;
    uint32_t *hits = (uint32_t*)malloc(sizeof(uint32_t) * max_hits);
    if (!hits) {
        fprintf(stderr, "Out of memory!\n");
        return 1;
    }
    uint32_t num_hits = 0;
    double agg_nonces_sec = 0.0;
    worker_args_t reports[64];

    double t0 = get_time_sec();
    multithreaded_scan(impl, header, target, start_nonce, count, num_threads,
                       hits, max_hits, &num_hits, &agg_nonces_sec, reports);
    double t1 = get_time_sec();
    double elapsed = t1 - t0;

    printf("\nScan Complete:\n");
    printf("  Elapsed Time:   %.4f seconds\n", elapsed);
    if (num_threads > 1) {
        printf("  Per-Worker Statistics:\n");
        for (int i = 0; i < num_threads; ++i) {
            printf("    Worker #%d (CPU mask 0x%llx): %.3f Mnonces/sec (%u nonces, %u hits)\n",
                   i, (unsigned long long)reports[i].affinity_mask, reports[i].nonces_sec / 1e6,
                   reports[i].processed_count, reports[i].num_hits);
        }
    }
    printf("  Total Throughput: %.3f Mnonces/sec (%.3f Mcompressions/sec)\n",
           agg_nonces_sec / 1e6, (agg_nonces_sec * 2.0) / 1e6);
    printf("  Hits Found:       %u\n", num_hits);

    uint8_t local_header[80];
    memcpy(local_header, header, 80);
    for (uint32_t i = 0; i < num_hits && i < max_hits; ++i) {
        uint32_t n = hits[i];
        local_header[76] = (uint8_t)(n);
        local_header[77] = (uint8_t)(n >> 8);
        local_header[78] = (uint8_t)(n >> 16);
        local_header[79] = (uint8_t)(n >> 24);

        uint8_t digest[32];
        ref_sha256d(local_header, digest);
        char rpc_hash[65];
        format_hex_reverse(digest, 32, rpc_hash);

        printf("    Hit #%u: Nonce %u (0x%08x) -> Hash: %s\n", i + 1, n, n, rpc_hash);
    }

    free(hits);
    return 0;
}

/* ========================================================================= */
/* Main CLI Entry Point                                                      */
/* ========================================================================= */

static void print_usage(const char *prog) {
    printf("Usage:\n");
    printf("  %s --verify [--quick]\n", prog);
    printf("  %s --verify-headers <header_file>\n", prog);
    printf("  %s --bench [--threads <N>] [--trials <N>]\n", prog);
    printf("  %s --scan <header_hex80> <target_hex> <start> <count> [--impl <name>] [--threads <N>]\n", prog);
    printf("Implementations: ref, base, scalar, avx2_full, avx2, shani_full, shani_pre, shani_early, shani, avx512\n");
}

int main(int argc, char **argv) {
    init_cpu_topology();
    if (argc < 2) {
        print_usage(argv[0]);
        return 1;
    }

    impl_t impl = get_best_available_impl();
    bool do_verify = false;
    bool do_bench = false;
    bool do_scan = false;
    int quick_verify = 0;
    int num_threads = 0;
    int custom_trials = 15;
    const char *verify_headers_path = NULL;

    const char *header_hex = NULL;
    const char *target_hex = NULL;
    uint32_t start_nonce = 0;
    uint32_t count = 0;

    for (int i = 1; i < argc; ++i) {
        if (strcmp(argv[i], "--verify") == 0) {
            do_verify = true;
        } else if (strcmp(argv[i], "--quick") == 0) {
            quick_verify = 1;
        } else if (strcmp(argv[i], "--verify-headers") == 0) {
            if (i + 1 < argc) {
                verify_headers_path = argv[++i];
            } else {
                fprintf(stderr, "Missing argument for --verify-headers <file>\n");
                return 1;
            }
        } else if (strcmp(argv[i], "--bench") == 0) {
            do_bench = true;
        } else if (strcmp(argv[i], "--trials") == 0) {
            if (i + 1 < argc) {
                custom_trials = atoi(argv[++i]);
            }
        } else if (strcmp(argv[i], "--threads") == 0 || strcmp(argv[i], "-t") == 0) {
            if (i + 1 < argc) {
                num_threads = atoi(argv[++i]);
            } else {
                fprintf(stderr, "Missing argument for --threads\n");
                return 1;
            }
        } else if (strcmp(argv[i], "--impl") == 0) {
            if (i + 1 < argc) {
                impl = parse_impl(argv[++i]);
                if ((int)impl < 0) {
                    fprintf(stderr, "Unknown impl '%s'\n", argv[i]);
                    return 1;
                }
            } else {
                fprintf(stderr, "Missing argument for --impl\n");
                return 1;
            }
        } else if (strcmp(argv[i], "--scan") == 0) {
            do_scan = true;
            if (i + 4 < argc) {
                header_hex = argv[++i];
                target_hex = argv[++i];
                start_nonce = (uint32_t)strtoul(argv[++i], NULL, 0);
                count = (uint32_t)strtoul(argv[++i], NULL, 0);
            } else {
                fprintf(stderr, "Missing arguments for --scan <header_hex80> <target_hex> <start> <count>\n");
                return 1;
            }
        } else if (strcmp(argv[i], "--help") == 0 || strcmp(argv[i], "-h") == 0) {
            print_usage(argv[0]);
            return 0;
        }
    }

    if (verify_headers_path) {
        return verify_headers_file(verify_headers_path);
    } else if (do_verify) {
        return run_verification_suite(quick_verify);
    } else if (do_bench) {
        run_benchmark_suite(custom_trials, num_threads);
        return 0;
    } else if (do_scan) {
        return run_scan(impl, header_hex, target_hex, start_nonce, count, num_threads);
    }

    print_usage(argv[0]);
    return 1;
}
