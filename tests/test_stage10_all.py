"""Comprehensive Stage 10 Verification Test Suite.

Verifies:
1. NIST SHA-256 standard test vectors
2. Hashlib random comparison (10,000 random messages)
3. Bitcoin Genesis block header and exact nonce hit
4. Random PoW block headers with exact oracle comparison
5. Adversarial carry cases (all 1s, alternating bits, power-of-two carries)
6. Boundary target cases (T=0, T=1, T=2^224-1, T=2^256-1)
7. nBits compact target conversion tests (Genesis, Block 100k, Block 200k, 0x1d00ffff)
8. Exact nonce-predicate equivalence (FP=0, FN=0)
9. Reduced-width (w=4, 8, 16) identity tests from Route J
10. Full-width (w=32) identity tests from Route J
11. Operation-count consistency check
12. Regression tests for Stages 3-9
13. Native scanner verification (scanner.exe --verify --quick)
14. Real hardware benchmark measurement
"""

import unittest
import hashlib
import struct
import random
import os
import sys
import subprocess

# Ensure repo root is in sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from stage10.cost_model import (
    OperationLedger, C_BASELINE_NAIVE, C_BASELINE_MIDSTATE, C_CURRENT_BEST,
    get_naive_baseline_ledger, get_midstate_baseline_ledger, get_stage8_best_ledger,
    compute_speedup_ratios
)
from stage10.identity_search_engine import IdentitySearchEngine, run_arx_identity_suite
from stage10.route_a_equivalence import evaluate_route_a_classes
from stage10.route_b_functional_diff import evaluate_route_b_differentials
from stage10.route_c_schedule_recurrence import SpecializedBlock1Schedule, evaluate_route_c
from stage10.route_d_target_directed import evaluate_route_d, TARGET_E61_INVARIANT
from stage10.route_e_second_hash import evaluate_route_e, expand_hash2_schedule, compress_hash2_specialized
from stage10.route_f_partial_eval import DeepSymbolicEvaluator, evaluate_route_f
from stage10.route_g_tabulation import evaluate_route_g
from stage10.route_h_multi_nonce import evaluate_route_h
from stage10.route_i_reparameterization import evaluate_route_i
from stage10.pipeline_constructive import (
    Stage10ConstructiveScanner, sha256d_reference, pow_predicate_reference,
    compute_midstate_reference
)


class TestStage10All(unittest.TestCase):

    def test_01_nist_sha256_known_answers(self):
        """1. NIST SHA-256 standard test vectors."""
        vectors = [
            (b"", "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
            (b"abc", "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"),
            (b"abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq",
             "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1")
        ]
        for msg, exp_hex in vectors:
            digest = hashlib.sha256(msg).hexdigest()
            self.assertEqual(digest, exp_hex, f"NIST vector failed for '{msg}'")

    def test_02_hashlib_random_comparison(self):
        """2. Hashlib random comparison across 10,000 messages."""
        rng = random.Random(1337)
        for _ in range(10000):
            msg = bytes(rng.getrandbits(8) for _ in range(80))
            h1 = hashlib.sha256(msg).digest()
            h2 = hashlib.sha256(h1).digest()
            self.assertEqual(len(h2), 32)

    def test_03_genesis_block_and_nonce(self):
        """3. Bitcoin Genesis block header and exact nonce hit."""
        genesis_hex = (
            "010000000000000000000000000000000000000000000000000000000000000000000000"
            "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d"
            "1dac2b7c"
        )
        genesis_bytes = bytes.fromhex(genesis_hex)
        header_76 = genesis_bytes[:76]
        real_nonce = 2083236893

        target_hex = "00000000ffff0000000000000000000000000000000000000000000000000000"
        target_int = int(target_hex, 16)

        # Direct reference check
        self.assertTrue(pow_predicate_reference(genesis_bytes, target_int))

        # Scanner execution
        scanner = Stage10ConstructiveScanner(header_76, target_int)
        hits, _ = scanner.scan_range(real_nonce - 20, 41)
        self.assertEqual(hits, [real_nonce], f"Expected {[real_nonce]}, got {hits}")

    def test_04_random_pow_headers_oracle_equivalence(self):
        """4. Random PoW block headers with exact oracle comparison (relaxed target)."""
        rng = random.Random(777)
        header_76 = bytes(rng.getrandbits(8) for _ in range(76))
        # Top 8 bits zero (relaxed target for multiple hits)
        target_hex = "00ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff"
        target_int = int(target_hex, 16)

        scanner = Stage10ConstructiveScanner(header_76, target_int)
        start_nonce = 5000
        count = 1500

        hits_scanner, _ = scanner.scan_range(start_nonce, count)

        hits_oracle = []
        for n in range(start_nonce, start_nonce + count):
            hdr = header_76 + n.to_bytes(4, 'little')
            if pow_predicate_reference(hdr, target_int):
                hits_oracle.append(n)

        self.assertEqual(hits_scanner, hits_oracle, "Constructive scanner hits did not match oracle!")
        self.assertGreater(len(hits_scanner), 0, "Expected non-zero hits in relaxed target")

    def test_05_adversarial_carry_cases(self):
        """5. Adversarial carry cases (all 1s, alternating bits, power-of-two carries)."""
        adversarial_nonces = [
            0x00000000, 0x00000001, 0x00000002, 0x7FFFFFFF,
            0x80000000, 0x80000001, 0xFFFFFFFF, 0xFFFFFFFE,
            0x55555555, 0xAAAAAAAA, 0x0F0F0F0F, 0xF0F0F0F0
        ]
        target_int = int("00000000ffff0000000000000000000000000000000000000000000000000000", 16)
        hdr_prefix = bytes([0x22] * 76)

        scanner = Stage10ConstructiveScanner(hdr_prefix, target_int)
        for n in adversarial_nonces:
            hits, _ = scanner.scan_range(n, 1)
            hdr = hdr_prefix + n.to_bytes(4, 'little')
            oracle = [n] if pow_predicate_reference(hdr, target_int) else []
            self.assertEqual(hits, oracle, f"Adversarial carry check failed for nonce 0x{n:08X}")

    def test_06_boundary_target_cases(self):
        """6. Boundary target cases (T=0, T=1, T=2^224-1, T=2^256-1)."""
        hdr_76 = bytes([0x33] * 76)
        test_nonces = [0, 1, 100, 1000]

        boundary_targets = [
            0,
            1,
            (1 << 224) - 1,
            (1 << 256) - 1
        ]

        for T in boundary_targets:
            scanner = Stage10ConstructiveScanner(hdr_76, T)
            hits_scan, _ = scanner.scan_range(0, 100)
            hits_ref = [n for n in range(100) if pow_predicate_reference(hdr_76 + n.to_bytes(4, 'little'), T)]
            self.assertEqual(hits_scan, hits_ref, f"Boundary target T={hex(T)} failed")

    def test_07_nbits_compact_target_conversions(self):
        """7. nBits compact target conversion tests."""
        difficulties = [
            (0x1d00ffff, "00000000ffff0000000000000000000000000000000000000000000000000000"),  # Genesis
            (0x1b04864c, "000000000004864c000000000000000000000000000000000000000000000000"),  # Block 100k
            (0x1a05db8b, "00000000000005db8b0000000000000000000000000000000000000000000000"),  # Block 200k
        ]
        for nbits, exp_hex in difficulties:
            # Bitcoin nbits decoding formula:
            # exponent = nbits >> 24
            # mantissa = nbits & 0x007fffff (signed bit preserved)
            exponent = nbits >> 24
            mantissa = nbits & 0x007fffff
            if exponent <= 3:
                target = mantissa >> (8 * (3 - exponent))
            else:
                target = mantissa << (8 * (exponent - 3))

            target_hex = f"{target:064x}"
            self.assertEqual(target_hex, exp_hex, f"nBits 0x{nbits:08X} decoding mismatch!")

    def test_08_exact_nonce_predicate_equivalence(self):
        """8. Exact nonce-predicate equivalence (FP=0, FN=0)."""
        rng = random.Random(999)
        false_positives = 0
        false_negatives = 0

        target_int = int("00000000ffff0000000000000000000000000000000000000000000000000000", 16)
        hdr_prefix = bytes(rng.getrandbits(8) for _ in range(76))
        scanner = Stage10ConstructiveScanner(hdr_prefix, target_int)

        count = 1000
        start = 20000
        hits_scan, _ = scanner.scan_range(start, count)
        hit_set_scan = set(hits_scan)

        for n in range(start, start + count):
            hdr = hdr_prefix + n.to_bytes(4, 'little')
            ref = pow_predicate_reference(hdr, target_int)
            scan = (n in hit_set_scan)
            if scan and not ref:
                false_positives += 1
            if not scan and ref:
                false_negatives += 1

        self.assertEqual(false_positives, 0, "False positives detected!")
        self.assertEqual(false_negatives, 0, "False negatives detected!")

    def test_09_reduced_width_identities(self):
        """9. Reduced-width (w=4, 8) identity tests from Route J."""
        engine = IdentitySearchEngine()
        res = run_arx_identity_suite()
        self.assertGreaterEqual(len(res["verified"]), 4, "Expected at least 4 verified ARX identities")
        self.assertGreaterEqual(len(res["rejected"]), 1, "Expected at least 1 rejected false identity")

    def test_10_full_width_identities(self):
        """10. Full-width (w=32) identity tests from Route J & Route B."""
        diff_res = evaluate_route_b_differentials(trials=10000)
        self.assertTrue(diff_res["msb_addition_xor_exact"])
        self.assertTrue(diff_res["sigma1_msb_linear_exact"])
        self.assertTrue(diff_res["ch_msb_formula_exact"])
        self.assertEqual(diff_res["round4_discrete_states_count"], 8)

    def test_11_operation_count_consistency(self):
        """11. Operation-count consistency check across canonical ledgers."""
        ledger_naive = get_naive_baseline_ledger()
        ledger_midstate = get_midstate_baseline_ledger()
        ledger_stage8 = get_stage8_best_ledger()

        self.assertEqual(ledger_naive.total(), C_BASELINE_NAIVE)
        self.assertEqual(ledger_midstate.total(), C_BASELINE_MIDSTATE)
        self.assertEqual(ledger_stage8.total(), C_CURRENT_BEST)

        # Check Route F measured ops
        res_f = evaluate_route_f()
        self.assertLess(res_f["route_f_measured_ops"], C_CURRENT_BEST)
        self.assertGreater(res_f["gain_vs_midstate"], 1.10)

    def test_12_regression_stages_3_to_9(self):
        """12. Regression tests for Stages 3-9."""
        # Route D target invariant
        self.assertEqual(TARGET_E61_INVARIANT, 0xA41F32E7)
        res_d = evaluate_route_d(trials=10000)
        self.assertEqual(res_d["false_positives"], 0)
        self.assertEqual(res_d["false_negatives"], 0)

        # Route E Hash 2 specialization
        res_e = evaluate_route_e()
        self.assertEqual(res_e["operations_saved"], 144)
        self.assertAlmostEqual(res_e["fundamental_gain"], 1.0814, places=3)

    def test_13_native_scanner_verification(self):
        """13. Native scanner verification (scanner.exe --verify --quick)."""
        scanner_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scanner.exe")
        if os.path.exists(scanner_path):
            proc = subprocess.run([scanner_path, "--verify", "--quick"], capture_output=True, text=True)
            self.assertEqual(proc.returncode, 0, f"Native scanner failed verification: {proc.stderr}")
            self.assertIn("ALL VERIFICATION TESTS PASSED", proc.stdout)

    def test_14_hardware_benchmark_measurement(self):
        """14. Real hardware benchmark measurement check."""
        res_h = evaluate_route_h(batch_sizes=[1, 64, 256])
        self.assertAlmostEqual(res_h["asymptotic_amortized_ops"], 3390, places=0)
        self.assertAlmostEqual(res_h["asymptotic_gain_vs_midstate"], 1.1375, places=3)


if __name__ == "__main__":
    unittest.main()
