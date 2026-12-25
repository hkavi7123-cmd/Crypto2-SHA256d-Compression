"""Stage 14 Core: Bit-Exact Double SHA-256 (SHA-256d) Implementation."""

from typing import List, Tuple, Dict, Any, Optional
import hashlib
import struct
from .sha256_reference import (
    SHA256_IV, pad_sha256_message, sha256_block_compression
)


def sha256d_bytes(data: bytes) -> bytes:
    """Canonical ground-truth double-SHA256."""
    h1 = hashlib.sha256(data).digest()
    return hashlib.sha256(h1).digest()


def sha256d_hex(data: bytes) -> str:
    """Returns hexadecimal representation of SHA-256d."""
    return sha256d_bytes(data).hex()


def sha256d_custom_trace(header_80: bytes) -> Dict[str, Any]:
    """Computes SHA-256d with complete internal state traces for cryptanalysis."""
    assert len(header_80) == 80, "Header must be exactly 80 bytes"

    # Block 1 of Hash 1: bytes 0..64
    block0 = header_80[:64]
    state0, trace0 = sha256_block_compression(block0, SHA256_IV, record_trace=True)

    # Block 2 of Hash 1: bytes 64..80 + padding (64 bytes total)
    block1_padded = pad_sha256_message(header_80[64:])
    assert len(block1_padded) == 64
    state1, trace1 = sha256_block_compression(block1_padded, state0, record_trace=True)
    hash1_bytes = struct.pack('>8I', *state1)

    # Hash 2: 32 bytes message + padding (64 bytes total)
    hash2_padded = pad_sha256_message(hash1_bytes)
    assert len(hash2_padded) == 64
    state2, trace2 = sha256_block_compression(hash2_padded, SHA256_IV, record_trace=True)
    hash2_bytes = struct.pack('>8I', *state2)

    return {
        "hash1_bytes": hash1_bytes,
        "hash2_bytes": hash2_bytes,
        "block0_state": state0,
        "block1_state": state1,
        "hash2_state": state2,
        "block0_trace": trace0,
        "block1_trace": trace1,
        "hash2_trace": trace2,
    }
