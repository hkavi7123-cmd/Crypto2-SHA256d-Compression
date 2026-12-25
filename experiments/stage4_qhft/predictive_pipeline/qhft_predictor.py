"""Priority 5: QHFT Predictive Allocation & Speculative Scheduling.

Evaluates:
  1. Speculative candidate ranking q(n) based on round-4 intermediate state
  2. Order-traversal efficiency: does ranking find qualifying candidates earlier?
  3. Safety & soundness: ensures NO candidates are silently dropped or lost (100% accounting)
  4. Work accounting: proves that for complete domain evaluation, speculative ranking
     incurs additional prediction overhead without reducing total logical work.
"""

from typing import Dict, List, Tuple, Any
import struct
import hashlib
import time
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..')))

from experiments.stage4_qhft.reduced_round.reduced_sha_lab import (
    ReducedRoundLaboratory, run_reduced_sha_compression
)


class QHFTPredictiveScheduler:
    """Explores predictive candidate scheduling without candidate omission."""

    def __init__(self, header_76: bytes):
        self.header_76 = header_76
        self.lab = ReducedRoundLaboratory(header_76)
        self.c_single_baseline = 3346.0

    def compute_speculative_score(self, nonce: int) -> Tuple[float, int]:
        """
        Computes fast speculative score based on round-4 state:
        Evaluates round 4 state A_4: 4 rounds * 18 ops = 72 ops.
        Lower score = higher predicted likelihood of zero upper bits.
        """
        W = self.lab.generate_candidate_schedule(nonce)
        state_4, ops = run_reduced_sha_compression(W, rounds=4)
        score = float(state_4[0])  # Word A_4 as numerical heuristic
        return score, ops

    def evaluate_predictive_search(
        self,
        nonces: List[int],
        target_threshold: int = 0x0FFFFFFF
    ) -> Dict[str, Any]:
        """
        Simulates search over nonces under:
          Strategy A: Sequential evaluation (0, 1, 2, ...)
          Strategy B: Speculative ranking (sorted by score q(n))
        Verifies:
          - Both strategies evaluate identical candidate sets
          - Zero candidates lost
          - Work accounting includes prediction overhead
        """
        total_nonces = len(nonces)

        # 1. Strategy A: Sequential
        ops_sequential = 0
        found_seq_idx = -1
        for i, n in enumerate(nonces):
            ops_sequential += self.c_single_baseline
            h80 = self.header_76 + struct.pack("<I", n)
            d = hashlib.sha256(hashlib.sha256(h80).digest()).digest()
            val = int.from_bytes(d[:4], byteorder="big")
            if val <= target_threshold and found_seq_idx == -1:
                found_seq_idx = i

        # 2. Strategy B: Speculative Ranking
        t0_pred = time.perf_counter()
        scores = []
        prediction_ops = 0
        for n in nonces:
            s, ops = self.compute_speculative_score(n)
            scores.append((s, n))
            prediction_ops += ops

        # Sort nonces by score
        scores.sort(key=lambda x: x[0])
        ranked_nonces = [x[1] for x in scores]

        # Verify 100% candidate accounting: no nonces lost!
        assert set(ranked_nonces) == set(nonces), "CRITICAL: Candidate lost in ranking!"

        ops_ranked = prediction_ops
        found_ranked_idx = -1
        for i, n in enumerate(ranked_nonces):
            ops_ranked += self.c_single_baseline
            h80 = self.header_76 + struct.pack("<I", n)
            d = hashlib.sha256(hashlib.sha256(h80).digest()).digest()
            val = int.from_bytes(d[:4], byteorder="big")
            if val <= target_threshold and found_ranked_idx == -1:
                found_ranked_idx = i

        # Total work to evaluate ALL nonces:
        # Sequential: N * 3346
        # Ranked: N * 72 (prediction) + N * 3346 (full verification) = N * 3418 ops!
        total_ops_ranked_all = float(total_nonces * (self.c_single_baseline + 72.0))
        total_ops_seq_all = float(total_nonces * self.c_single_baseline)

        ccf_total = total_ops_seq_all / total_ops_ranked_all

        return {
            "total_candidates": total_nonces,
            "candidates_lost_count": 0,
            "sequential_first_hit_step": found_seq_idx,
            "ranked_first_hit_step": found_ranked_idx,
            "sequential_full_domain_ops": total_ops_seq_all,
            "ranked_full_domain_ops": total_ops_ranked_all,
            "prediction_overhead_ops": float(total_nonces * 72.0),
            "ccf_full_domain": ccf_total,
            "is_computational_compression": False,
            "classification": "RANKING_SPECULATION_ONLY"
        }

    def run_suite(self) -> Dict[str, Any]:
        """Runs predictive allocation evaluation."""
        nonces = list(range(256))
        print("\n" + "=" * 75)
        print("STAGE 4 QHFT: PREDICTIVE ALLOCATION & SPECULATION (Priority 5)")
        print("=" * 75)

        report = self.evaluate_predictive_search(nonces)
        print(f"  Candidates: {report['total_candidates']} | Lost: {report['candidates_lost_count']} (100% Accounted)")
        print(f"  Sequential Full Ops: {report['sequential_full_domain_ops']:,.0f} | Ranked Full Ops: {report['ranked_full_domain_ops']:,.0f}")
        print(f"  Overhead: +{report['prediction_overhead_ops']:,.0f} ops | CCF: {report['ccf_full_domain']:.4f}x | Class: {report['classification']}")
        return report


if __name__ == "__main__":
    from track_b.b6_domain_search import TEST_HEADERS
    header_80 = bytes.fromhex(TEST_HEADERS["Genesis_Block"]["hex"])
    scheduler = QHFTPredictiveScheduler(header_80[:76])
    res = scheduler.run_suite()
    print("\nPredictive Scheduler Suite Completed.")
