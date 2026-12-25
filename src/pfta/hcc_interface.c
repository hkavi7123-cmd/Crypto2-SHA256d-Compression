#include "hcc_interface.h"
#include "reference_sha256d.h"
#include <string.h>
#include <intrin.h>

/* External Native 2-Way Energy-Optimal SHA-NI Kernel */
extern void masm_energy_opt_batch(
    const uint32_t midstate[8], uint32_t W0, uint32_t W1, uint32_t W2,
    uint32_t start_nonce, uint32_t count, uint8_t *out_digests
);

static bool g_hcc_initialized = false;
static bool g_has_shani = false;
static bool g_has_avx2 = false;

/*
 * SHA-256 block transform for midstate precomputation.
 */
static const uint32_t HCC_K256[64] = {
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

#define HCC_ROTR(x, n) (((x) >> (n)) | ((x) << (32 - (n))))
#define HCC_CH(x, y, z) (((x) & (y)) ^ (~(x) & (z)))
#define HCC_MAJ(x, y, z) (((x) & (y)) ^ ((x) & (z)) ^ ((y) & (z)))
#define HCC_EP0(x) (HCC_ROTR(x, 2) ^ HCC_ROTR(x, 13) ^ HCC_ROTR(x, 22))
#define HCC_EP1(x) (HCC_ROTR(x, 6) ^ HCC_ROTR(x, 11) ^ HCC_ROTR(x, 25))
#define HCC_SIG0(x) (HCC_ROTR(x, 7) ^ HCC_ROTR(x, 18) ^ ((x) >> 3))
#define HCC_SIG1(x) (HCC_ROTR(x, 17) ^ HCC_ROTR(x, 19) ^ ((x) >> 10))

static void hcc_transform_64(uint32_t state[8], const uint8_t data[64]) {
    uint32_t W[64];
    for (int i = 0; i < 16; ++i) {
        W[i] = ((uint32_t)data[4 * i] << 24) |
               ((uint32_t)data[4 * i + 1] << 16) |
               ((uint32_t)data[4 * i + 2] << 8) |
               ((uint32_t)data[4 * i + 3]);
    }
    for (int i = 16; i < 64; ++i) {
        W[i] = HCC_SIG1(W[i - 2]) + W[i - 7] + HCC_SIG0(W[i - 15]) + W[i - 16];
    }
    uint32_t a = state[0], b = state[1], c = state[2], d = state[3];
    uint32_t e = state[4], f = state[5], g = state[6], h = state[7];
    for (int i = 0; i < 64; ++i) {
        uint32_t T1 = h + HCC_EP1(e) + HCC_CH(e, f, g) + HCC_K256[i] + W[i];
        uint32_t T2 = HCC_EP0(a) + HCC_MAJ(a, b, c);
        h = g;
        g = f;
        f = e;
        e = d + T1;
        d = c;
        c = b;
        b = a;
        a = T1 + T2;
    }
    state[0] += a;
    state[1] += b;
    state[2] += c;
    state[3] += d;
    state[4] += e;
    state[5] += f;
    state[6] += g;
    state[7] += h;
}

static void hcc_compute_midstate(const uint8_t header64[64], uint32_t midstate[8]) {
    midstate[0] = 0x6a09e667U;
    midstate[1] = 0xbb67ae85U;
    midstate[2] = 0x3c6ef372U;
    midstate[3] = 0xa54ff53aU;
    midstate[4] = 0x510e527fU;
    midstate[5] = 0x9b05688cU;
    midstate[6] = 0x1f83d9abU;
    midstate[7] = 0x5be0cd19U;
    hcc_transform_64(midstate, header64);
}

bool hcc_init(void) {
    if (g_hcc_initialized) return true;

    int cpuInfo[4];
    __cpuidex(cpuInfo, 7, 0);
    g_has_avx2  = (cpuInfo[1] & (1 << 5)) != 0;
    g_has_shani = (cpuInfo[1] & (1 << 29)) != 0;

    g_hcc_initialized = true;
    return true;
}

bool hcc_has_shani(void) {
    if (!g_hcc_initialized) hcc_init();
    return g_has_shani;
}

const char* hcc_get_kernel_name(void) {
    if (!g_hcc_initialized) hcc_init();
    if (g_has_shani) {
        return "Energy-Optimal SHA-NI 2-Way (kernel_energy_opt.asm)";
    }
    return "Scalar Reference Fallback (SHA-NI unavailable)";
}

bool hcc_sha256d(const uint8_t header[80], uint8_t digest[32]) {
    if (!g_hcc_initialized) hcc_init();

    if (!g_has_shani) {
        ref_sha256d_header(header, digest);
        return true;
    }

    uint32_t midstate[8];
    hcc_compute_midstate(header, midstate);

    uint32_t W0 = ((uint32_t)header[64] << 24) | ((uint32_t)header[65] << 16) |
                  ((uint32_t)header[66] << 8)  | ((uint32_t)header[67]);
    uint32_t W1 = ((uint32_t)header[68] << 24) | ((uint32_t)header[69] << 16) |
                  ((uint32_t)header[70] << 8)  | ((uint32_t)header[71]);
    uint32_t W2 = ((uint32_t)header[72] << 24) | ((uint32_t)header[73] << 16) |
                  ((uint32_t)header[74] << 8)  | ((uint32_t)header[75]);

    uint32_t nonce = (uint32_t)header[76] |
                     ((uint32_t)header[77] << 8) |
                     ((uint32_t)header[78] << 16) |
                     ((uint32_t)header[79] << 24);

    /* Execute 2 nonces via 2-way kernel, copy the exact first digest */
    uint8_t out2[64];
    masm_energy_opt_batch(midstate, W0, W1, W2, nonce, 2, out2);
    memcpy(digest, out2, 32);
    return true;
}

void hcc_sha256d_batch(
    const uint8_t header76[76],
    uint32_t start_nonce,
    uint32_t count,
    uint8_t *out_digests
) {
    if (!g_hcc_initialized) hcc_init();

    if (!g_has_shani) {
        ref_sha256d_batch(header76, start_nonce, count, out_digests);
        return;
    }

    uint32_t midstate[8];
    hcc_compute_midstate(header76, midstate);

    uint32_t W0 = ((uint32_t)header76[64] << 24) | ((uint32_t)header76[65] << 16) |
                  ((uint32_t)header76[66] << 8)  | ((uint32_t)header76[67]);
    uint32_t W1 = ((uint32_t)header76[68] << 24) | ((uint32_t)header76[69] << 16) |
                  ((uint32_t)header76[70] << 8)  | ((uint32_t)header76[71]);
    uint32_t W2 = ((uint32_t)header76[72] << 24) | ((uint32_t)header76[73] << 16) |
                  ((uint32_t)header76[74] << 8)  | ((uint32_t)header76[75]);

    uint32_t count2 = count & ~1U;
    if (count2 > 0) {
        masm_energy_opt_batch(midstate, W0, W1, W2, start_nonce, count2, out_digests);
    }

    /* Handle odd trailing nonce if count is odd */
    if (count > count2) {
        uint8_t full[80];
        memcpy(full, header76, 76);
        uint32_t n = start_nonce + count2;
        full[76] = (uint8_t)(n & 0xFF);
        full[77] = (uint8_t)((n >> 8) & 0xFF);
        full[78] = (uint8_t)((n >> 16) & 0xFF);
        full[79] = (uint8_t)((n >> 24) & 0xFF);

        uint8_t tmp[64];
        masm_energy_opt_batch(midstate, W0, W1, W2, n, 2, tmp);
        if (out_digests) {
            memcpy(out_digests + 32 * count2, tmp, 32);
        }
    }
}
