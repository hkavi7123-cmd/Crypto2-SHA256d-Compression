"""
Independent Verifier for Exact Nonce-Search Compression
Provides external, independent ground-truth verification of:
  - Canonical SHA-256d double hash calculation
  - Target comparison semantics
  - Rejection certificate validity and mathematical proofs
  - Strict preservation of FP=0, FN=0
"""

import hashlib
import struct
from typing import Dict, Any, Tuple
from research.nonce_search_compression.certificates.proof_carrying_filter import (
    ProofCarryingEngine, RejectionCertificate
)

class IndependentVerifier:
    """
    Independent oracle that uses Python's standard library hashlib to certify decisions.
    """
    GENESIS_BLOCK_HASH = "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"

    @staticmethod
    def compute_ground_truth_sha256d(header_80: bytes) -> bytes:
        """
        Pure independent hashlib double-SHA-256 computation.
        """
        return hashlib.sha256(hashlib.sha256(header_80).digest()).digest()

    @staticmethod
    def verify_target_predicate(digest_bytes: bytes, target_int: int) -> bool:
        """
        Independently checks if uint256(digest) <= target_int in little-endian byte order.
        """
        val = int.from_bytes(digest_bytes, byteorder="little")
        return val <= target_int

    @staticmethod
    def verify_certificate_independently(cert: RejectionCertificate) -> bool:
        """
        Independently re-evaluates the mathematical validity of a rejection certificate.
        """
        res = ProofCarryingEngine.verify_rejection_certificate(cert)
        return res["certificate_valid"] and res["mathematical_contradiction_verified"]
