"""Stage 13: Experiment 3 — Multi-Nonce Bitslicing.

Evaluates exact bitsliced SHA-256d across widths W in {32, 64, 128, 256, 512}.
Verifies every lane against the scalar oracle (0 FP / 0 FN).
Clearly distinguishes operation reduction, SIMD parallelism, and wall-clock time.
"""

from typing import List, Dict, Any
import time
from ..bitslice.bitsliced_sha256 import BitslicedSHA256d
from ..verification.oracle import VerificationOracle
from ..baseline.baseline_sha256d import (
    GENESIS_HEADER_76, C_STAGE10_VALIDATED
)
from ..nonce.nonce_sequence import NonceSequenceGenerator


class ExperimentBitsliceRunner:
    """Runs Experiment 3 across bit-plane widths W."""

    def __init__(self, header_76: bytes = GENESIS_HEADER_76):
        self.header_76 = header_76

    def run_width(self, width: int) -> Dict[str, Any]:
        """Evaluates a batch of W candidates using W-way bitslicing."""
        engine = BitslicedSHA256d(width=width, header_76=self.header_76)
        nonces = NonceSequenceGenerator.sequential(0, width)

        t0 = time.perf_counter()
        digests, metrics = engine.process_batch(nonces)
        t_elapsed = time.perf_counter() - t0

        # Verify every single lane against oracle
        fp = 0
        fn = 0
        target_mid = 1 << 255

        for lane_idx, (nonce, digest) in enumerate(zip(nonces, digests)):
            cand_pred = int.from_bytes(digest, 'little') <= target_mid
            is_fp, is_fn = VerificationOracle.verify_candidate(
                self.header_76, nonce, target_mid, cand_pred, digest
            )
            if is_fp:
                fp += 1
            if is_fn:
                fn += 1

        verification_passed = (fp == 0 and fn == 0)

        # Distinguish operation counts:
        # Total gate operations executed:
        c_gate_ops = metrics["total_gate_ops"]
        # Baseline operations for W candidates:
        c_baseline_scalar = C_STAGE10_VALIDATED * width
        
        # Algorithmic gain (comparing bit-level operations vs scalar operations):
        # A gate operation operates on W bits.
        # Ratio of Baseline Scalar Ops to Total Vector Gate Ops:
        g_bitslice = c_baseline_scalar / max(1, c_gate_ops)

        result = {
            "width_W": width,
            "total_gate_operations": c_gate_ops,
            "gate_operations_per_candidate": metrics["gate_ops_per_candidate"],
            "baseline_scalar_operations": c_baseline_scalar,
            "G_bitslice": g_bitslice,
            "vector_parallelism_factor": width,
            "wall_clock_time_s": t_elapsed,
            "candidates_per_second": width / max(1e-9, t_elapsed),
            "false_positives": fp,
            "false_negatives": fn,
            "verification_passed": verification_passed,
            "classification": (
                "VECTOR_PARALLELISM_WITHOUT_ALGORITHMIC_REDUCTION: "
                "Bit-level logic operations (ripple-carry addition, boolean functions) "
                "require multiple gate evaluations per 32-bit word. Rotations are 0-cost, "
                "but adder carry propagation expands bit-level logic work. "
                "The speedup is strictly hardware/vector bit-parallelism (W-wide), not algorithmic reduction."
            )
        }
        return result

    def run_all(self, widths: List[int] = None) -> Dict[str, Any]:
        if widths is None:
            widths = [32, 64, 128, 256, 512]

        results = {}
        for w in widths:
            results[f"W_{w}"] = self.run_width(w)

        return results
