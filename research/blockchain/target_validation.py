"""Bitcoin Target Derivation and Candidate Classification.

Provides parsing of nBits (compact target representation) into 256-bit target integers,
difficulty calculation, and candidate classification into VALID_BLOCK, MINING_POOL_SHARE, or INVALID_CANDIDATE.
"""

from __future__ import annotations

from typing import Any

# Bitcoin Difficulty 1 Target (diff-1, nBits = 0x1d00ffff)
DIFF1_TARGET = 0x00000000FFFF0000000000000000000000000000000000000000000000000000

# Classification status labels
STATUS_VALID_BLOCK = "VALID_BLOCK"
STATUS_MINING_POOL_SHARE = "MINING_POOL_SHARE"
STATUS_INVALID_CANDIDATE = "INVALID_CANDIDATE"


def nbits_to_target(nbits: int) -> int:
    """Converts a 32-bit compact nBits value into a 256-bit integer target."""
    if not (0 <= nbits <= 0xFFFFFFFF):
        raise ValueError(f"nbits out of range: {nbits}")

    exponent = nbits >> 24
    coefficient = nbits & 0x007FFFFF

    if nbits & 0x00800000:
        # Negative target (invalid in Bitcoin protocol)
        return 0

    if exponent <= 3:
        target = coefficient >> (8 * (3 - exponent))
    else:
        target = coefficient << (8 * (exponent - 3))

    # Cap at 256 bits
    return target & ((1 << 256) - 1)


def target_to_hex(target: int) -> str:
    """Formats a 256-bit integer target as a 64-character big-endian hex string."""
    return f"{target:064x}"


def target_to_difficulty(target: int) -> float:
    """Calculates network difficulty relative to Difficulty 1 (diff-1)."""
    if target <= 0:
        return float("inf")
    return float(DIFF1_TARGET) / float(target)


def classify_candidate(
    hash_bytes: bytes, block_target: int, share_target: int | None = None
) -> dict[str, Any]:
    """Classifies a candidate SHA-256d hash against block target and optional share target.

    Bitcoin Hash Comparison Convention:
      The 32-byte SHA-256d hash output is interpreted as a 256-bit little-endian integer:
      hash_int = int.from_bytes(hash_bytes, "little")

    Returns:
      dict with classification label, hash_int, target, difficulty, and status.
    """
    if len(hash_bytes) != 32:
        raise ValueError(f"hash_bytes must be 32 bytes, got {len(hash_bytes)}")

    hash_int = int.from_bytes(hash_bytes, "little")
    hash_hex_display = hash_bytes[::-1].hex()

    is_valid_block = hash_int <= block_target

    is_pool_share = False
    if share_target is not None:
        is_pool_share = (hash_int <= share_target) and not is_valid_block

    if is_valid_block:
        status = STATUS_VALID_BLOCK
    elif is_pool_share:
        status = STATUS_MINING_POOL_SHARE
    else:
        status = STATUS_INVALID_CANDIDATE

    return {
        "status": status,
        "is_valid_block": is_valid_block,
        "is_pool_share": is_pool_share,
        "hash_int": hash_int,
        "hash_hex_display": hash_hex_display,
        "block_target": block_target,
        "block_target_hex": target_to_hex(block_target),
        "share_target": share_target,
        "share_target_hex": target_to_hex(share_target) if share_target else None,
    }
