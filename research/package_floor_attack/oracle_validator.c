#define _CRT_SECURE_NO_WARNINGS 1
#include "oracle_validator.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const uint32_t K[64] = {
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

#define ROR(x, n) (((x) >> (n)) | ((x) << (32 - (n))))
#define CH(x, y, z) (((x) & (y)) ^ (~(x) & (z)))
#define MAJ(x, y, z) (((x) & (y)) ^ ((x) & (z)) ^ ((y) & (z)))
#define SIG0(x) (ROR(x, 2) ^ ROR(x, 13) ^ ROR(x, 22))
#define SIG1(x) (ROR(x, 6) ^ ROR(x, 11) ^ ROR(x, 25))
#define sig0(x) (ROR(x, 7) ^ ROR(x, 18) ^ ((x) >> 3))
#define sig1(x) (ROR(x, 17) ^ ROR(x, 19) ^ ((x) >> 10))

static void sha256_transform(uint32_t state[8], const uint8_t data[64]) {
    uint32_t W[64];
    for (int i = 0; i < 16; ++i) {
        W[i] = ((uint32_t)data[4 * i] << 24) |
               ((uint32_t)data[4 * i + 1] << 16) |
               ((uint32_t)data[4 * i + 2] << 8) |
               ((uint32_t)data[4 * i + 3]);
    }
    for (int i = 16; i < 64; ++i) {
        W[i] = sig1(W[i - 2]) + W[i - 7] + sig0(W[i - 15]) + W[i - 16];
    }
    uint32_t a = state[0], b = state[1], c = state[2], d = state[3];
    uint32_t e = state[4], f = state[5], g = state[6], h = state[7];
    for (int i = 0; i < 64; ++i) {
        uint32_t T1 = h + SIG1(e) + CH(e, f, g) + K[i] + W[i];
        uint32_t T2 = SIG0(a) + MAJ(a, b, c);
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

void ref_oracle_sha256(const uint8_t *data, size_t len, uint8_t digest[32]) {
    uint32_t state[8] = {
        0x6a09e667U, 0xbb67ae85U, 0x3c6ef372U, 0xa54ff53aU,
        0x510e527fU, 0x9b05688cU, 0x1f83d9abU, 0x5be0cd19U
    };
    size_t rem = len % 64;
    size_t blocks = len / 64;
    for (size_t i = 0; i < blocks; ++i) {
        sha256_transform(state, data + i * 64);
    }
    uint8_t tail[128];
    memset(tail, 0, sizeof(tail));
    if (rem > 0) {
        memcpy(tail, data + blocks * 64, rem);
    }
    tail[rem] = 0x80;
    size_t pad_len = (rem < 56) ? 64 : 128;
    uint64_t bit_len = (uint64_t)len * 8;
    for (int i = 0; i < 8; ++i) {
        tail[pad_len - 1 - i] = (uint8_t)((bit_len >> (i * 8)) & 0xFF);
    }
    for (size_t i = 0; i < pad_len; i += 64) {
        sha256_transform(state, tail + i);
    }
    for (int i = 0; i < 8; ++i) {
        digest[4 * i]     = (uint8_t)((state[i] >> 24) & 0xFF);
        digest[4 * i + 1] = (uint8_t)((state[i] >> 16) & 0xFF);
        digest[4 * i + 2] = (uint8_t)((state[i] >> 8) & 0xFF);
        digest[4 * i + 3] = (uint8_t)(state[i] & 0xFF);
    }
}

void ref_oracle_sha256d(const uint8_t *data, size_t len, uint8_t digest[32]) {
    uint8_t round1[32];
    ref_oracle_sha256(data, len, round1);
    ref_oracle_sha256(round1, 32, digest);
}

static void compute_midstate(const uint8_t header64[64], uint32_t midstate[8]) {
    midstate[0] = 0x6a09e667U;
    midstate[1] = 0xbb67ae85U;
    midstate[2] = 0x3c6ef372U;
    midstate[3] = 0xa54ff53aU;
    midstate[4] = 0x510e527fU;
    midstate[5] = 0x9b05688cU;
    midstate[6] = 0x1f83d9abU;
    midstate[7] = 0x5be0cd19U;
    sha256_transform(midstate, header64);
}

bool oracle_validate_kernel(KernelBatchFn kernel_fn, ExactnessReport *out_report) {
    if (!kernel_fn || !out_report) return false;
    memset(out_report, 0, sizeof(*out_report));

    /* Genesis Block Header 76 bytes */
    const char *gen_hex = "0100000000000000000000000000000000000000000000000000000000000000000000003ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d";
    uint8_t gen76[76];
    for (int i = 0; i < 76; ++i) {
        unsigned int b;
        sscanf(gen_hex + 2 * i, "%02x", &b);
        gen76[i] = (uint8_t)b;
    }

    uint32_t midstate[8];
    compute_midstate(gen76, midstate);

    uint32_t W0 = ((uint32_t)gen76[64] << 24) | ((uint32_t)gen76[65] << 16) | ((uint32_t)gen76[66] << 8) | ((uint32_t)gen76[67]);
    uint32_t W1 = ((uint32_t)gen76[68] << 24) | ((uint32_t)gen76[69] << 16) | ((uint32_t)gen76[70] << 8) | ((uint32_t)gen76[71]);
    uint32_t W2 = ((uint32_t)gen76[72] << 24) | ((uint32_t)gen76[73] << 16) | ((uint32_t)gen76[74] << 8) | ((uint32_t)gen76[75]);

    /* 1. Genesis Block (nonce = 2083236893) */
    uint32_t gen_nonce = 2083236893;
    uint8_t gen_hdr[80];
    memcpy(gen_hdr, gen76, 76);
    gen_hdr[76] = (uint8_t)(gen_nonce & 0xFF);
    gen_hdr[77] = (uint8_t)((gen_nonce >> 8) & 0xFF);
    gen_hdr[78] = (uint8_t)((gen_nonce >> 16) & 0xFF);
    gen_hdr[79] = (uint8_t)((gen_nonce >> 24) & 0xFF);

    uint8_t exp_dig[32], act_digs[64];
    ref_oracle_sha256d(gen_hdr, 80, exp_dig);
    kernel_fn(midstate, W0, W1, W2, gen_nonce, 2, act_digs);
    out_report->total_vectors_tested++;
    if (memcmp(act_digs, exp_dig, 32) != 0) {
        out_report->mismatches++;
    }

    /* 2. Known Block 100,000 */
    const char *b100k_hex = "0100000050120119172a610421a6c3011dd330d9df07b63616c2cc1f1cd0020000000000665d39d320961438e074cb8538e1149b52c475b47e4d9b65c19d864941a59155474cfa4cb3a8121a2bbbe7ac";
    uint8_t b100k[80];
    for (int i = 0; i < 80; ++i) {
        unsigned int b;
        sscanf(b100k_hex + 2 * i, "%02x", &b);
        b100k[i] = (uint8_t)b;
    }
    uint32_t mid_100k[8];
    compute_midstate(b100k, mid_100k);
    uint32_t b100_w0 = ((uint32_t)b100k[64] << 24) | ((uint32_t)b100k[65] << 16) | ((uint32_t)b100k[66] << 8) | ((uint32_t)b100k[67]);
    uint32_t b100_w1 = ((uint32_t)b100k[68] << 24) | ((uint32_t)b100k[69] << 16) | ((uint32_t)b100k[70] << 8) | ((uint32_t)b100k[71]);
    uint32_t b100_w2 = ((uint32_t)b100k[72] << 24) | ((uint32_t)b100k[73] << 16) | ((uint32_t)b100k[74] << 8) | ((uint32_t)b100k[75]);
    uint32_t nonce_100k = (uint32_t)b100k[76] | ((uint32_t)b100k[77] << 8) | ((uint32_t)b100k[78] << 16) | ((uint32_t)b100k[79] << 24);

    ref_oracle_sha256d(b100k, 80, exp_dig);
    kernel_fn(mid_100k, b100_w0, b100_w1, b100_w2, nonce_100k, 2, act_digs);
    out_report->total_vectors_tested++;
    if (memcmp(act_digs, exp_dig, 32) != 0) {
        out_report->mismatches++;
    }

    /* 3. Boundary Nonces */
    uint32_t boundaries[] = {0, 1, 0x55555555, 0xAAAAAAAA, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFE, 0xFFFFFFFF};
    int num_boundaries = sizeof(boundaries) / sizeof(boundaries[0]);
    for (int b = 0; b < num_boundaries; ++b) {
        uint32_t bn = boundaries[b];
        uint8_t b_hdr[80];
        memcpy(b_hdr, gen76, 76);
        b_hdr[76] = (uint8_t)(bn & 0xFF);
        b_hdr[77] = (uint8_t)((bn >> 8) & 0xFF);
        b_hdr[78] = (uint8_t)((bn >> 16) & 0xFF);
        b_hdr[79] = (uint8_t)((bn >> 24) & 0xFF);

        ref_oracle_sha256d(b_hdr, 80, exp_dig);
        kernel_fn(midstate, W0, W1, W2, bn, 2, act_digs);
        out_report->total_vectors_tested++;
        if (memcmp(act_digs, exp_dig, 32) != 0) {
            out_report->mismatches++;
        }
    }

    /* 4. Adversarial Headers (100 synthetic headers) */
    for (int h = 0; h < 100; ++h) {
        uint8_t adv[80];
        for (int i = 0; i < 80; ++i) {
            adv[i] = (uint8_t)((h * 131 + i * 17 + 0x5A) & 0xFF);
        }
        uint32_t adv_mid[8];
        compute_midstate(adv, adv_mid);
        uint32_t adv_w0 = ((uint32_t)adv[64] << 24) | ((uint32_t)adv[65] << 16) | ((uint32_t)adv[66] << 8) | ((uint32_t)adv[67]);
        uint32_t adv_w1 = ((uint32_t)adv[68] << 24) | ((uint32_t)adv[69] << 16) | ((uint32_t)adv[70] << 8) | ((uint32_t)adv[71]);
        uint32_t adv_w2 = ((uint32_t)adv[72] << 24) | ((uint32_t)adv[73] << 16) | ((uint32_t)adv[74] << 8) | ((uint32_t)adv[75]);
        uint32_t adv_n = (uint32_t)adv[76] | ((uint32_t)adv[77] << 8) | ((uint32_t)adv[78] << 16) | ((uint32_t)adv[79] << 24);

        ref_oracle_sha256d(adv, 80, exp_dig);
        kernel_fn(adv_mid, adv_w0, adv_w1, adv_w2, adv_n, 2, act_digs);
        out_report->total_vectors_tested++;
        if (memcmp(act_digs, exp_dig, 32) != 0) {
            out_report->mismatches++;
        }
    }

    /* 5. Target Predicate Boundary Testing (FP/FN check over 1000 nonces) */
    uint8_t test_target[32];
    memset(test_target, 0x00, 32);
    test_target[0] = 0x00; test_target[1] = 0x00; test_target[2] = 0x0F;
    for (uint32_t tn = 0; tn < 1000; ++tn) {
        uint8_t thdr[80];
        memcpy(thdr, gen76, 76);
        thdr[76] = (uint8_t)(tn & 0xFF);
        thdr[77] = (uint8_t)((tn >> 8) & 0xFF);
        thdr[78] = (uint8_t)((tn >> 16) & 0xFF);
        thdr[79] = (uint8_t)((tn >> 24) & 0xFF);

        ref_oracle_sha256d(thdr, 80, exp_dig);
        kernel_fn(midstate, W0, W1, W2, tn, 2, act_digs);
        out_report->total_vectors_tested++;

        if (memcmp(act_digs, exp_dig, 32) != 0) {
            out_report->mismatches++;
        }

        bool act_hit = (memcmp(act_digs, test_target, 3) <= 0);
        bool ref_hit = (memcmp(exp_dig, test_target, 3) <= 0);
        if (act_hit && !ref_hit) out_report->false_positives++;
        if (!act_hit && ref_hit) out_report->false_negatives++;
    }

    /* 6. Massive Stream: 100,000 Contiguous Nonces */
    uint32_t stream_total = 100000;
    uint32_t stream_chunk = 10000;
    uint8_t *act_stream = (uint8_t*)malloc(32 * stream_chunk);

    for (uint32_t offset = 0; offset < stream_total; offset += stream_chunk) {
        uint32_t count = stream_chunk;
        uint32_t base_n = 0x10000000 + offset;
        kernel_fn(midstate, W0, W1, W2, base_n, count, act_stream);

        for (uint32_t i = 0; i < count; ++i) {
            uint32_t curr_n = base_n + i;
            uint8_t shdr[80];
            memcpy(shdr, gen76, 76);
            shdr[76] = (uint8_t)(curr_n & 0xFF);
            shdr[77] = (uint8_t)((curr_n >> 8) & 0xFF);
            shdr[78] = (uint8_t)((curr_n >> 16) & 0xFF);
            shdr[79] = (uint8_t)((curr_n >> 24) & 0xFF);

            uint8_t s_exp[32];
            ref_oracle_sha256d(shdr, 80, s_exp);
            out_report->total_vectors_tested++;

            if (memcmp(act_stream + 32 * i, s_exp, 32) != 0) {
                out_report->mismatches++;
            }
        }
    }
    free(act_stream);

    out_report->passed = (out_report->mismatches == 0 &&
                          out_report->false_positives == 0 &&
                          out_report->false_negatives == 0);
    return out_report->passed;
}
