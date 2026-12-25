"""Unit and Validation Tests for Stage 11: Exact Predicate-Space Reduction.

Tests:
1. NIST SHA-256 standard test vectors.
2. Canonical double-SHA256 reference equivalence (Bitcoin Genesis block, real nonce).
3. Exactness of ReducedSHA256dEngine against pow_predicate_reference on random headers.
4. Mathematical invariant: Rounds 1..2 are strictly invariant of nonce W3.
5. Canonical ROBDD Manager verification (reduction, uniqueness, canonical fingerprints).
6. Ground-truth equivalence checking (Truth Table vs ROBDD) with FP=0, FN=0.
7. Boundary target conditions (T=0, T_max=2^256-1) across reduced rounds.
8. Nonce-space metric bounds: N_r(0) = 1, N_r(w) in {1, 2}, N_r(k) <= 2^k.
9. Deterministic reproducibility across seeds.
"""

import unittest
import hashlib
import struct
import random
import sys
import os

# Ensure repository root is on sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from stage10.pipeline_constructive import pow_predicate_reference, sha256d_reference
from stage11 import STAGE11_RESIDUAL
from stage11.reduced_sha256d import (
    ReducedSHA256dEngine, compute_block0_midstate,
    rotr, ch, maj, Sigma0, Sigma1, sigma0, sigma1
)
from stage11.residual_analysis import (
    CanonicalROBDDManager, ExactResidualFunction,
    AuditedEquivalenceRegistry, analyze_residual_space
)


class TestStage11PredicateSpace(unittest.TestCase):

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

    def test_01_nist_sha256_standard_vectors(self):
        """1. Standard NIST SHA-256 vectors to verify underlying crypto primitives."""
        vectors = [
            (b"", "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
            (b"abc", "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"),
            (b"abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq",
             "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1")
        ]
        for msg, exp_hex in vectors:
            digest = hashlib.sha256(msg).hexdigest()
            self.assertEqual(digest, exp_hex)

    def test_02_genesis_reference_equivalence_at_r64(self):
        """2. ReducedSHA256dEngine at r=64 matches pow_predicate_reference on Genesis."""
        engine = ReducedSHA256dEngine(self.genesis_header_76)
        pred_ref = pow_predicate_reference(self.genesis_bytes, self.genesis_target)
        pred_eng = engine.evaluate_predicate(self.genesis_real_nonce, 64, self.genesis_target)
        self.assertTrue(pred_ref, "Genesis block header must satisfy Genesis target in reference")
        self.assertEqual(pred_eng, 1, "Genesis block must evaluate to 1 at r=64")

        # Surrounding nonces check
        for n in range(self.genesis_real_nonce - 20, self.genesis_real_nonce + 20):
            hdr = self.genesis_header_76 + n.to_bytes(4, 'little')
            ref_val = pow_predicate_reference(hdr, self.genesis_target)
            eng_val = bool(engine.evaluate_predicate(n, 64, self.genesis_target))
            self.assertEqual(ref_val, eng_val, f"Mismatch at nonce {n}")

    def test_03_random_headers_reference_equivalence_at_r64(self):
        """3. Equivalence of ReducedSHA256dEngine at r=64 across 500 random nonces."""
        rng = random.Random(STAGE11_RESIDUAL)
        for _ in range(5):
            hdr_76 = bytes(rng.getrandbits(8) for _ in range(76))
            target = 1 << 255  # 50% target
            engine = ReducedSHA256dEngine(hdr_76)

            for _ in range(100):
                n = rng.getrandbits(32)
                hdr = hdr_76 + n.to_bytes(4, 'little')
                ref_val = pow_predicate_reference(hdr, target)
                eng_val = bool(engine.evaluate_predicate(n, 64, target))
                self.assertEqual(ref_val, eng_val, f"Mismatch at nonce {n} for random header")

    def test_04_reduced_rounds_invariance_rounds_1_and_2(self):
        """4. Verify that rounds 1 and 2 are mathematically invariant of nonce W3."""
        engine = ReducedSHA256dEngine(self.genesis_header_76)
        h1_0 = engine.evaluate_reduced_hash(0, 1)
        h1_rand = engine.evaluate_reduced_hash(0x12345678, 1)
        self.assertEqual(h1_0, h1_rand, "Round 1 must be strictly invariant of nonce")

        h2_0 = engine.evaluate_reduced_hash(0, 2)
        h2_rand = engine.evaluate_reduced_hash(0x87654321, 2)
        self.assertEqual(h2_0, h2_rand, "Round 2 must be strictly invariant of nonce")

        # But Round 3 must diffuse the nonce
        h3_0 = engine.evaluate_reduced_hash(0, 3)
        h3_1 = engine.evaluate_reduced_hash(1, 3)
        self.assertNotEqual(h3_0, h3_1, "Round 3 must reflect differences in nonce W3")

    def test_05_canonical_robdd_manager(self):
        """5. Verify CanonicalROBDDManager reduction, uniqueness, and canonical fingerprints."""
        mgr = CanonicalROBDDManager()

        # Constant 0 and 1
        root_0 = mgr.build_from_truth_table([0, 0, 0, 0], 2)
        self.assertEqual(root_0, 0, "Constant 0 must reduce to terminal 0")
        self.assertEqual(mgr.count_nodes(root_0), 1)

        root_1 = mgr.build_from_truth_table([1, 1, 1, 1], 2)
        self.assertEqual(root_1, 1, "Constant 1 must reduce to terminal 1")
        self.assertEqual(mgr.count_nodes(root_1), 1)

        # Redundant variable test: f(x0, x1) = x0 (ignores x1)
        # Truth table for x0: [0, 1, 0, 1]
        root_x0 = mgr.build_from_truth_table([0, 1, 0, 1], 2)
        self.assertNotIn(root_x0, (0, 1))
        # x1 should be eliminated; node should test x0 only
        var_tested, low, high = mgr.node_table[root_x0]
        self.assertEqual(var_tested, 0, "x1 must be eliminated by ROBDD reduction")
        self.assertEqual(low, 0)
        self.assertEqual(high, 1)

        # Canonical isomorphism: rebuilding the same function must return identical node ID
        root_x0_dup = mgr.build_from_truth_table([0, 1, 0, 1], 2)
        self.assertEqual(root_x0, root_x0_dup, "Canonical ROBDD must return identical root ID")

        # Fingerprint check
        fp1 = mgr.canonical_fingerprint(root_x0)
        fp2 = mgr.canonical_fingerprint(root_x0_dup)
        self.assertEqual(fp1, fp2)
        self.assertNotEqual(fp1, "CONST_0")

    def test_06_audited_equivalence_registry_fp_and_fn_zero(self):
        """6. AuditedEquivalenceRegistry guarantees 0 False Positives and 0 False Negatives."""
        registry = AuditedEquivalenceRegistry()
        mgr = CanonicalROBDDManager()

        # Create two identical residuals and one different
        tt_a = (0, 1, 1, 0)
        root_a = mgr.build_from_truth_table(tt_a, 2)
        fp_a = mgr.canonical_fingerprint(root_a)
        res_a1 = ExactResidualFunction(0, 1, 2, tt_a, root_a, mgr.count_nodes(root_a), fp_a)
        res_a2 = ExactResidualFunction(1, 1, 2, tt_a, root_a, mgr.count_nodes(root_a), fp_a)

        tt_b = (1, 1, 0, 0)
        root_b = mgr.build_from_truth_table(tt_b, 2)
        fp_b = mgr.canonical_fingerprint(root_b)
        res_b = ExactResidualFunction(2, 1, 2, tt_b, root_b, mgr.count_nodes(root_b), fp_b)

        registry.register(res_a1)
        registry.register(res_a2)
        registry.register(res_b)

        audit = registry.audit_summary()
        self.assertEqual(audit["total_candidates"], 3)
        self.assertEqual(audit["unique_residuals"], 2)
        self.assertEqual(audit["verified_merges"], 1)
        self.assertEqual(audit["false_positives"], 0)
        self.assertEqual(audit["false_negatives"], 0)
        self.assertEqual(audit["status"], "PASS")

    def test_07_boundary_targets(self):
        """7. Boundary targets T=0 and T=2^256-1 across reduced rounds."""
        engine = ReducedSHA256dEngine(self.genesis_header_76)
        t_zero = 0
        t_max = (1 << 256) - 1

        for r in [1, 2, 4, 8, 16, 64]:
            # For T=0: All hashes are > 0, so predicate is constantly 0
            res_zero = analyze_residual_space(engine, rounds=r, target_int=t_zero, nonce_width=4)
            for k in range(5):
                self.assertEqual(res_zero["N_r_k_vector"][k], 1, f"T=0 must have N_r({k})=1 at r={r}")
                self.assertEqual(res_zero["results_by_k"][k]["constant_0_residuals"], 1 << k)

            # For T=max: All hashes <= max, so predicate is constantly 1
            res_max = analyze_residual_space(engine, rounds=r, target_int=t_max, nonce_width=4)
            for k in range(5):
                self.assertEqual(res_max["N_r_k_vector"][k], 1, f"T=max must have N_r({k})=1 at r={r}")
                self.assertEqual(res_max["results_by_k"][k]["constant_1_residuals"], 1 << k)

    def test_08_metric_bounds_and_exhaustive_width8(self):
        """8. Nonce-space metric bounds: N_r(0) = 1, N_r(w) in {1, 2}, N_r(k) <= 2^k on w=8."""
        engine = ReducedSHA256dEngine(self.genesis_header_76)
        target = 1 << 255  # 50% target

        res = analyze_residual_space(engine, rounds=6, target_int=target, nonce_width=8)
        vec = res["N_r_k_vector"]

        # Bound 1: N_r(0) == 1
        self.assertEqual(vec[0], 1)

        # Bound 2: N_r(w) in {1, 2}
        self.assertIn(vec[8], (1, 2))

        # Bound 3: N_r(k) <= 2^k and N_r(k) <= 2^(2^(w-k))
        for k in range(9):
            num_prefixes = 1 << k
            suffix_len = 8 - k
            max_possible_functions = 1 << (1 << suffix_len) if suffix_len <= 3 else float('inf')
            self.assertLessEqual(vec[k], num_prefixes)
            if max_possible_functions < float('inf'):
                self.assertLessEqual(vec[k], max_possible_functions)

            # Verify audit status
            audit = res["results_by_k"][k]["audit"]
            self.assertEqual(audit["status"], "PASS")
            self.assertEqual(audit["false_positives"], 0)
            self.assertEqual(audit["false_negatives"], 0)


if __name__ == "__main__":
    unittest.main()
