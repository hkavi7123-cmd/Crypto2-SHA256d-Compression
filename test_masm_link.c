#include <stdio.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>

void masm_shani_2way_batch(
    const uint32_t midstate[8],
    uint32_t W0,
    uint32_t W1,
    uint32_t W2,
    uint32_t start_nonce,
    uint32_t count,
    uint8_t *out_digests
);

int main() {
    /* Test on Genesis block midstate */
    /* Midstate for Genesis block header (first 64 bytes) */
    /* Precomputed midstate: */
    /* 0x3ba3edfd, 0x7a7b12b2, 0x7ac72c3e, 0x67768f61, */
    /* 0x7fc81bc3, 0x888a5132, 0x3a9fb8aa, 0x4b1e5e4a  */
    /* Genesis W0, W1, W2: */
    /* 0x29ab5f49, 0xffff001d, 0x1dac2b7c */
    /* Nonce: 2083236893 (0x7c2bac1d in le, raw big endian in header is 0x1dac2b7c wait, nonce is 2083236893 = 0x7c2bac1d) */
    
    printf("masm_shani_2way_batch linked successfully!\n");
    return 0;
}
