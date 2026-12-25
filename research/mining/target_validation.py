"""Target parsing and candidate nonce validation for Bitcoin mining.

Implements exact Bitcoin nBits compact target decoding, 256-bit target comparison,
difficulty calculation, and classification of candidate nonces into:
- VALID_BLOCK (Hash <= target_int)
- MINING_POOL_SHARE (Hash <= share_target_int)
- INVALID_CANDIDATE (Hash > target_int and Hash > share_target_int)
"""

from __future__ import annotations

from typing import Optional

# Maximum target constant for Bitcoin Genesis / Difficulty 1.0 (0x1d00ffff)
MAX_TARGET = 0x00000000FFFF0000000000000000000000000000000000000000000000000000


def bits_to_target(nbits: int) -> int:
    """Decodes Bitcoin compact nBits representation into 256-bit integer target."""
    exponent = (nbits >> 24) & 0xFF
    coefficient = nbits & 0x00FFFFFF

    if exponent <= 3:
        target = coefficient >> (8 * (3 - exponent))
    else:
        target = coefficient << (8 * (exponent - 3))

    return target


def hash_to_int(hash_bytes: bytes) -> int:
    """Converts 32-byte SHA-256d hash (internal little-endian byte order) to 256-bit integer."""
    if len(hash_bytes) != 32:
        raise ValueError(f"Hash bytes must be 32 bytes, got {len(hash_bytes)}")
    # Bitcoin hash comparison interprets the hash in big-endian (display) order
    return int.from_bytes(hash_bytes[::-1], "big")


def calculate_difficulty(target_int: int) -> float:
    """Calculates Bitcoin mining difficulty relative to Difficulty 1.0 target."""
    if target_int <= 0:
        return float("inf")
    return MAX_TARGET / target_int


def classify_candidate(
    hash_bytes: bytes,
    target_int: int,
    share_target_int: Optional[int] = None,
) -> str:
    """Classifies a mined hash candidate.

    Returns:
        "VALID_BLOCK": Hash <= full network block target
        "MINING_POOL_SHARE": Hash <= pool share target (and > full block target)
        "INVALID_CANDIDATE": Hash > both targets
    """
    candidate_val = hash_to_int(hash_bytes)

    if candidate_val <= target_int:
        return "VALID_BLOCK"
    elif share_target_int is not None and candidate_val <= share_target_int:
        return "MINING_POOL_SHARE"
    else:
        return "INVALID_CANDIDATE"
