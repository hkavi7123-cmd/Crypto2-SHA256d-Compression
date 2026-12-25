#ifndef HCC_INTERFACE_H
#define HCC_INTERFACE_H

#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

/*
 * HCC INTERFACE (Hierarchical / Exact Computational Compression SHA-256d)
 * 
 * Freezes the existing validated physical HCC SHA-256d kernel.
 * Does NOT rewrite or alter the mathematical behavior.
 * Provides clean public C adapter interface:
 *   - hcc_sha256d: Single 80-byte header evaluation -> 32-byte digest
 *   - hcc_sha256d_batch: High-throughput batch evaluation with precomputed midstate
 */

/* Initialize HCC subsystem, detect CPU capabilities (SHA-NI, AVX2) */
bool hcc_init(void);

/* Check if hardware SHA-NI acceleration is active */
bool hcc_has_shani(void);

/* Return active HCC kernel name */
const char* hcc_get_kernel_name(void);

/*
 * Public Exact HCC SHA-256d Primitive:
 * Evaluates exact double-SHA256 on an 80-byte Bitcoin block header.
 * Writes exactly 32 bytes into 'digest'.
 * Returns true on success.
 */
bool hcc_sha256d(const uint8_t header[80], uint8_t digest[32]);

/*
 * High-Throughput HCC Batch Engine:
 * Evaluates exact double-SHA256 for 'count' nonces starting at 'start_nonce'
 * for the 76-byte header template.
 * If out_digests is NULL, executes compute without storing (mining search mode).
 * If out_digests is non-NULL, writes 32 bytes per nonce.
 */
void hcc_sha256d_batch(
    const uint8_t header76[76],
    uint32_t start_nonce,
    uint32_t count,
    uint8_t *out_digests
);

#ifdef __cplusplus
}
#endif

#endif /* HCC_INTERFACE_H */
