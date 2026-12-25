"""Stage 13: Interval Specializer and Verification Harness.

Executes block-level partial evaluation over 2^k candidates (k=1..16).
Measures exact costs, speedup ratios, and verifies 0 FP / 0 FN against the oracle.
"""

from typing import List, Dict, Any, Tuple
import random
from .partial_sha256 import PartialEvaluationEngine
from ..baseline.baseline_sha256d import (
    C_STAGE10_VALIDATED, sha256d_reference, pow_predicate_reference, GENESIS_HEADER_76
)


class IntervalSpecializer:
    """Specializes and benchmarks SHA-256d execution over intervals of size 2^k."""

    def __init__(self, header_76: bytes = GENESIS_HEADER_76):
        self.header_76 = header_76
        self.engine = PartialEvaluationEngine(header_76)

    def evaluate_block(
        self,
        n0: int,
        k: int,
        verify_samples: int = 128
    ) -> Dict[str, Any]:
        """Evaluates a block of size 2^k, measures exact operations, and verifies equivalence."""
        block_size = 1 << k
        F_spec, meta = self.engine.create_block_specializer(n0, k)

        setup_ops = meta["setup_ops"]
        per_cand_ops = meta["ops_per_candidate"]
        total_ops = setup_ops + per_cand_ops * block_size

        amortized_ops = total_ops / block_size
        baseline_total = C_STAGE10_VALIDATED * block_size
        gain = baseline_total / total_ops

        # Verification against oracle
        # If block_size <= 256, test all; otherwise test first, last, and random samples
        if block_size <= 256:
            test_offsets = list(range(block_size))
        else:
            rng = random.Random(42 + k)
            test_offsets = [0, 1, block_size - 2, block_size - 1]
            samples_to_add = min(verify_samples, block_size - len(test_offsets))
            test_offsets.extend(rng.sample(range(2, block_size - 2), samples_to_add))

        fp = 0
        fn = 0
        target_mid = 1 << 255

        for x in test_offsets:
            concrete_nonce = (n0 + x) & 0xFFFFFFFF
            full_header = self.header_76 + concrete_nonce.to_bytes(4, 'little')

            digest_ref = sha256d_reference(full_header)
            digest_spec = F_spec(x)

            if digest_ref != digest_spec:
                fn += 1  # Digest mismatch

            # Test PoW predicate
            pred_ref = pow_predicate_reference(full_header, target_mid)
            pred_spec = int.from_bytes(digest_spec, 'little') <= target_mid
            if pred_spec != pred_ref:
                if pred_spec and not pred_ref:
                    fp += 1
                else:
                    fn += 1

        verification_passed = (fp == 0 and fn == 0)

        return {
            "n0": n0,
            "k": k,
            "block_size": block_size,
            "baseline_ops_total": baseline_total,
            "setup_ops": setup_ops,
            "per_cand_ops": per_cand_ops,
            "total_specialized_ops": total_ops,
            "amortized_ops_per_cand": amortized_ops,
            "gain": gain,
            "verified_offsets_count": len(test_offsets),
            "false_positives": fp,
            "false_negatives": fn,
            "verification_passed": verification_passed,
        }
