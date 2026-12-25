#ifndef REFERENCE_SHA256D_H
#define REFERENCE_SHA256D_H

#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

/*
 * Independent Reference SHA-256 and SHA-256d implementation.
 * Straightforward NIST FIPS 180-4 standard specification.
 * Completely independent of any hardware acceleration or HCC optimizations.
 * Serves as the immutable correctness oracle.
 */

void ref_sha256_init(uint32_t state[8]);
void ref_sha256_update(uint32_t state[8], const uint8_t *data, size_t len);
void ref_sha256_final(uint32_t state[8], const uint8_t *data, size_t rem_len, uint64_t total_bits, uint8_t out[32]);

void ref_sha256(const uint8_t *data, size_t len, uint8_t out[32]);
void ref_sha256d(const uint8_t *data, size_t len, uint8_t out[32]);

/*
 * Reference double-SHA256 evaluation for an 80-byte Bitcoin block header.
 * Writes 32-byte final digest into out_digest.
 */
void ref_sha256d_header(const uint8_t header[80], uint8_t out_digest[32]);

/*
 * Reference batch evaluation across a range of nonces for an 80-byte header template.
 * If out_digests is NULL, computes without storing (workload simulation).
 * If out_digests is non-NULL, stores 32 bytes per nonce.
 */
void ref_sha256d_batch(
    const uint8_t header76[76],
    uint32_t start_nonce,
    uint32_t count,
    uint8_t *out_digests
);

/*
 * Verifies that header[80] produces expected_digest[32].
 */
bool ref_sha256d_verify(const uint8_t header[80], const uint8_t expected_digest[32]);

#ifdef __cplusplus
}
#endif

#endif /* REFERENCE_SHA256D_H */
