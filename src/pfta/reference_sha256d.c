#include "reference_sha256d.h"
#include <string.h>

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

#define ROTR(x, n) (((x) >> (n)) | ((x) << (32 - (n))))
#define CH(x, y, z) (((x) & (y)) ^ (~(x) & (z)))
#define MAJ(x, y, z) (((x) & (y)) ^ ((x) & (z)) ^ ((y) & (z)))
#define EP0(x) (ROTR(x, 2) ^ ROTR(x, 13) ^ ROTR(x, 22))
#define EP1(x) (ROTR(x, 6) ^ ROTR(x, 11) ^ ROTR(x, 25))
#define SIG0(x) (ROTR(x, 7) ^ ROTR(x, 18) ^ ((x) >> 3))
#define SIG1(x) (ROTR(x, 17) ^ ROTR(x, 19) ^ ((x) >> 10))

static void ref_sha256_transform(uint32_t state[8], const uint8_t data[64]) {
    uint32_t W[64];
    for (int i = 0; i < 16; ++i) {
        W[i] = ((uint32_t)data[4 * i] << 24) |
               ((uint32_t)data[4 * i + 1] << 16) |
               ((uint32_t)data[4 * i + 2] << 8) |
               ((uint32_t)data[4 * i + 3]);
    }
    for (int i = 16; i < 64; ++i) {
        W[i] = SIG1(W[i - 2]) + W[i - 7] + SIG0(W[i - 15]) + W[i - 16];
    }
    uint32_t a = state[0], b = state[1], c = state[2], d = state[3];
    uint32_t e = state[4], f = state[5], g = state[6], h = state[7];
    for (int i = 0; i < 64; ++i) {
        uint32_t T1 = h + EP1(e) + CH(e, f, g) + K256[i] + W[i];
        uint32_t T2 = EP0(a) + MAJ(a, b, c);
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

void ref_sha256_init(uint32_t state[8]) {
    state[0] = 0x6a09e667U;
    state[1] = 0xbb67ae85U;
    state[2] = 0x3c6ef372U;
    state[3] = 0xa54ff53aU;
    state[4] = 0x510e527fU;
    state[5] = 0x9b05688cU;
    state[6] = 0x1f83d9abU;
    state[7] = 0x5be0cd19U;
}

void ref_sha256(const uint8_t *data, size_t len, uint8_t out[32]) {
    uint32_t state[8];
    ref_sha256_init(state);

    size_t full = len / 64;
    for (size_t i = 0; i < full; ++i) {
        ref_sha256_transform(state, data + i * 64);
    }

    size_t rem = len % 64;
    uint8_t buf[64] = {0};
    memcpy(buf, data + full * 64, rem);
    buf[rem] = 0x80;

    if (rem >= 56) {
        ref_sha256_transform(state, buf);
        memset(buf, 0, 64);
    }

    uint64_t bits = (uint64_t)len * 8;
    for (int i = 0; i < 8; ++i) {
        buf[63 - i] = (uint8_t)(bits >> (8 * i));
    }
    ref_sha256_transform(state, buf);

    for (int i = 0; i < 8; ++i) {
        out[4 * i]     = (uint8_t)(state[i] >> 24);
        out[4 * i + 1] = (uint8_t)(state[i] >> 16);
        out[4 * i + 2] = (uint8_t)(state[i] >> 8);
        out[4 * i + 3] = (uint8_t)(state[i]);
    }
}

void ref_sha256d(const uint8_t *data, size_t len, uint8_t out[32]) {
    uint8_t mid[32];
    ref_sha256(data, len, mid);
    ref_sha256(mid, 32, out);
}

void ref_sha256d_header(const uint8_t header[80], uint8_t out_digest[32]) {
    ref_sha256d(header, 80, out_digest);
}

void ref_sha256d_batch(
    const uint8_t header76[76],
    uint32_t start_nonce,
    uint32_t count,
    uint8_t *out_digests
) {
    uint8_t hdr[80];
    memcpy(hdr, header76, 76);
    uint8_t digest[32];

    for (uint32_t i = 0; i < count; ++i) {
        uint32_t n = start_nonce + i;
        hdr[76] = (uint8_t)(n & 0xFF);
        hdr[77] = (uint8_t)((n >> 8) & 0xFF);
        hdr[78] = (uint8_t)((n >> 16) & 0xFF);
        hdr[79] = (uint8_t)((n >> 24) & 0xFF);

        ref_sha256d(hdr, 80, out_digests ? (out_digests + 32 * i) : digest);
    }
}

bool ref_sha256d_verify(const uint8_t header[80], const uint8_t expected_digest[32]) {
    uint8_t actual[32];
    ref_sha256d(header, 80, actual);
    return memcmp(actual, expected_digest, 32) == 0;
}
