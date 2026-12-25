/*
 * RESIDUAL_COMPRESSED_SHA256D.H — RESIDUAL COMPUTE EXPANSION ENGINE
 *
 * Implements the Residual-Expansive Computing Concept for SHA-256d:
 *   1. Generate exact current SHA-256d residual state (invariant base factorization)
 *   2. Identify independent residual computations across candidate nonces
 *   3. Construct a compact residual work representation (minimal memory footprint)
 *   4. Expand independent residual work across CPU execution lanes (SHA-NI / Gracemont E-cores)
 *   5. Execute those residual computations in parallel (4 threads, affinity 0x0F00)
 *   6. Reconstruct the exact final SHA-256d result
 *   7. Verify against reference_sha256d oracle (NIST FIPS 180-4)
 *   8. Account for EVERY operation used to construct, expand, execute, reconstruct, and verify
 *
 * Algorithmic Accounting Constants:
 *   - Reference Oracle Baseline: 3472.00 ops/hash
 *   - Stage 10 Midstate Baseline: 3088.00 ops/hash
 *   - Frozen Control Cost: 2466.14 ops/hash (compressed_sha256d.exe)
 *   - Canonical Energy Baseline: 1.405988e-5 J/hash
 */

#ifndef RESIDUAL_COMPRESSED_SHA256D_H
#define RESIDUAL_COMPRESSED_SHA256D_H

#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Accounting Standards */
#define SHA256D_BASELINE_OPS_PER_HASH      3472.0
#define SHA256D_STAGE10_OPS_PER_HASH       3088.0
#define SHA256D_CONTROL_OPS_PER_HASH       2466.14
#define SHA256D_CONTROL_CCF                1.2522
#define SHA256D_CONTROL_OVERALL_RATIO      1.4081  /* 3472 / 2466.14 */
#define SHA256D_CONTROL_OVERALL_REDUCTION  0.2897  /* 28.97% */
#define SHA256D_CONTROL_SUSTAINED_ECF      79.53

#define FROZEN_BASELINE_JOULES_PER_HASH    1.405988e-5
#define TARGET_100X_JOULES_PER_HASH        1.405988e-7
#define RAPL_ENERGY_UNIT_JOULES            3.6e-9

/* Compact Residual Base State (Factored Invariants) */
typedef struct {
    uint32_t midstate[8];    /* Chunk 1 midstate (32 bytes) */
    uint32_t W0;             /* Merkle root tail (4 bytes) */
    uint32_t W1;             /* Time (4 bytes) */
    uint32_t W2;             /* Bits (4 bytes) */
    uint32_t W16;            /* Schedule word 16 - nonce-invariant (4 bytes) */
    uint32_t W17;            /* Schedule word 17 - nonce-invariant (4 bytes) */
    uint32_t S_pre3[8];      /* State vector after rounds 0..2 before nonce injection (32 bytes) */
} ResidualBaseState;

/* Compact Residual Representation for a Vector Pack */
typedef struct {
    uint32_t base_nonce;
    uint32_t count;
    uint32_t delta_nonces[4]; /* Nonce offsets relative to base_nonce */
} ResidualVectorPack;

/* Operation Accounting Ledger */
typedef struct {
    uint64_t candidate_count;
    double c_construction;          /* State construction / midstate precomputation */
    double c_residual_extraction;   /* Extracting nonce differentials & invariant checks */
    double c_residual_expansion;    /* Expanding residual work across vector execution lanes */
    double c_parallel_execution;    /* Physical instructions / ops in execution lanes */
    double c_reconstruction;        /* Combining lane outputs, adding base IVs, memory unpack */
    double c_decoding;              /* Checking difficulty target / format */
    double c_verification;          /* Comparing against reference oracle */
    double c_total;                 /* Sum of all physical computational operations */
    double ops_per_hash;            /* C_total / candidate_count */
    double ccf_vs_baseline;         /* 3472.0 / ops_per_hash */
    double ccf_vs_control;          /* 2466.14 / ops_per_hash */
    double overall_reduction;       /* 1.0 - (ops_per_hash / 3472.0) */
    double incremental_reduction;   /* 1.0 - (ops_per_hash / 2466.14) */
    double scaling_exponent_alpha;  /* Fitted power law exponent C_total(N) ~ N^alpha */
    size_t memory_footprint_bytes;  /* Representation size in bytes */
    bool is_true_compression;       /* True if physical ops strictly reduced below control */
} ResidualAccountingLedger;

/* Pipeline Step 1: Generate exact current SHA-256d residual state */
void residual_generate_state(const uint8_t header76[76], ResidualBaseState *rbs, ResidualAccountingLedger *ledger);

/* Pipeline Step 2: Identify independent residual computations */
void residual_identify_independent_work(const ResidualBaseState *rbs, uint32_t start_nonce, uint32_t count, ResidualAccountingLedger *ledger);

/* Pipeline Step 3: Construct compact residual work representation */
void residual_construct_representation(const ResidualBaseState *rbs, uint32_t start_nonce, uint32_t count, ResidualAccountingLedger *ledger);

/* Pipeline Step 4 & 5: Expand residual work across execution lanes & execute in parallel */
void residual_expand_and_execute_parallel(
    const ResidualBaseState *rbs,
    uint32_t start_nonce,
    uint32_t count,
    int num_threads,
    uint8_t *out_digests,
    ResidualAccountingLedger *ledger
);

/* Pipeline Step 6: Reconstruct exact final SHA-256d result */
void residual_reconstruct_result(uint8_t *out_digests, uint32_t count, ResidualAccountingLedger *ledger);

/* Pipeline Step 7: Verify against reference_sha256d oracle */
int residual_verify_against_oracle(
    const uint8_t header76[76],
    uint32_t start_nonce,
    uint32_t count,
    const uint8_t *computed_digests,
    ResidualAccountingLedger *ledger
);

/* Scaling Test Protocol (N = 2^10 .. 2^24) */
void residual_run_scaling_test(void);

#ifdef __cplusplus
}
#endif

#endif /* RESIDUAL_COMPRESSED_SHA256D_H */
