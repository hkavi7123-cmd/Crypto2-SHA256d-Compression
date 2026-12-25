#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
#include "../../src/pfta/hcc_interface.h"
#include "../../src/pfta/reference_sha256d.h"

int main(void) {
    printf("--- Running test_hcc_interface ---\n");

    bool ok = hcc_init();
    assert(ok);
    printf("  [INFO] Active kernel: %s (SHA-NI: %s)\n",
           hcc_get_kernel_name(), hcc_has_shani() ? "YES" : "NO");

    /* Genesis Block Header */
    const char *gen_hex = "0100000000000000000000000000000000000000000000000000000000000000000000003ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d1dac2b7c";
    uint8_t gen_raw[80];
    for (int i = 0; i < 80; ++i) {
        unsigned int b;
        sscanf(gen_hex + 2 * i, "%02x", &b);
        gen_raw[i] = (uint8_t)b;
    }

    /* 1. Single hash test */
    uint8_t hcc_digest[32];
    uint8_t ref_digest[32];
    hcc_sha256d(gen_raw, hcc_digest);
    ref_sha256d_header(gen_raw, ref_digest);
    assert(memcmp(hcc_digest, ref_digest, 32) == 0);
    printf("  [PASS] Single header hcc_sha256d exact match\n");

    /* 2. Boundary Nonce tests */
    uint32_t boundary_nonces[] = {0, 1, 0x55555555, 0xAAAAAAAA, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFE, 0xFFFFFFFF};
    int num_b = sizeof(boundary_nonces) / sizeof(boundary_nonces[0]);
    for (int i = 0; i < num_b; ++i) {
        uint8_t hdr[80];
        memcpy(hdr, gen_raw, 76);
        uint32_t n = boundary_nonces[i];
        hdr[76] = (uint8_t)(n & 0xFF);
        hdr[77] = (uint8_t)((n >> 8) & 0xFF);
        hdr[78] = (uint8_t)((n >> 16) & 0xFF);
        hdr[79] = (uint8_t)((n >> 24) & 0xFF);

        hcc_sha256d(hdr, hcc_digest);
        ref_sha256d_header(hdr, ref_digest);
        assert(memcmp(hcc_digest, ref_digest, 32) == 0);
    }
    printf("  [PASS] Boundary nonces verified exact\n");

    /* 3. Batch tests: both even and odd batch counts */
    int test_batches[] = {1, 2, 3, 4, 7, 16, 33, 64};
    int num_batches = sizeof(test_batches) / sizeof(test_batches[0]);

    for (int b = 0; b < num_batches; ++b) {
        int count = test_batches[b];
        uint8_t *hcc_batch_out = (uint8_t*)malloc(32 * count);
        uint8_t *ref_batch_out = (uint8_t*)malloc(32 * count);

        hcc_sha256d_batch(gen_raw, 0x5000 + b * 100, count, hcc_batch_out);
        ref_sha256d_batch(gen_raw, 0x5000 + b * 100, count, ref_batch_out);

        for (int i = 0; i < count; ++i) {
            assert(memcmp(hcc_batch_out + 32 * i, ref_batch_out + 32 * i, 32) == 0);
        }

        free(hcc_batch_out);
        free(ref_batch_out);
    }
    printf("  [PASS] Batch sizes 1, 2, 3, 4, 7, 16, 33, 64 exact match\n");

    printf("ALL HCC INTERFACE TESTS PASSED\n");
    return 0;
}
