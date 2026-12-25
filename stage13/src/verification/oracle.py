"""Stage 13: Ground Truth Verification Oracle.

Interfaces directly with the canonical Stage 10 reference oracle.
Guarantees bit-exact reference computations for hashes and PoW predicates.
"""

from typing import List, Dict, Any, Tuple
import hashlib
from ..baseline.baseline_sha256d import (
    GENESIS_HEADER_76, sha256d_reference, pow_predicate_reference
)


class VerificationOracle:
    """Canonical oracle for all Stage 13 correctness verifications."""

    @staticmethod
    def reference_hash(header: bytes) -> bytes:
        return sha256d_reference(header)

    @staticmethod
    def reference_predicate(header: bytes, target_int: int) -> bool:
        return pow_predicate_reference(header, target_int)

    @staticmethod
    def verify_candidate(
        header_76: bytes,
        nonce: int,
        target_int: int,
        tested_predicate_val: bool,
        tested_digest: bytes = None
    ) -> Tuple[bool, bool]:
        """Returns (is_fp, is_fn)."""
        full_header = header_76 + nonce.to_bytes(4, 'little')
        ref_pred = VerificationOracle.reference_predicate(full_header, target_int)

        if tested_digest is not None:
            ref_digest = VerificationOracle.reference_hash(full_header)
            if ref_digest != tested_digest:
                return (True if tested_predicate_val else False, True)

        is_fp = (tested_predicate_val is True and ref_pred is False)
        is_fn = (tested_predicate_val is False and ref_pred is True)
        return (is_fp, is_fn)
