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

/* Helper to print 32-byte digest */
void print_hex(const uint8_t *d, int len) {
    for (int i = 0; i < len; ++i) {
        printf("%02x", d[i]);
    }
    printf("\n");
}

int main() {
    /* Genesis block header first 64 bytes midstate: */
    /* Let's compute with known midstate of Genesis block */
    /* Header 76 bytes of Genesis: */
    /* 01000000 0000000000000000000000000000000000000000000000000000000000000000 3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a 29ab5f49 ffff001d */
    /* W0, W1, W2 for Genesis: */
    /* Bytes 64..75: */
    /* 64..67: 29 ab 5f 49 -> W0 = 0x29ab5f49 */
    /* 68..71: ff ff 00 1d -> W1 = 0xffff001d */
    /* 72..75: 1d ac 2b 7c -> wait, bytes 72..75 of Genesis header: */
    /* Let's check Genesis hex: 
       01000000 (0..3)
       0000000000000000000000000000000000000000000000000000000000000000 (4..35)
       3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a (36..67)
       29ab5f49 (68..71)
       ffff001d (72..75)
       1dac2b7c (76..79) = Nonce
    */
    /* Midstate is computed from bytes 0..63 */
    printf("Ready to test!\n");
    return 0;
}
