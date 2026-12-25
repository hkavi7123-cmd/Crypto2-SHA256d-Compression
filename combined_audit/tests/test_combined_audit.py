"""Combined Audit: Master Correctness, Adversarial & Equivalence Test Suite.

Enforces 0 False Positives and 0 False Negatives against reference SHA-256d/Bitcoin PoW oracle.
Tests:
- Known Bitcoin historical blocks (Genesis, Block 1)
- Boundary nonces (0, 1, 2^8, 2^16, 2^31-1, 2^31, 2^32-1)
- Adversarial carry-stressing nonces (alternating bits, ripple carries)
- 10,000 randomized nonces
- Multiple difficulty thresholds (Easy, Medium, Hard, Real difficulty-1)
- Exact operational ledger consistency
"""

import pytest
import hashlib
import random
from typing import List
from combined_audit.combined_pipeline import CombinedReductionPipeline
from combined_audit.cost_ledger import compute_combined_ledger, C_BASELINE_CORRECTED
from stage14.oracle.oracle_vectors import (
    GENESIS_HEADER_76, GENESIS_TARGET_INT, GENESIS_NONCE,
    BLOCK1_HEADER_76, BLOCK1_NONCE, TARGET_EASY, TARGET_MEDIUM, TARGET_HARD
)


def ground_truth_pow(header_76: bytes, nonce: int, target_int: int) -> bool:
    hdr = header_76 + nonce.to_bytes(4, 'little')
    digest = hashlib.sha256(hashlib.sha256(hdr).digest()).digest()
    digest_int = int.from_bytes(digest, 'little')
    return digest_int <= target_int


class TestCombinedAudit:

    def test_01_genesis_block_and_winning_nonce(self):
        """Validates that Genesis winning nonce passes and non-winning nonces fail."""
        pipeline = CombinedReductionPipeline(GENESIS_HEADER_76, GENESIS_TARGET_INT)

        # Winning nonce: 2083236893 (0x7c2bac1d)
        survived, is_valid, digest = pipeline.evaluate_candidate(GENESIS_NONCE)
        assert survived is True, "Genesis winning nonce was erroneously pruned by early abort!"
        assert is_valid is True, "Genesis winning nonce failed PoW comparison!"

        # Nonce 0 must fail
        survived_0, is_valid_0, _ = pipeline.evaluate_candidate(0)
        assert is_valid_0 is False
        assert survived_0 is False  # Correctly pruned

    def test_02_real_bitcoin_block1(self):
        """Validates Block 1 winning nonce (2573394689) against Block 1 header."""
        target_diff1 = GENESIS_TARGET_INT
        pipeline = CombinedReductionPipeline(BLOCK1_HEADER_76, target_diff1)

        survived, is_valid, digest = pipeline.evaluate_candidate(BLOCK1_NONCE)
        assert survived is True, "Block 1 winning nonce was erroneously pruned!"
        assert is_valid is True, "Block 1 winning nonce failed PoW comparison!"

    def test_03_boundary_nonces(self):
        """Tests critical boundary nonces: 0, 1, 0xFF, 0x100, 0xFFFF, 0x10000, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF."""
        pipeline = CombinedReductionPipeline(GENESIS_HEADER_76, GENESIS_TARGET_INT)
        boundary_nonces = [
            0x00000000, 0x00000001, 0x00000002, 0x0000007F, 0x00000080,
            0x000000FF, 0x00000100, 0x00007FFF, 0x00008000, 0x0000FFFF,
            0x00010000, 0x7FFFFFFF, 0x80000000, 0x80000001, 0xFFFFFFFE, 0xFFFFFFFF
        ]

        for n in boundary_nonces:
            survived, is_valid, digest = pipeline.evaluate_candidate(n)
            expected_valid = ground_truth_pow(GENESIS_HEADER_76, n, GENESIS_TARGET_INT)

            if expected_valid:
                assert survived is True, f"False Negative at boundary nonce {hex(n)}"
                assert is_valid is True
            else:
                assert is_valid is False, f"False Positive at boundary nonce {hex(n)}"

    def test_04_adversarial_carry_patterns(self):
        """Tests bit patterns designed to stress modular additions and rotation boundaries."""
        pipeline = CombinedReductionPipeline(GENESIS_HEADER_76, GENESIS_TARGET_INT)
        adversarial_nonces = [
            0x55555555, 0xAAAAAAAA, 0x33333333, 0xCCCCCCCC,
            0x0F0F0F0F, 0xF0F0F0F0, 0x00FF00FF, 0xFF00FF00,
            0x0000FFFF, 0xFFFF0000, 0x01234567, 0x89ABCDEF,
            0x7FFFFFFF, 0x80000000, 0x00000000, 0xFFFFFFFF
        ]

        for n in adversarial_nonces:
            survived, is_valid, digest = pipeline.evaluate_candidate(n)
            expected_valid = ground_truth_pow(GENESIS_HEADER_76, n, GENESIS_TARGET_INT)
            assert is_valid == expected_valid, f"Mismatch on adversarial nonce {hex(n)}"

    def test_05_target_boundary_conditions(self):
        """Tests easy, medium, and difficult target thresholds with exact zero FP/FN verification."""
        for target in [TARGET_EASY, TARGET_MEDIUM, TARGET_HARD]:
            pipeline = CombinedReductionPipeline(GENESIS_HEADER_76, target)
            for n in range(500):
                survived, is_valid, _ = pipeline.evaluate_candidate(n)
                expected_valid = ground_truth_pow(GENESIS_HEADER_76, n, target)

                if expected_valid:
                    assert survived is True, f"False Negative on nonce {n} for target {hex(target)}"
                    assert is_valid is True
                else:
                    assert is_valid is False, f"False Positive on nonce {n} for target {hex(target)}"

    def test_06_random_10k_candidates_oracle_equivalence(self):
        """Exhaustively verifies 10,000 random nonces against the trusted oracle."""
        rng = random.Random(133742)
        candidates = [rng.randint(0, 0xFFFFFFFF) for _ in range(10000)]
        pipeline = CombinedReductionPipeline(GENESIS_HEADER_76, GENESIS_TARGET_INT)

        fp_count = 0
        fn_count = 0

        for n in candidates:
            survived, is_valid, _ = pipeline.evaluate_candidate(n)
            oracle_valid = ground_truth_pow(GENESIS_HEADER_76, n, GENESIS_TARGET_INT)

            if is_valid and not oracle_valid:
                fp_count += 1
            if not is_valid and oracle_valid:
                fn_count += 1

        assert fp_count == 0, f"Detected {fp_count} False Positives in 10,000 candidates!"
        assert fn_count == 0, f"Detected {fn_count} False Negatives in 10,000 candidates!"

    def test_07_exact_ledger_reconciliation(self):
        """Verifies mathematical consistency of the operation ledger and overlap elimination."""
        ledger = compute_combined_ledger()

        # Check that baseline is exactly 3472 ops
        assert ledger.baseline_ops == 3472

        # Check double counting removal
        # Naive claimed: 384 + 105 + 96 = 585 ops
        assert ledger.naive_sum_saved == 585
        # Double-counted ops: 384 (Stage 10 re-subtraction) + 75 (early exit overlap) = 459 ops
        assert ledger.double_counted_ops == 459

        # Genuine savings: 105 (Stage 13) + 21 (Stage 14 incremental round-60) = 126 ops
        assert ledger.total_genuine_saved == 126

        # Actual effective operations: 3472 - 126 = 3346 ops
        assert ledger.actual_effective_ops == 3346

        # Speedup relative to corrected baseline: 3472 / 3346 = 1.03766x
        assert pytest.approx(ledger.actual_combined_gain_vs_3472, rel=1e-4) == 1.03766
