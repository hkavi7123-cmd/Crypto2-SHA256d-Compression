"""Stage 13: Rigorous Equivalence and Non-Regression Testing Suite."""

from typing import List, Dict, Any, Tuple
from .oracle import VerificationOracle
from ..baseline.baseline_sha256d import GENESIS_HEADER_76


class EquivalenceAuditor:
    """Audits candidate implementations for 0 false positives and 0 false negatives."""

    def __init__(self, header_76: bytes = GENESIS_HEADER_76):
        self.header_76 = header_76

    def audit_batch(
        self,
        nonces: List[int],
        computed_digests: List[bytes],
        target_int: int = 1 << 255
    ) -> Dict[str, Any]:
        assert len(nonces) == len(computed_digests), "Nonce count must match digest count"

        fp = 0
        fn = 0
        total = len(nonces)

        for nonce, digest in zip(nonces, computed_digests):
            cand_pred = int.from_bytes(digest, 'little') <= target_int
            is_fp, is_fn = VerificationOracle.verify_candidate(
                self.header_76, nonce, target_int, cand_pred, digest
            )
            if is_fp:
                fp += 1
            if is_fn:
                fn += 1

        passed = (fp == 0 and fn == 0)
        return {
            "total_tested": total,
            "false_positives": fp,
            "false_negatives": fn,
            "passed": passed
        }
