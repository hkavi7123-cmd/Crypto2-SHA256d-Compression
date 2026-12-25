"""NEXUS Predicate: Exact Target Predicate & Coordinate Engine.

Implements Layer G (Predicate Coordinates):
- Exact Bitcoin PoW target predicate P_T(n) = [SHA256d(n) <= T]
- Evaluates early candidate rejection via high-word inspection (w7 vs T_w7)
- Guarantees zero false positives (FP = 0) and zero false negatives (FN = 0)
"""

import struct
from typing import Tuple, Dict, Any, List


class PredicateEngine:
    """Evaluates Bitcoin PoW predicates and coordinates with exact semantics."""

    @staticmethod
    def evaluate_predicate_exact(raw_digest: bytes, target_int: int) -> Tuple[bool, int]:
        """Evaluates P_T(n) = [hash_le <= target_int]. Returns (passed, ops_charged)."""
        # Bitcoin hash integer in little-endian
        hash_int = int.from_bytes(raw_digest, "little")
        passed = (hash_int <= target_int)
        ops = 8 # 256-bit comparison (8 32-bit limbs)
        return passed, ops

    @staticmethod
    def evaluate_predicate_hierarchical(raw_digest: bytes, target_int: int) -> Tuple[bool, int]:
        """Hierarchical exact predicate: tests high-word w7 first, falling back to full comparison on boundary."""
        target_w7 = (target_int >> 224) & 0xFFFFFFFF
        # High word is bytes 28..31 in little-endian integer representation
        w7 = int.from_bytes(raw_digest[28:32], "little")

        if w7 < target_w7:
            # Strictly below target high word: unconditionally passed
            return True, 1
        elif w7 > target_w7:
            # Strictly above target high word: unconditionally failed
            return False, 1
        else:
            # Boundary case: perform full 256-bit comparison
            hash_int = int.from_bytes(raw_digest, "little")
            return (hash_int <= target_int), 8

    @classmethod
    def audit_predicate_exactness(
        cls,
        digests: List[bytes],
        target_int: int
    ) -> Dict[str, Any]:
        """Audits hierarchical predicate against ground-truth exact comparison."""
        mismatches = 0
        fp = 0
        fn = 0
        total_ops = 0

        for d in digests:
            gt_passed, gt_ops = cls.evaluate_predicate_exact(d, target_int)
            h_passed, h_ops = cls.evaluate_predicate_hierarchical(d, target_int)
            total_ops += h_ops

            if gt_passed != h_passed:
                mismatches += 1
                if h_passed:
                    fp += 1
                else:
                    fn += 1

        return {
            "tested_count": len(digests),
            "false_positives": fp,
            "false_negatives": fn,
            "mismatches": mismatches,
            "total_predicate_ops": total_ops,
            "avg_ops_per_candidate": total_ops / len(digests) if digests else 0.0,
            "exactness_status": "PASSED" if mismatches == 0 else "FAILED"
        }
