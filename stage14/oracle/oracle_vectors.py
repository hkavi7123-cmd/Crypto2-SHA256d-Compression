"""Stage 14 Oracle: Canonical Test Vectors and Test Blocks."""

from typing import Dict, Any, List

# Genesis block header bytes (first 76 bytes, without 4-byte nonce)
# Block header:
# version (4 bytes) = 01000000
# prev_block (32 bytes) = 0000000000000000000000000000000000000000000000000000000000000000
# merkle_root (32 bytes) = 3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a
# timestamp (4 bytes) = 29ab5f49 (1231006505)
# bits (4 bytes) = ffff001d (target = 0x00000000ffff0000000000000000000000000000000000000000000000000000)
# nonce (4 bytes) = 1dac2b7c (2083236893 in decimal, little-endian: 7c 2b ac 1d)

GENESIS_HEX = (
    "010000000000000000000000000000000000000000000000000000000000000000000000"
    "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d"
    "1dac2b7c"
)

GENESIS_HEADER_76 = bytes.fromhex(GENESIS_HEX)[:76]
GENESIS_NONCE = 2083236893  # 0x7c2bac1d in little-endian / 0x1dac2b7c in big-endian hex string
GENESIS_TARGET_BITS = 0x1d00ffff
GENESIS_TARGET_INT = 0x00000000FFFF0000000000000000000000000000000000000000000000000000
GENESIS_HASH_HEX = "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"

# Block 1 header (from real_headers.txt, Block 1 on Bitcoin mainnet)
BLOCK1_HEX = (
    "010000006fe28c0ab6f1b372c1a6a246ae63f74f931e8365e15a089c68d6190000000000"
    "982051fd1e4ba744bbbe680e1fee14677ba1a3c3540bf7b1cdb606e857233e0e61bc6649ffff001d"
    "01e36299"
)
BLOCK1_HEADER_76 = bytes.fromhex(BLOCK1_HEX)[:76]
BLOCK1_NONCE = 2573394689  # 0x9962e301 little-endian

TARGET_EASY = 1 << 255          # 50% pass rate
TARGET_MEDIUM = 1 << 252        # 1/16 pass rate
TARGET_HARD = 1 << 240          # 1/65536 pass rate
TARGET_VERY_HARD = 1 << 224     # 1/2^32 pass rate (typical difficulty)

TEST_NONCE_POOLS = {
    "boundary": [
        0x00000000, 0x00000001, 0x000000FF, 0x00000100,
        0x0000FFFF, 0x00010000, 0x00FFFFFF, 0x01000000,
        0x7FFFFFFF, 0x80000000, 0xFFFFFFFE, 0xFFFFFFFF
    ],
    "winning": [GENESIS_NONCE],
    "dense_small": list(range(256)),
}
