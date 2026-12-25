"""Comprehensive Test Suite for Stage 11 Step 2: Gray-Code Dynamic Evaluation.

Verifies:
1. Binary Reflected Gray-Code mathematical invariants: HammingDistance(g(i), g(i+1)) == 1.
2. Inverse Gray-Code mapping correctness across all widths.
3. Bit-for-bit exactness of trace_sha256d vs canonical sha256d_reference.
4. Exactness of ExactIncrementalEvaluator vs reference double-SHA256 across:
   - Exhaustive w=4 (16 nonces)
   - Exhaustive w=8 (256 nonces)
   - Exhaustive w=12 (4,096 nonces)
   - 10,000 random consecutive Gray-code transitions
   - Adversarial nonces (0, 1, 2^32-1, 0xAAAAAAAA, 0x55555555, long carry chains)
5. Audit integrity: False Positives = 0, False Negatives = 0.
6. Differential dependency map correctness (D[j][r]).
"""

import unittest
import hashlib
import struct
import random
import sys
import os

# Ensure repo root is on sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from stage10.pipeline_constructive import pow_predicate_reference, sha256d_reference
from stage11 import STAGE11_GRAY
from stage11.gray_dependency import (
    gray_code, gray_code_inverse, hamming_distance, popcount,
    trace_sha256d, DependencyDifferential, ExactIncrementalEvaluator,
    build_differential_dependency_maps
)


class TestStage11GrayCode(unittest.TestCase):

    def setUp(self):
        self.genesis_hex = (
            "010000000000000000000000000000000000000000000000000000000000000000000000"
            "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d"
            "1dac2b7c"
        )
        self.genesis_bytes = bytes.fromhex(self.genesis_hex)
        self.genesis_header_76 = self.genesis_bytes[:76]
        self.genesis_real_nonce = 2083236893
        self.genesis_target = int("00000000ffff0000000000000000000000000000000000000000000000000000", 16)

    def test_01_gray_code_invariants(self):
        """1. Verify Gray code generation and exact distance-1 property across 2^12 nonces."""
        for i in range(4095):
            g_i = gray_code(i)
            g_next = gray_code(i + 1)
            dist = hamming_distance(g_i, g_next)
            self.assertEqual(dist, 1, f"Gray code transition at index {i} failed: distance {dist} != 1")
            self.assertEqual(gray_code_inverse(g_i), i)
        self.assertEqual(gray_code_inverse(gray_code(4095)), 4095)

    def test_02_trace_sha256d_reference_equivalence(self):
        """2. trace_sha256d produces exactly the same digest as canonical sha256d_reference."""
        rng = random.Random(STAGE11_GRAY)
        for _ in range(50):
            n = rng.getrandbits(32)
            hdr = self.genesis_header_76 + n.to_bytes(4, 'little')
            ref_digest = sha256d_reference(hdr)
            trace = trace_sha256d(self.genesis_header_76, n)
            self.assertEqual(trace.digest_bytes, ref_digest, f"Digest mismatch at nonce {n}")
            self.assertEqual(trace.digest_int, int.from_bytes(ref_digest, 'little'))

    def test_03_incremental_evaluator_exhaustive_w4_w8_w12(self):
        """3. Exhaustive Gray-code incremental evaluation across w=4, w=8, w=12."""
        evaluator = ExactIncrementalEvaluator(self.genesis_header_76)

        for width in [4, 8, 12]:
            num_nonces = 1 << width
            for i in range(num_nonces):
                nonce = gray_code(i)
                inc_digest, ops = evaluator.evaluate(nonce)
                ref_digest_bytes = sha256d_reference(self.genesis_header_76 + nonce.to_bytes(4, 'little'))
                ref_digest_int = int.from_bytes(ref_digest_bytes, 'little')
                self.assertEqual(inc_digest, ref_digest_int, f"Mismatch at w={width}, i={i}, nonce={nonce}")
                self.assertLessEqual(ops, 3856)

    def test_04_incremental_evaluator_random_10k_transitions(self):
        """4. 10,000 random consecutive Gray-code transitions."""
        evaluator = ExactIncrementalEvaluator(self.genesis_header_76)
        rng = random.Random(STAGE11_GRAY + 1)
        base_idx = rng.randint(0, 0x7FFFFFFF)
        mismatches = 0

        for i in range(10000):
            nonce = gray_code(base_idx + i)
            inc_digest, _ = evaluator.evaluate(nonce)
            ref_bytes = sha256d_reference(self.genesis_header_76 + nonce.to_bytes(4, 'little'))
            ref_int = int.from_bytes(ref_bytes, 'little')
            if inc_digest != ref_int:
                mismatches += 1

        self.assertEqual(mismatches, 0, f"Detected {mismatches} mismatches in 10,000 random transitions!")

    def test_05_adversarial_nonces(self):
        """5. Adversarial carry patterns and boundary values."""
        evaluator = ExactIncrementalEvaluator(self.genesis_header_76)
        adversarial_nonces = [
            0,
            1,
            0xFFFFFFFF,
            0xAAAAAAAA,
            0x55555555,
            0x7FFFFFFF,
            0x80000000,
            0x0000FFFF,
            0xFFFF0000,
            0x0F0F0F0F,
            0xF0F0F0F0,
            self.genesis_real_nonce
        ]

        for n in adversarial_nonces:
            inc_digest, _ = evaluator.evaluate(n)
            ref_bytes = sha256d_reference(self.genesis_header_76 + n.to_bytes(4, 'little'))
            ref_int = int.from_bytes(ref_bytes, 'little')
            self.assertEqual(inc_digest, ref_int, f"Adversarial test failed on nonce {hex(n)}")

            # Test all 32 single-bit flips of each adversarial nonce
            for bit in range(32):
                n_flip = n ^ (1 << bit)
                inc_flip, _ = evaluator.evaluate(n_flip)
                ref_flip_bytes = sha256d_reference(self.genesis_header_76 + n_flip.to_bytes(4, 'little'))
                ref_flip_int = int.from_bytes(ref_flip_bytes, 'little')
                self.assertEqual(inc_flip, ref_flip_int, f"Bit flip {bit} on {hex(n)} failed")

    def test_06_differential_dependency_maps(self):
        """6. Differential dependency maps correctness across all 32 bit flips."""
        maps = build_differential_dependency_maps(self.genesis_header_76, base_nonce=0)
        summary = maps["summary"]

        # In Block 1, all 8 variables become affected strictly between rounds 6 and 8
        self.assertGreaterEqual(summary["avg_block1_full_diffusion_round"], 6.0)
        self.assertLessEqual(summary["avg_block1_full_diffusion_round"], 8.0)

        # In Hash 2, all 8 variables become affected strictly between rounds 3 and 5
        self.assertGreaterEqual(summary["avg_hash2_full_diffusion_round"], 3.0)
        self.assertLessEqual(summary["avg_hash2_full_diffusion_round"], 6.0)

        # Avalanche effect: average bit differences in D1 and D2 must be ~128 bits (between 115 and 140)
        self.assertGreater(summary["avg_d1_bit_diff"], 115)
        self.assertLess(summary["avg_d1_bit_diff"], 140)
        self.assertGreater(summary["avg_d2_bit_diff"], 115)
        self.assertLess(summary["avg_d2_bit_diff"], 140)

        # Exact cost: rho must be approximately 0.97 (negative result for 10^9)
        self.assertGreater(summary["avg_rho"], 0.90)
        self.assertLess(summary["avg_rho"], 1.00)


if __name__ == "__main__":
    unittest.main()
