"""Stage 11 Oracle: Exact Target-Predicate Oracle for Bitcoin PoW.

Implements the authoritative ground truth for:
    P(H, T) = [SHA256d(H) <= T]

Supports:
1. Canonical double SHA-256 per FIPS 180-4
2. Arbitrary 256-bit unsigned integer targets
3. Bitcoin compact difficulty targets (nBits format)
4. Boundary targets (target == digest, target == digest - 1, target == digest + 1)
5. Zero false-positive and zero false-negative guarantee.
"""

import hashlib
import struct
from typing import Union, Tuple

def sha256d(data: bytes) -> bytes:
    """Computes exact canonical double SHA-256 (32 bytes)."""
    return hashlib.sha256(hashlib.sha256(data).digest()).digest()

def nbits_to_target(nbits: int) -> int:
    """Converts Bitcoin 32-bit compact difficulty format (nBits) to 256-bit integer."""
    exponent = (nbits >> 24) & 0xFF
    mantissa = nbits & 0x7FFFFF
    if (nbits & 0x00800000) != 0:
        # Negative sign bit in mantissa (invalid in Bitcoin, but handled)
        mantissa = -mantissa
    if exponent <= 3:
        target = mantissa >> (8 * (3 - exponent))
    else:
        target = mantissa << (8 * (exponent - 3))
    return max(0, min(target, (1 << 256) - 1))

def digest_to_int(digest_bytes: bytes) -> int:
    """Converts 32-byte SHA-256d digest to 256-bit unsigned integer per Bitcoin Core consensus."""
    assert len(digest_bytes) == 32, "Digest must be exactly 32 bytes"
    # In Bitcoin, the 32 bytes in memory are interpreted as a little-endian 256-bit integer.
    # That means byte 31 is the most significant byte (MSB), and byte 0 is the least significant byte (LSB).
    return int.from_bytes(digest_bytes, byteorder="little", signed=False)

def target_to_bytes(target_int: int) -> bytes:
    """Converts 256-bit unsigned integer to 32-byte little-endian array."""
    assert 0 <= target_int < (1 << 256), "Target out of 256-bit range"
    return target_int.to_bytes(32, byteorder="little")

def evaluate_pow_predicate(header_80: bytes, target: Union[int, bytes]) -> Tuple[bool, int, bytes]:
    """Authoritative ground-truth evaluator:
    Returns (passed, digest_int, digest_bytes).
    """
    assert len(header_80) == 80, f"Header must be 80 bytes, got {len(header_80)}"
    if isinstance(target, bytes):
        target_int = int.from_bytes(target, "little")
    else:
        target_int = target
    
    d_bytes = sha256d(header_80)
    d_int = digest_to_int(d_bytes)
    passed = (d_int <= target_int)
    return passed, d_int, d_bytes
