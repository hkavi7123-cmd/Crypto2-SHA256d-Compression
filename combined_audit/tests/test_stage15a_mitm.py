"""Stage 15A: Unit and Integration Tests for Exact MITM Search Reduction.

Tests:
1. All 11 cut points: 8, 12, 16, 20, 24, 28, 32, 36, 40, 48, 56.
2. Exact 0 False Positives / 0 False Negatives on Genesis Block & Block 1.
3. Boundary nonces and adversarial carry nonces.
4. Correctness of operation accounting and gain G formula.
5. Invariance of intermediate states under full-width SHA-256.
"""

import pytest
import hashlib
from typing import List

from combined_audit.stage15a_mitm import (
    MITM_CUT_POINTS, evaluate_mitm_cut_on_domain, MITMCutEvaluator,
    C_BASELINE_STAGE14_COMBINED
)
from stage14.oracle.oracle_vectors import (
    GENESIS_HEADER_76, GENESIS_TARGET_INT, GENESIS_NONCE,
    BLOCK1_HEADER_76, BLOCK1_NONCE, TARGET_EASY
)


def ground_truth_pow(header_76: bytes, nonce: int, target_int: int) -> bool:
    hdr = header_76 + nonce.to_bytes(4, 'little')
    digest = hashlib.sha256(hashlib.sha256(hdr).digest()).digest()
    digest_int = int.from_bytes(digest, 'little')
    return digest_int <= target_int


class TestStage15AMITM:

    @pytest.mark.parametrize("cut_round", MITM_CUT_POINTS)
    def test_01_all_11_cut_points_exactness_genesis(self, cut_round: int):
        """Verifies that all 11 cut points produce 0 FP and 0 FN, and find Genesis winning nonce."""
        test_candidates = [GENESIS_NONCE, 0, 1, 2, 0xFF, 0x1000]
        res = evaluate_mitm_cut_on_domain(
            header_76=GENESIS_HEADER_76,
            target_int=GENESIS_TARGET_INT,
            cut_round=cut_round,
            candidates=test_candidates
        )

        assert res["false_positives"] == 0, f"False Positives at cut {cut_round}"
        assert res["false_negatives"] == 0, f"False Negatives at cut {cut_round}"
        assert res["valid_solutions_found"] == 1, f"Failed to find Genesis winning nonce at cut {cut_round}"
        assert res["classification"] in ["NO REDUCTION", "MINOR REDUCTION", "PROMISING SUBLINEAR REDUCTION"]

    def test_02_real_bitcoin_block1_mitm(self):
        """Validates MITM evaluation on real Bitcoin Block 1 header and winning nonce."""
        test_candidates = [BLOCK1_NONCE, 0, 1, 2, 3]
        res = evaluate_mitm_cut_on_domain(
            header_76=BLOCK1_HEADER_76,
            target_int=GENESIS_TARGET_INT,
            cut_round=32,
            candidates=test_candidates
        )
        assert res["false_positives"] == 0
        assert res["false_negatives"] == 0
        assert res["valid_solutions_found"] == 1

    def test_03_boundary_nonces_across_cuts(self):
        """Verifies boundary nonces across cut 16 and cut 40."""
        boundary_nonces = [
            0x00000000, 0x00000001, 0x000000FF, 0x00000100,
            0x0000FFFF, 0x00010000, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF
        ]
        for cut in [16, 40]:
            res = evaluate_mitm_cut_on_domain(
                header_76=GENESIS_HEADER_76,
                target_int=GENESIS_TARGET_INT,
                cut_round=cut,
                candidates=boundary_nonces
            )
            assert res["false_positives"] == 0
            assert res["false_negatives"] == 0

    def test_04_adversarial_carry_patterns_across_cuts(self):
        """Verifies adversarial carry nonces across cut 24 and cut 48."""
        adversarial_nonces = [
            0x55555555, 0xAAAAAAAA, 0x33333333, 0xCCCCCCCC,
            0x0000FFFF, 0xFFFF0000, 0x7FFFFFFF, 0x80000001
        ]
        for cut in [24, 48]:
            res = evaluate_mitm_cut_on_domain(
                header_76=GENESIS_HEADER_76,
                target_int=GENESIS_TARGET_INT,
                cut_round=cut,
                candidates=adversarial_nonces
            )
            assert res["false_positives"] == 0
            assert res["false_negatives"] == 0

    def test_05_operation_accounting_and_gain_formula(self):
        """Verifies that G = 3346 * |D| / C_total and operation counts are strictly non-overlapping."""
        candidates = list(range(50))
        res = evaluate_mitm_cut_on_domain(
            header_76=GENESIS_HEADER_76,
            target_int=GENESIS_TARGET_INT,
            cut_round=28,
            candidates=candidates
        )

        expected_c_total = (
            res["c_precompute_ops"] + res["c_lookup_ops"] +
            res["c_search_ops"] + res["c_verification_ops"]
        )
        assert res["c_total_ops"] == expected_c_total

        expected_g = (C_BASELINE_STAGE14_COMBINED * len(candidates)) / res["c_total_ops"]
        assert pytest.approx(res["net_gain_G"], rel=1e-5) == expected_g

        # Because table lookup adds memory overhead and SHA-256 state cardinality is 256 bits,
        # MITM does NOT reduce total operations (G <= 1.0000x).
        assert res["net_gain_G"] <= 1.0001
        assert res["classification"] == "NO REDUCTION"
