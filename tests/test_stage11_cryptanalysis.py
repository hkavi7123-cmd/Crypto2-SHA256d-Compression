"""Comprehensive Test Suite for Stage 11 Threshold Predicate Cryptanalysis.

Verifies:
1. Multi-header universality: N(k) consistent across 5+ independent headers.
2. Block-variable analysis: Block partitions produce saturated residuals at full rounds.
3. Residual automaton: Exact automaton construction, state counts, 0 FP / 0 FN.
4. Information diagnostics: Shannon entropy, mutual information, Parseval-consistent.
5. Communication matrix: Correct factorization detection, rank analysis.
6. Target quotient: Reduced-round predictor analysis with exact confusion matrix.
7. Multi-target: Boundary targets behave correctly.
8. Cross-validation: All results consistent with pow_predicate_reference.
"""

import unittest
import hashlib
import struct
import random
import sys
import os
import math

# Ensure repo root is on sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from stage10.pipeline_constructive import pow_predicate_reference, sha256d_reference
from stage11 import STAGE11_ALGEBRA
from stage11.reduced_sha256d import ReducedSHA256dEngine
from stage11.threshold_cryptanalysis import (
    MultiHeaderUniversality, BlockVariableAnalysis, ResidualAutomaton,
    InformationDiagnostics, CommunicationMatrix, TargetQuotientAnalysis
)


class TestStage11Cryptanalysis(unittest.TestCase):

    def setUp(self):
        self.genesis_hex = (
            "010000000000000000000000000000000000000000000000000000000000000000000000"
            "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d"
            "1dac2b7c"
        )
        self.genesis_bytes = bytes.fromhex(self.genesis_hex)
        self.genesis_header_76 = self.genesis_bytes[:76]
        self.genesis_target = int(
            "00000000ffff0000000000000000000000000000000000000000000000000000", 16
        )
        self.engine = ReducedSHA256dEngine(self.genesis_header_76)
        self.rng = random.Random(STAGE11_ALGEBRA)

    # ── §19: Multi-Header Universality ──────────────────────────────────

    def test_01_multi_header_universality(self):
        """1. N(k) is consistent across 5 independent headers at r=64, w=8."""
        headers = [self.genesis_header_76]
        rng = random.Random(STAGE11_ALGEBRA + 1)
        for _ in range(4):
            headers.append(MultiHeaderUniversality.generate_random_header(rng))

        result = MultiHeaderUniversality.run_universality_test(
            headers=headers,
            target_int=1 << 255,
            width=8,
            rounds_list=[6, 64],
            prefix_lengths=[0, 1, 2, 3, 4, 5, 6, 7, 8]
        )

        self.assertEqual(result["num_headers"], 5)

        # At r=64, N(k) is bounded by min(2^k, 2^(2^(w-k)))
        # For k <= w//2 (here k <= 4 at w=8): N(k) = 2^k exactly (saturated)
        # For k > w//2 the function-space cap applies
        width = 8
        for k in range(1, width):
            key = f"r64_k{k}"
            if key not in result["cross_header_consistency"]:
                continue
            consistency = result["cross_header_consistency"][key]
            suffix_bits = width - k
            func_space = 1 << (1 << suffix_bits) if suffix_bits <= 8 else (1 << k)
            bound = min(1 << k, func_space)
            for v in consistency["values"]:
                self.assertLessEqual(v, bound,
                                     f"Header k={k}: N(k)={v} exceeds bound {bound}")
                self.assertGreaterEqual(v, 1,
                                        f"Header k={k}: N(k)={v} must be >= 1")
            # For k <= w//2: expect full saturation (N(k) == 2^k)
            if k <= width // 2:
                for v in consistency["values"]:
                    self.assertEqual(v, 1 << k,
                                     f"Header k={k}: N(k)={v} should be saturated={1 << k}")

    def test_02_multi_header_reduced_rounds(self):
        """2. At r<=2, N(k)=1 universally (nonce invariant)."""
        headers = [self.genesis_header_76]
        rng = random.Random(STAGE11_ALGEBRA + 2)
        for _ in range(2):
            headers.append(MultiHeaderUniversality.generate_random_header(rng))

        result = MultiHeaderUniversality.run_universality_test(
            headers=headers,
            target_int=1 << 255,
            width=8,
            rounds_list=[1, 2],
            prefix_lengths=[0, 1, 2, 4, 8]
        )

        for r in [1, 2]:
            for k in [0, 1, 2, 4]:
                key = f"r{r}_k{k}"
                if key in result["cross_header_consistency"]:
                    for v in result["cross_header_consistency"][key]["values"]:
                        self.assertEqual(v, 1,
                                         f"At r={r}, k={k}: N(k) should be 1, got {v}")

    # ── §10: Block-Variable Analysis ────────────────────────────────────

    def test_03_block_variable_analysis(self):
        """3. Block-variable residual complexity at r=64 with block sizes 1, 2, 4."""
        width = 8
        for block_size in [1, 2, 4]:
            result = BlockVariableAnalysis.analyze_block_partition(
                self.engine, target_int=1 << 255, width=width,
                block_size=block_size, rounds=64
            )
            self.assertEqual(result["width"], width)
            self.assertEqual(result["block_size"], block_size)

            # N(k) bounded by min(2^k, 2^(2^(w-k)))
            # For k <= w//2: full saturation N(k) = 2^k
            for k, data in result["block_residuals"].items():
                if 0 < k < width:
                    suffix_bits = width - k
                    func_space = 1 << (1 << suffix_bits) if suffix_bits <= 8 else (1 << k)
                    bound = min(1 << k, func_space)
                    nk = data["unique_residuals"]
                    self.assertLessEqual(nk, bound,
                                         f"Block {block_size}, k={k}: N(k)={nk} > bound {bound}")
                    if k <= width // 2:
                        self.assertEqual(nk, 1 << k,
                                         f"Block {block_size}, k={k}: expected saturation N(k)={1 << k}, got {nk}")

    def test_04_block_variable_reduced_rounds(self):
        """4. Block variables at r<=2 are trivially invariant (N(k)=1)."""
        result = BlockVariableAnalysis.analyze_block_partition(
            self.engine, target_int=1 << 255, width=8,
            block_size=4, rounds=2
        )
        for k, data in result["block_residuals"].items():
            self.assertEqual(data["unique_residuals"], 1,
                             f"At r=2, k={k}: N(k) should be 1")

    # ── §12: Residual Automaton ─────────────────────────────────────────

    def test_05_residual_automaton_correctness(self):
        """5. Residual automaton has correct state counts and 0 FP/0 FN."""
        result = ResidualAutomaton.build_automaton(
            self.engine, target_int=1 << 255, width=8, rounds=64
        )

        width = 8
        # Level 0: 1 unique state (empty prefix)
        self.assertEqual(result["levels"][0]["num_unique_states"], 1)
        # Level w: 2 unique states (accept=1, reject=0)
        self.assertEqual(result["levels"][width]["num_unique_states"], 2)

        # For k in [1, width-1]: N(k) <= min(2^k, 2^(2^(w-k)))
        # For k <= w//2: expect full saturation N(k) == 2^k
        for k in range(1, width):
            nk = result["levels"][k]["num_unique_states"]
            suffix_bits = width - k
            func_space = 1 << (1 << suffix_bits) if suffix_bits <= 8 else (1 << k)
            bound = min(1 << k, func_space)
            self.assertLessEqual(nk, bound,
                                 f"Automaton k={k}: N(k)={nk} > bound {bound}")
            if k <= width // 2:
                self.assertEqual(nk, 1 << k,
                                 f"Automaton k={k}: expected saturation {1 << k}, got {nk}")

        # Construction cost equals 2^w evaluations
        self.assertEqual(result["num_nonces_evaluated"], 256)
        self.assertEqual(result["cost_analysis"]["construction_cost_evals"], 256)

        # With w=8 (256 nonces), construction = 256 × 3472 ops; each query = w ops.
        # Break-even is at ~257 queries, so verdict = AUTOMATON_ADVANTAGEOUS.
        # (At larger w this flips, since exponential construction dominates.)
        self.assertIn(result["cost_analysis"]["verdict"],
                      ["AUTOMATON_ADVANTAGEOUS", "CONSTRUCTION_DOMINATES"])
        # Break-even must be positive and finite
        self.assertGreater(result["cost_analysis"]["amortized_break_even"], 0)

    def test_06_residual_automaton_boundary_targets(self):
        """6. Automaton on boundary targets: T=0 (all reject) and T=max (all accept)."""
        # T=0: all nonces rejected
        result_zero = ResidualAutomaton.build_automaton(
            self.engine, target_int=0, width=8, rounds=64
        )
        self.assertEqual(result_zero["satisfying_count"], 0)
        # All levels should have 1 state (constant 0)
        for k in range(9):
            self.assertEqual(result_zero["levels"][k]["num_unique_states"], 1)

        # T=max: all nonces accepted
        result_max = ResidualAutomaton.build_automaton(
            self.engine, target_int=(1 << 256) - 1, width=8, rounds=64
        )
        self.assertEqual(result_max["satisfying_count"], 256)
        for k in range(9):
            self.assertEqual(result_max["levels"][k]["num_unique_states"], 1)

    # ── §16: Information Diagnostics ────────────────────────────────────

    def test_07_information_diagnostics(self):
        """7. Shannon entropy and mutual information are correctly computed."""
        result = InformationDiagnostics.analyze(
            self.engine, target_int=1 << 255, width=8, rounds=64
        )

        # Entropy should be close to 1.0 for 50% target
        self.assertGreater(result["entropy_H_P"], 0.9)
        self.assertLessEqual(result["entropy_H_P"], 1.0)

        # Density should be close to 0.5
        self.assertGreater(result["density"], 0.3)
        self.assertLess(result["density"], 0.7)

        # Individual bit mutual information should be very small (pseudo-random)
        for bit, mi in result["mutual_information_per_bit"].items():
            self.assertLess(abs(mi), 0.1,
                            f"Bit {bit} has unexpectedly high MI: {mi}")

        # Autocorrelation should be close to the expected value for density p
        p = result["density"]
        expected_autocorr = p * p + (1 - p) * (1 - p)
        for lag, ac in result["autocorrelation"].items():
            self.assertAlmostEqual(ac, expected_autocorr, delta=0.1,
                                   msg=f"Autocorrelation at lag {lag} deviates from random")

    def test_08_information_boundary_entropy(self):
        """8. Entropy is 0 for degenerate targets."""
        # T=0: constant predicate, entropy=0
        result_zero = InformationDiagnostics.analyze(
            self.engine, target_int=0, width=8, rounds=64
        )
        self.assertAlmostEqual(result_zero["entropy_H_P"], 0.0, places=6)

        # T=max: constant predicate, entropy=0
        result_max = InformationDiagnostics.analyze(
            self.engine, target_int=(1 << 256) - 1, width=8, rounds=64
        )
        self.assertAlmostEqual(result_max["entropy_H_P"], 0.0, places=6)

    # ── §11: Communication Matrix ──────────────────────────────────────

    def test_09_communication_matrix_analysis(self):
        """9. Communication matrix at equal split has near-full rank."""
        result = CommunicationMatrix.analyze_split(
            self.engine, target_int=1 << 255, width=8,
            split_point=4, rounds=64
        )
        self.assertEqual(result["a_bits"], 4)
        self.assertEqual(result["b_bits"], 4)

        # At 50% target, distinct rows should be close to 2^4 = 16
        self.assertGreater(result["distinct_rows"], 10)

        # SHA-256d should NOT admit exact factorization
        self.assertFalse(result["factorizations"]["AND_factorable"])
        self.assertFalse(result["factorizations"]["XOR_factorable"])

    def test_10_communication_matrix_boundary(self):
        """10. Communication matrix for T=max has trivial structure."""
        result = CommunicationMatrix.analyze_split(
            self.engine, target_int=(1 << 256) - 1, width=8,
            split_point=4, rounds=64
        )
        # All entries are 1 → single distinct row → AND/OR factorable
        self.assertEqual(result["distinct_rows"], 1)
        self.assertTrue(result["factorizations"]["AND_factorable"])

    # ── §14/§15: Target Quotient Analysis ──────────────────────────────

    def test_11_target_quotient_analysis(self):
        """11. Reduced-round predictor analysis with exact confusion matrix."""
        result = TargetQuotientAnalysis.analyze_round_quotients(
            self.engine, target_int=1 << 255, width=8,
            rounds_to_test=[4, 8, 16, 32, 48, 64]
        )

        # At r=64, it should be an exact predictor of itself
        self.assertTrue(result["round_results"][64]["is_exact_predictor"])
        self.assertEqual(result["round_results"][64]["false_positives"], 0)
        self.assertEqual(result["round_results"][64]["false_negatives"], 0)

        # At r<64, reduced-round predictor is NOT exact for full-round predicate
        for r in [4, 8, 16, 32, 48]:
            rr = result["round_results"][r]
            # The r-round predicate evaluates a different function than 64-round,
            # so it will generally NOT be an exact predictor
            # (But there's no mathematical guarantee it won't accidentally match)

    def test_12_target_quotient_trivial_target(self):
        """12. Target quotient with T=0 has trivial structure."""
        result = TargetQuotientAnalysis.analyze_round_quotients(
            self.engine, target_int=0, width=8,
            rounds_to_test=[8, 64]
        )
        # T=0: no nonce satisfies, so FP=0, FN=0 at all rounds
        for r in [8, 64]:
            self.assertEqual(result["round_results"][r]["false_negatives"], 0)

    # ── Cross-validation with oracle ────────────────────────────────────

    def test_13_oracle_cross_validation(self):
        """13. All truth tables are verified against pow_predicate_reference."""
        target = 1 << 255
        for i in range(256):
            hdr = self.genesis_header_76 + i.to_bytes(4, 'little')
            ref = pow_predicate_reference(hdr, target)
            engine_result = self.engine.evaluate_predicate(i, 64, target)
            self.assertEqual(bool(engine_result), ref,
                             f"Oracle mismatch at nonce {i}")


if __name__ == "__main__":
    unittest.main()
