#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

extern void masm_energy_opt_batch(
    const uint32_t midstate[8], uint32_t W0, uint32_t W1, uint32_t W2,
    uint32_t start_nonce, uint32_t count, uint8_t *out_digests
);

extern void masm_sha_4way_A_batch(
    const uint32_t midstate[8], uint32_t W0, uint32_t W1, uint32_t W2,
    uint32_t start_nonce, uint32_t count, uint8_t *out_digests
);

extern void masm_sha_4way_B_batch(
    const uint32_t midstate[8], uint32_t W0, uint32_t W1, uint32_t W2,
    uint32_t start_nonce, uint32_t count, uint8_t *out_digests
);

int main() {
    uint32_t midstate[8] = {
        0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
        0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19
    };
    uint32_t W0 = 0x12345678, W1 = 0x9abcdef0, W2 = 0xdeadbeef;
    uint32_t test_counts[] = {4, 8, 12, 16, 20, 100, 500, 1000};

    printf("=== TESTING CANDIDATE B ===\n");
    for (int t = 0; t < 8; ++t) {
        uint32_t count = test_counts[t];
        uint8_t out_ref[1000 * 32];
        uint8_t out_b[1000 * 32];
        memset(out_ref, 0, sizeof(out_ref));
        memset(out_b, 0, sizeof(out_b));

        masm_energy_opt_batch(midstate, W0, W1, W2, 100, count, out_ref);
        masm_sha_4way_B_batch(midstate, W0, W1, W2, 100, count, out_b);

        if (memcmp(out_ref, out_b, count * 32) != 0) {
            printf("MISMATCH Candidate B at count %u!\n", count);
            return 1;
        }
    }
    printf("Candidate B: ALL 8 BATCHES PASSED BIT-FOR-BIT EXACT!\n\n");

    printf("=== TESTING CANDIDATE A ===\n");
    for (int t = 0; t < 8; ++t) {
        uint32_t count = test_counts[t];
        uint8_t out_ref[1000 * 32];
        uint8_t out_a[1000 * 32];
        memset(out_ref, 0, sizeof(out_ref));
        memset(out_a, 0, sizeof(out_a));

        masm_energy_opt_batch(midstate, W0, W1, W2, 100, count, out_ref);
        masm_sha_4way_A_batch(midstate, W0, W1, W2, 100, count, out_a);

        if (memcmp(out_ref, out_a, count * 32) != 0) {
            printf("MISMATCH Candidate A at count %u!\n", count);
            for (uint32_t i = 0; i < count; ++i) {
                if (memcmp(out_ref + 32*i, out_a + 32*i, 32) != 0) {
                    printf("  Candidate A: First mismatch at nonce index %u\n", i);
                    break;
                }
            }
            return 1;
        }
    }
    printf("Candidate A: ALL 8 BATCHES PASSED BIT-FOR-BIT EXACT!\n\n");
    printf("ALL CANDIDATES VERIFIED: EXACT BIT-FOR-BIT PARITY WITH ORACLE.\n");
    return 0;
}
