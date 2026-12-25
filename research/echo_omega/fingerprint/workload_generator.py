"""Phase 1: Structured Workload Generator for ECHO-Ω.

Defines exact Bitcoin block header structures:
1. Sequential Nonces: x_i = x_0 + i
2. Strided Nonces: x_i = x_0 + i * Delta
3. Multiple Independent Nonce Ranges
4. Varying Extranonce (modifies Merkle root, altering Block 0 midstate)
5. Varying Timestamp (modifies Word 1 of Block 1)
6. Varying Header Fields (version, bits, etc.)
7. Arbitrary Random Headers
"""

import struct
import hashlib
from typing import List, Tuple, Dict, Any

# Canonical Bitcoin Genesis Header (80 bytes)
# Nonce is at bytes 76..80 (little-endian uint32: 2083236893 = 0x7c2bac1d)
GENESIS_HEX = (
    "01000000"  # version = 1
    "0000000000000000000000000000000000000000000000000000000000000000"  # prev_hash
    "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a"  # merkle_root
    "29ab5f49"  # timestamp = 1231006505 (2009-01-03 18:15:05)
    "ffff001d"  # bits = 0x1d00ffff
    "1dac2b7c"  # nonce = 2083236893 (little-endian: 1d ac 2b 7c)
)
GENESIS_BYTES = bytes.fromhex(GENESIS_HEX)
GENESIS_HEADER_76 = GENESIS_BYTES[:76]
GENESIS_NONCE = struct.unpack("<I", GENESIS_BYTES[76:80])[0]

# Block 100,000 Header (80 bytes) as defined in test_exactness_gate.c
BLOCK_100K_HEX = (
    "01000000"
    "50120119172a610421a6c3011dd330d9df07b63616c2cc1f1cd0020000000000"
    "665d39d320961438e074cb8538e1149b52c475b47e4d9b65c19d864941a59155"
    "474cfa4c"  # timestamp
    "b3a8121a"  # bits
    "2bbbe7ac"  # nonce = 2894541354 (0xace7bb2b)
)
BLOCK_100K_BYTES = bytes.fromhex(BLOCK_100K_HEX)
BLOCK_100K_HEADER_76 = BLOCK_100K_BYTES[:76]
BLOCK_100K_NONCE = 2894541354


def make_header_80(header_76: bytes, nonce: int) -> bytes:
    """Combines 76-byte header prefix with little-endian 32-bit nonce."""
    assert len(header_76) == 76, f"Header prefix must be 76 bytes, got {len(header_76)}"
    return header_76 + struct.pack("<I", nonce & 0xFFFFFFFF)


def generate_sequential_nonces(header_76: bytes, start_nonce: int, n: int) -> List[bytes]:
    """Generates n consecutive headers: nonce = start_nonce + i."""
    return [make_header_80(header_76, (start_nonce + i) & 0xFFFFFFFF) for i in range(n)]


def generate_strided_nonces(header_76: bytes, start_nonce: int, delta: int, n: int) -> List[bytes]:
    """Generates n strided headers: nonce = start_nonce + i * delta."""
    return [make_header_80(header_76, (start_nonce + i * delta) & 0xFFFFFFFF) for i in range(n)]


def generate_independent_nonce_ranges(header_76: bytes, base_nonces: List[int], count_per_range: int) -> List[bytes]:
    """Generates multiple independent continuous nonce ranges."""
    res = []
    for base in base_nonces:
        res.extend(generate_sequential_nonces(header_76, base, count_per_range))
    return res


def generate_extranonce_variations(base_header_76: bytes, extranonces: List[int], nonce: int) -> List[bytes]:
    """Generates headers with varying extranonce by mutating the merkle root (bytes 36..68)."""
    headers = []
    for en in extranonces:
        # Mutate the last 4 bytes of merkle root with extranonce
        mr = list(base_header_76[36:68])
        en_bytes = struct.pack("<I", en & 0xFFFFFFFF)
        for b_idx in range(4):
            mr[28 + b_idx] = en_bytes[b_idx]
        new_hdr76 = base_header_76[:36] + bytes(mr) + base_header_76[68:]
        headers.append(make_header_80(new_hdr76, nonce))
    return headers


def generate_timestamp_variations(base_header_76: bytes, delta_seconds: List[int], nonce: int) -> List[bytes]:
    """Generates headers with varying timestamp (bytes 68..72)."""
    orig_time = struct.unpack("<I", base_header_76[68:72])[0]
    headers = []
    for dt in delta_seconds:
        new_time = (orig_time + dt) & 0xFFFFFFFF
        new_hdr76 = base_header_76[:68] + struct.pack("<I", new_time) + base_header_76[72:]
        headers.append(make_header_80(new_hdr76, nonce))
    return headers


def sha256d_oracle(data: bytes) -> bytes:
    """Canonical ground truth SHA-256d oracle."""
    return hashlib.sha256(hashlib.sha256(data).digest()).digest()
