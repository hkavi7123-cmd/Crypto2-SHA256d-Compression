"""
Baseline Adapter for Exact Nonce-Search Compression
Integrates with the immutable Canonical Baseline (3,346 ops/candidate)
and verifies Bitcoin Genesis Block exactness and integrity.
"""

import sys
import os
import hashlib
from typing import Dict, Any, Tuple

# Ensure repository root is on sys.path
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from research.computational_compression.baseline.canonical_baseline import (
    CanonicalBaseline,
    rotr, ch, maj, sigma0, sigma1, gamma0, gamma1,
    SHA256_IV, K
)

class BaselineAdapter:
    """
    Adapter ensuring strict adherence to the immutable 3,346-op baseline.
    """
    CANONICAL_OPS_PER_CANDIDATE = 3346
    GENESIS_NONCE = 0x7C2BAC1D
    GENESIS_TARGET = 0x1D00FFFF
    GENESIS_HASH_HEX = "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"

    # Canonical 80-byte Bitcoin Genesis block header (Block 0)
    GENESIS_HEADER_BYTES = bytes.fromhex(
        "01000000"
        "0000000000000000000000000000000000000000000000000000000000000000"
        "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a"
        "29ab5f49"
        "ffff001d"
        "1dac2b7c"
    )

    def __init__(self):
        self.baseline = CanonicalBaseline()

    def verify_genesis(self) -> Dict[str, Any]:
        """
        Verify the canonical baseline produces the exact Genesis block hash.
        """
        computed_hash, ops = self.baseline.compute_sha256d(self.GENESIS_HEADER_BYTES)
        ref_hash = hashlib.sha256(hashlib.sha256(self.GENESIS_HEADER_BYTES).digest()).digest()
        computed_hex = computed_hash[::-1].hex()
        ref_hex = ref_hash[::-1].hex()

        is_exact = (computed_hex == self.GENESIS_HASH_HEX) and (ref_hex == self.GENESIS_HASH_HEX)
        return {
            "genesis_verified": is_exact,
            "computed_hash": computed_hex,
            "expected_hash": self.GENESIS_HASH_HEX,
            "canonical_ops": ops,
            "authoritative_baseline_ops": self.CANONICAL_OPS_PER_CANDIDATE
        }

    def canonical_double_sha(self, header_80: bytes) -> Tuple[bytes, int]:
        """
        Evaluates exact double SHA-256 for an 80-byte header.
        Returns (digest, operations_count).
        """
        return self.baseline.compute_sha256d(header_80)
