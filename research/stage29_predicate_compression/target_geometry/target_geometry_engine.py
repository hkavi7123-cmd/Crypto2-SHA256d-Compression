"""Stage 29: Target Geometry Engine.

Research Direction 1: Target Geometry
Investigates whether the Bitcoin proof-of-work condition:
    P(n) = [SHA256d(header(n)) <= Target]
can be decided or rejected using only a small prefix of the final hash Y:
    k in {1, 2, 4, 8, 16, 32, 64, 128, 192, 224, 256} bits.

Evaluates:
- Most-significant byte (byte 31 in little-endian integer representation)
- Most-significant word (Word 7, D_7 = bswap32(H_2[7]))
- Leading k-bit prefix comparison
- Exact survivor fractions after each prefix length
- Verification that partial digest comparison is 100% mathematically exact (FP = 0, FN = 0)
"""

import struct
from typing import Dict, Any, List, Tuple


class TargetGeometryEngine:
    """Evaluates exact target-prefix geometry and rejection across prefix lengths k."""

    FROZEN_BASELINE_OPS = 3088

    def __init__(self):
        pass

    @staticmethod
    def extract_prefix_bits(digest_bytes: bytes, k: int) -> int:
        """Extracts the leading k bits of the 256-bit little-endian integer representation."""
        hash_int = int.from_bytes(digest_bytes, "little")
        shift = 256 - k
        return (hash_int >> shift) if shift >= 0 else hash_int

    @staticmethod
    def extract_target_prefix_bits(target_int: int, k: int) -> int:
        """Extracts the leading k bits of the 256-bit target integer."""
        shift = 256 - k
        return (target_int >> shift) if shift >= 0 else target_int

    @classmethod
    def evaluate_prefix_decision(
        cls,
        digest_bytes: bytes,
        target_int: int,
        k: int
    ) -> Tuple[str, bool]:
        """Evaluates prefix comparison of length k bits.
        Returns:
            decision: "CERTAIN_REJECT", "CERTAIN_ACCEPT", or "UNKNOWN"
            exact_match: bool indicating if ground truth matches (when decided)
        """
        hash_prefix = cls.extract_prefix_bits(digest_bytes, k)
        target_prefix = cls.extract_target_prefix_bits(target_int, k)
        hash_full = int.from_bytes(digest_bytes, "little")
        ground_truth = (hash_full <= target_int)

        if hash_prefix > target_prefix:
            # Hash prefix is strictly greater than target prefix: unconditionally REJECT
            return "CERTAIN_REJECT", not ground_truth
        elif hash_prefix < target_prefix:
            # Hash prefix is strictly less than target prefix: unconditionally ACCEPT
            return "CERTAIN_ACCEPT", ground_truth
        else:
            # Prefix is equal: UNKNOWN, requires additional bits
            return "UNKNOWN", False

    @classmethod
    def analyze_prefix_lengths(
        cls,
        sample_digests: List[bytes],
        target_int: int
    ) -> List[Dict[str, Any]]:
        """Empirically evaluates all 11 required prefix lengths over candidate digests."""
        prefix_lengths = [1, 2, 4, 8, 16, 32, 64, 128, 192, 224, 256]
        results = []

        total_samples = len(sample_digests)

        for k in prefix_lengths:
            reject_count = 0
            accept_count = 0
            unknown_count = 0
            fp = 0
            fn = 0

            # Determine operations required to materialize k bits
            if k <= 32:
                # Top 32 bits require Hash 1 + Hash 2 rounds 0..60 (produces e_61 -> D_7)
                ops_to_reach = 3000
                rounds_h2_pruned = 3
            elif k <= 64:
                # Requires Hash 2 Round 61 (produces e_62 -> D_6)
                ops_to_reach = 3022
                rounds_h2_pruned = 2
            elif k <= 96:
                # Requires Hash 2 Round 62 (produces e_63 -> D_5)
                ops_to_reach = 3044
                rounds_h2_pruned = 1
            else:
                # Requires full Hash 2 through round 63 + final feed-forward additions
                ops_to_reach = 3088
                rounds_h2_pruned = 0

            for d in sample_digests:
                decision, _ = cls.evaluate_prefix_decision(d, target_int, k)
                full_val = int.from_bytes(d, "little")
                gt = (full_val <= target_int)

                if decision == "CERTAIN_REJECT":
                    reject_count += 1
                    if gt: # Rejected but actually passed target
                        fn += 1
                elif decision == "CERTAIN_ACCEPT":
                    accept_count += 1
                    if not gt: # Accepted but actually failed target
                        fp += 1
                else:
                    unknown_count += 1

            decided_fraction = (reject_count + accept_count) / total_samples if total_samples > 0 else 0.0
            survivor_fraction = unknown_count / total_samples if total_samples > 0 else 0.0

            # Average work per candidate: decided candidates cost ops_to_reach,
            # survivors cost full 3088 ops
            avg_work = (decided_fraction * ops_to_reach) + (survivor_fraction * cls.FROZEN_BASELINE_OPS)
            ccf = cls.FROZEN_BASELINE_OPS / avg_work if avg_work > 0 else 1.0

            results.append({
                "prefix_bits": k,
                "ops_to_reach": ops_to_reach,
                "rounds_h2_pruned": rounds_h2_pruned,
                "decided_fraction": decided_fraction,
                "survivor_fraction": survivor_fraction,
                "rejection_fraction": reject_count / total_samples if total_samples > 0 else 0.0,
                "acceptance_fraction": accept_count / total_samples if total_samples > 0 else 0.0,
                "false_positives": fp,
                "false_negatives": fn,
                "avg_operations": round(avg_work, 4),
                "worst_case_operations": cls.FROZEN_BASELINE_OPS,
                "ccf": round(ccf, 4),
                "exactness": "PERFECT" if (fp == 0 and fn == 0) else "FAILED"
            })

        return results
