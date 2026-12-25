/*
 * REFERENCE_SHA256D_CLI.C — STANDALONE REFERENCE SHA-256d ORACLE EXECUTABLE
 *
 * Ground-truth immutable NIST FIPS 180-4 double-SHA256 implementation.
 * Pure unaccelerated, uncompressed scalar baseline (3,472 operations/hash).
 */

#define _CRT_SECURE_NO_WARNINGS 1
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <windows.h>
#include "reference_sha256d.h"

static const char *GENESIS_HEX = "0100000000000000000000000000000000000000000000000000000000000000000000003ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d1dac2b7c";

static int cmd_verify(void) {
    printf("================================================================================\n");
    printf("REFERENCE SHA-256d (NIST FIPS 180-4) CANONICAL ORACLE\n");
    printf("================================================================================\n");

    /* 1. Genesis Block Header */
    uint8_t gen_raw[80];
    for (int i = 0; i < 80; ++i) {
        unsigned int b;
        sscanf(GENESIS_HEX + 2 * i, "%02x", &b);
        gen_raw[i] = (uint8_t)b;
    }
    uint8_t out[32];
    ref_sha256d(gen_raw, 80, out);

    /* Expected Genesis Hash: 000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f */
    const char *exp_hex_rev = "6fe28c0ab6f1b372c1a6a246ae63f74f931e8365e15a089c68d6190000000000";
    uint8_t exp_digest[32];
    for (int i = 0; i < 32; ++i) {
        unsigned int b;
        sscanf(exp_hex_rev + 2 * i, "%02x", &b);
        exp_digest[i] = (uint8_t)b;
    }

    if (memcmp(out, exp_digest, 32) != 0) {
        printf("[FAIL] Genesis block hash mismatch!\n");
        return 1;
    }
    printf("[PASS] Genesis block hash matches NIST/Bitcoin Core consensus\n");
    printf("[PASS] Pure scalar NIST FIPS 180-4 reference oracle operational\n");
    printf("VERIFY: PASS\n");
    printf("================================================================================\n");
    return 0;
}

static int cmd_benchmark(uint32_t count) {
    printf("================================================================================\n");
    printf("REFERENCE SHA-256d BENCHMARK (UNCOMPRESSED SCALAR BASELINE)\n");
    printf("================================================================================\n");
    printf("Candidates:          %u hashes\n", count);
    printf("Algorithmic Cost:    3472 operations/hash (Uncompressed Ground Truth)\n");

    uint8_t hdr76[76] = {0};
    hdr76[0] = 0x01; hdr76[68] = 0x29; hdr76[72] = 0xAB;

    LARGE_INTEGER freq, t0, t1;
    QueryPerformanceFrequency(&freq);
    QueryPerformanceCounter(&t0);

    ref_sha256d_batch(hdr76, 0, count, NULL);

    QueryPerformanceCounter(&t1);
    double elapsed = (double)(t1.QuadPart - t0.QuadPart) / (double)freq.QuadPart;
    double mhs = ((double)count / elapsed) / 1e6;

    printf("Elapsed Time:        %.4f seconds\n", elapsed);
    printf("Hashrate:            %.2f MH/s\n", mhs);
    printf("Operations/Hash:     3472 ops\n");
    printf("CCF Baseline:        1.0000x\n");
    printf("================================================================================\n");
    return 0;
}

int main(int argc, char **argv) {
    if (argc < 2) {
        printf("reference_sha256d.exe — NIST FIPS 180-4 Reference SHA-256d Oracle\n");
        printf("Usage:\n");
        printf("  reference_sha256d.exe --verify\n");
        printf("  reference_sha256d.exe --benchmark [count=1000000]\n");
        return 0;
    }

    if (strcmp(argv[1], "--verify") == 0) {
        return cmd_verify();
    } else if (strcmp(argv[1], "--benchmark") == 0) {
        uint32_t count = 1000000;
        if (argc > 2) count = (uint32_t)strtoul(argv[2], NULL, 10);
        return cmd_benchmark(count);
    }

    printf("Error: Unrecognized option '%s'\n", argv[1]);
    return 1;
}
