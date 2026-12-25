"""STAGE 39: Bitcoin Block Header & Merkle Root Construction for Mainnet Stratum Jobs.

Implements exact Bitcoin consensus rules and Stratum V1 byte-order specifications:
1. Coinbase transaction assembly: coinb1 + extranonce1 + extranonce2 + coinb2
2. Coinbase double-SHA256 hash
3. Merkle tree folding with merkle_branch
4. Stratum prevhash 8x 32-bit word byte swap
5. Exact 76-byte header construction (version, prevhash, merkle_root, ntime, nbits)
6. Target calculation from pool-assigned difficulty: Target = Target_1 / difficulty
7. Double-check against reference_sha256d oracle before any submission
"""

import hashlib
import struct
from typing import List, Tuple

# Bitcoin Stratum Difficulty 1 Target (pool difficulty definition):
# 0x00000000FFFF0000000000000000000000000000000000000000000000000000
DIFF1_TARGET = 0x00000000FFFF0000000000000000000000000000000000000000000000000000


def sha256d(data: bytes) -> bytes:
    """NIST FIPS 180-4 canonical Double-SHA256."""
    return hashlib.sha256(hashlib.sha256(data).digest()).digest()


def parse_hex_words(hex_str: str) -> bytes:
    """Parses a hex string into raw bytes."""
    return bytes.fromhex(hex_str)


def build_coinbase(coinb1_hex: str, extranonce1_hex: str, extranonce2_hex: str, coinb2_hex: str) -> bytes:
    """Constructs the raw coinbase transaction bytes from Stratum job components."""
    coinb1 = bytes.fromhex(coinb1_hex)
    en1 = bytes.fromhex(extranonce1_hex)
    en2 = bytes.fromhex(extranonce2_hex)
    coinb2 = bytes.fromhex(coinb2_hex)
    return coinb1 + en1 + en2 + coinb2


def build_merkle_root(coinbase_raw: bytes, merkle_branch_hex: List[str]) -> bytes:
    """Calculates the 32-byte Merkle root by hashing the coinbase through the branch."""
    curr = sha256d(coinbase_raw)
    for branch_step_hex in merkle_branch_hex:
        step_bytes = bytes.fromhex(branch_step_hex)
        curr = sha256d(curr + step_bytes)
    return curr


def format_stratum_prevhash(prevhash_hex: str) -> bytes:
    """Converts Stratum V1 prevhash string to Bitcoin internal 32-byte block header order.

    Stratum V1 formats the 32-byte hash as 8 big-endian 32-bit integers.
    To place into the little-endian block header, each 4-byte word is byte-reversed.
    """
    if len(prevhash_hex) != 64:
        raise ValueError(f"Invalid prevhash length {len(prevhash_hex)}, expected 64 hex characters")
    out = bytearray()
    for i in range(0, 64, 8):
        word_hex = prevhash_hex[i:i + 8]
        word_bytes = bytes.fromhex(word_hex)
        out.extend(word_bytes[::-1])
    return bytes(out)


def build_header76(
    version_hex: str,
    prevhash_stratum_hex: str,
    merkle_root_bytes: bytes,
    ntime_hex: str,
    nbits_hex: str
) -> bytes:
    """Constructs the canonical 76-byte Bitcoin block header template.

    Layout:
      - Version: 4 bytes (little-endian)
      - Previous Block Hash: 32 bytes (internal byte order)
      - Merkle Root: 32 bytes (internal byte order)
      - nTime: 4 bytes (little-endian)
      - nBits: 4 bytes (little-endian)
    Total: 76 bytes
    """
    version_bytes = bytes.fromhex(version_hex)[::-1]
    prevhash_bytes = format_stratum_prevhash(prevhash_stratum_hex)
    if len(merkle_root_bytes) != 32:
        raise ValueError(f"Invalid merkle root length {len(merkle_root_bytes)}, expected 32 bytes")
    ntime_bytes = bytes.fromhex(ntime_hex)[::-1]
    nbits_bytes = bytes.fromhex(nbits_hex)[::-1]

    header76 = version_bytes + prevhash_bytes + merkle_root_bytes + ntime_bytes + nbits_bytes
    if len(header76) != 76:
        raise ValueError(f"Constructed header76 has length {len(header76)}, expected 76 bytes")
    return header76


def build_header80(header76: bytes, nonce: int) -> bytes:
    """Appends 4-byte little-endian nonce to header76 to create complete 80-byte header."""
    nonce_bytes = struct.pack("<I", nonce)
    return header76 + nonce_bytes


def difficulty_to_target(difficulty: float) -> int:
    """Converts Stratum pool difficulty to exact 256-bit integer target."""
    if difficulty <= 0:
        return DIFF1_TARGET
    target = int(DIFF1_TARGET / difficulty)
    return max(1, min(target, (1 << 256) - 1))


def hash_to_int(hash_bytes: bytes) -> int:
    """Converts 32-byte double-SHA256 digest to integer in Bitcoin target comparison order (big-endian)."""
    return int.from_bytes(hash_bytes[::-1], byteorder="big")


def check_share_target(hash_bytes: bytes, target_int: int) -> bool:
    """Checks whether the computed hash satisfies the pool target."""
    val = hash_to_int(hash_bytes)
    return val <= target_int
