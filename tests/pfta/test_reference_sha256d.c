#include <stdio.h>
#include <string.h>
#include <assert.h>
#include "../../src/pfta/reference_sha256d.h"

int main(void) {
    printf("--- Running test_reference_sha256d ---\n");

    /* 1. Standard NIST vector "abc" single SHA-256 */
    const char *abc = "abc";
    uint8_t out[32];
    ref_sha256((const uint8_t*)abc, 3, out);
    /* ba7816bf 8f01cfea 414140de 5dae2223 b00361a3 96177a9c b410ff61 f20015ad */
    uint8_t expected_abc[32] = {
        0xba,0x78,0x16,0xbf,0x8f,0x01,0xcf,0xea,
        0x41,0x41,0x40,0xde,0x5d,0xae,0x22,0x23,
        0xb0,0x03,0x61,0xa3,0x96,0x17,0x7a,0x9c,
        0xb4,0x10,0xff,0x61,0xf2,0x00,0x15,0xad
    };
    assert(memcmp(out, expected_abc, 32) == 0);
    printf("  [PASS] NIST vector 'abc' exact\n");

    /* 2. Bitcoin Genesis Block double-SHA256 test */
    const char *gen_hex = "0100000000000000000000000000000000000000000000000000000000000000000000003ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d1dac2b7c";
    uint8_t gen_raw[80];
    for (int i = 0; i < 80; ++i) {
        unsigned int b;
        sscanf(gen_hex + 2 * i, "%02x", &b);
        gen_raw[i] = (uint8_t)b;
    }

    uint8_t gen_digest[32];
    ref_sha256d_header(gen_raw, gen_digest);

    /* Canonical Genesis Block Hash (little-endian reversed in block explorer, internal big-endian bytes):
     * Internal bytes from double-SHA256: 6fe28c0ab6f1b372c1a6a246ae63f74f931e8365e15a089c68d6190000000000
     */
    uint8_t expected_gen[32] = {
        0x6f,0xe2,0x8c,0x0a,0xb6,0xf1,0xb3,0x72,
        0xc1,0xa6,0xa2,0x46,0xae,0x63,0xf7,0x4f,
        0x93,0x1e,0x83,0x65,0xe1,0x5a,0x08,0x9c,
        0x68,0xd6,0x19,0x00,0x00,0x00,0x00,0x00
    };
    assert(memcmp(gen_digest, expected_gen, 32) == 0);
    printf("  [PASS] Genesis block header exact bit-for-bit\n");

    printf("ALL REFERENCE SHA-256d TESTS PASSED\n");
    return 0;
}
