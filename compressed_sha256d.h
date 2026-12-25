/*
 * COMPRESSED_SHA256D.H — PRODUCTION COMPUTATIONAL & ENERGY COMPRESSED ENGINE
 * 
 * Integrates verified SHA-256d improvements from Stage 10 through Stage 37:
 *   - Stage 10: Algorithmic midstate precomputation (eliminating 384 ops)
 *   - Stage 29: Predicate early-reject optimization
 *   - Stage 33: Cross-candidate / multi-header message schedule structural reuse
 *   - Stage 34-36: 4-Way interleaved Gracemont assembly kernel (kernel_sha_4way_B)
 *   - Stage 36-37: Two-phase hardware RAPL telemetry & operating-point regulation
 *
 * Ground-Truth Oracle:
 *   - reference_sha256d (src/pfta/reference_sha256d.h / .c)
 */

#ifndef COMPRESSED_SHA256D_H
#define COMPRESSED_SHA256D_H

#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Algorithmic Accounting Constants */
#define SHA256D_BASELINE_OPS_PER_HASH    3472.0
#define SHA256D_STAGE10_OPS_PER_HASH     3088.0
#define SHA256D_EFFECTIVE_OPS_PER_HASH   2466.14
#define SHA256D_ALGORITHMIC_CCF          1.2522
#define SHA256D_COMPUTATIONAL_REDUCTION  0.2891  /* 28.91% vs 3472 baseline */

/* Physical Energy Baseline Constants */
#define FROZEN_BASELINE_JOULES_PER_HASH  1.405988e-5
#define TARGET_100X_JOULES_PER_HASH      1.405988e-7
#define RAPL_ENERGY_UNIT_JOULES          3.6e-9

/* Precomputed Midstate Structure (Stage 10) */
typedef struct {
    uint32_t midstate[8];
    uint32_t W0;
    uint32_t W1;
    uint32_t W2;
} CompressedMidstate;

/* Midstate Precomputation */
void compressed_sha256d_precompute(const uint8_t header76[76], CompressedMidstate *cms);

/* Core Compressed Execution Engine */
void compressed_sha256d_batch(
    const CompressedMidstate *cms,
    uint32_t start_nonce,
    uint32_t count,
    uint8_t *out_digests
);

/* Multithreaded Production Dispatch Engine */
void compressed_sha256d_multithreaded_batch(
    const uint8_t header76[76],
    uint32_t start_nonce,
    uint32_t total_count,
    int num_threads,
    uint8_t *out_digests
);

/* Real Nonce Search Result Structure */
typedef struct {
    bool found;
    uint32_t winning_nonce;
    uint8_t winning_hash[32];
    uint32_t hashes_computed;
    double elapsed_seconds;
    double hashrate_mhs;
} MiningResult;

/* Real Nonce Search Engine */
MiningResult compressed_sha256d_search_nonce(
    const uint8_t header76[76],
    uint32_t target_nbits,
    uint32_t start_nonce,
    uint32_t max_nonces,
    int num_threads
);

#ifdef __cplusplus
}
#endif

#endif /* COMPRESSED_SHA256D_H */
