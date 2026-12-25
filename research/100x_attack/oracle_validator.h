#ifndef ORACLE_VALIDATOR_H
#define ORACLE_VALIDATOR_H

#include <stdint.h>
#include <stdbool.h>

/* Reference canonical double-SHA256 (NIST FIPS 180-4 standard) */
void ref_oracle_sha256d(const uint8_t *data, size_t len, uint8_t digest[32]);

/* Reference single-SHA256 */
void ref_oracle_sha256(const uint8_t *data, size_t len, uint8_t digest[32]);

typedef struct {
    uint64_t total_vectors_tested;
    uint64_t false_positives;
    uint64_t false_negatives;
    uint64_t mismatches;
    bool passed;
} ExactnessReport;

/* Function pointer type for kernel under test */
typedef void (*KernelBatchFn)(
    const uint32_t midstate[8], uint32_t W0, uint32_t W1, uint32_t W2,
    uint32_t start_nonce, uint32_t count, uint8_t *out_digests
);

/* Run comprehensive 100,000+ vector validation gate */
bool oracle_validate_kernel(KernelBatchFn kernel_fn, ExactnessReport *out_report);

#endif /* ORACLE_VALIDATOR_H */
