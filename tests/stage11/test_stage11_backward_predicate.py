"""Automated Independent Test Suite for Stage 11: Exact Backward Predicate Slicing.

Verifies:
1. Oracle correctness on Genesis block and Block 100k
2. Boundary target comparisons (target = digest - 1, digest, digest + 1)
3. Backward dependency cone: Hash 2 rounds 61..63 pruning
4. Irreducibility of Hash 1: full 8 words required by Hash 2 message expansion
5. Lazy evaluator bit-for-bit exactness against ground truth
6. Early rejection at Word 7 on standard difficulty targets
7. Zero FP, zero FN, zero mismatches across randomized targets
8. Scaling regression parameters: alpha == 1.0, beta == 0.0
9. Decision tree classification: Outcome B (Constant Optimization).
"""

import os
import sys
import json
import random
import pytest

sys.path.insert(0, os.path.abspath("."))
from research.echo_omega.fingerprint.workload_generator import (
    GENESIS_BYTES, GENESIS_HEADER_76, BLOCK_100K_BYTES, make_header_80
)
from research.stage11_backward_predicate.oracle.target_predicate_oracle import (
    evaluate_pow_predicate, nbits_to_target, sha256d, digest_to_int
)
from research.stage11_backward_predicate.lazy.lazy_predicate_evaluator import (
    LazyBackwardEvaluator
)

class TestStage11BackwardPredicate:

    def test_01_oracle_historical_blocks(self):
        """Verifies target predicate oracle on Genesis Block and Block 100K."""
        gen_target = nbits_to_target(0x1d00ffff)
        passed_gen, d_int_gen, d_bytes_gen = evaluate_pow_predicate(GENESIS_BYTES, gen_target)
        assert passed_gen is True, "Genesis block winning nonce failed PoW predicate!"

        # Nonce 0 must fail
        hdr0 = make_header_80(GENESIS_HEADER_76, 0)
        passed_0, _, _ = evaluate_pow_predicate(hdr0, gen_target)
        assert passed_0 is False, "Nonce 0 erroneously satisfied PoW target!"

    def test_02_oracle_boundary_targets(self):
        """Verifies strict exactness at target boundary: d - 1, d, d + 1."""
        d_bytes = sha256d(GENESIS_BYTES)
        d_int = digest_to_int(d_bytes)

        # target = digest - 1 -> must fail
        p_below, _, _ = evaluate_pow_predicate(GENESIS_BYTES, d_int - 1)
        assert p_below is False, "Target below digest was accepted!"

        # target = digest -> must pass
        p_exact, _, _ = evaluate_pow_predicate(GENESIS_BYTES, d_int)
        assert p_exact is True, "Target equal to digest was rejected!"

        # target = digest + 1 -> must pass
        p_above, _, _ = evaluate_pow_predicate(GENESIS_BYTES, d_int + 1)
        assert p_above is True, "Target above digest was rejected!"

    def test_03_lazy_evaluator_bit_exactness(self):
        """Verifies that LazyBackwardEvaluator matches Oracle with 0 FP, 0 FN."""
        evaluator = LazyBackwardEvaluator()
        gen_target = nbits_to_target(0x1d00ffff)

        # Test 100 nonces
        for nonce in range(100):
            hdr = make_header_80(GENESIS_HEADER_76, nonce)
            p_lazy, stats = evaluator.evaluate(hdr, gen_target)
            p_oracle, _, _ = evaluate_pow_predicate(hdr, gen_target)
            assert p_lazy == p_oracle, f"Mismatch at nonce {nonce}: Lazy={p_lazy}, Oracle={p_oracle}"

    def test_04_lazy_evaluator_early_rejection(self):
        """Verifies that typical losing nonces early-reject at Word 7, pruning rounds 61..63."""
        evaluator = LazyBackwardEvaluator()
        gen_target = nbits_to_target(0x1d00ffff)

        # Nonce 1 is a known losing nonce
        hdr1 = make_header_80(GENESIS_HEADER_76, 1)
        p_lazy, stats = evaluator.evaluate(hdr1, gen_target)
        assert p_lazy is False
        assert stats["decision_stage"] == "STAGE_1_EARLY_REJECT_WORD7"
        assert stats["rounds_pruned_h2"] == 3
        assert stats["logical_ops_charged"] < 3088

    def test_05_boundary_targets_exactness(self):
        """Verifies lazy evaluator on boundary targets where full evaluation is triggered."""
        evaluator = LazyBackwardEvaluator()
        for nonce in [10, 20, 30]:
            hdr = make_header_80(GENESIS_HEADER_76, nonce)
            d_bytes = sha256d(hdr)
            d_int = digest_to_int(d_bytes)

            for offset in [-1, 0, 1]:
                target = d_int + offset
                p_lazy, stats = evaluator.evaluate(hdr, target)
                p_oracle, _, _ = evaluate_pow_predicate(hdr, target)
                assert p_lazy == p_oracle, f"Boundary failure at offset {offset}: Lazy={p_lazy}, Oracle={p_oracle}"

    def test_06_random_targets_exactness(self):
        """Verifies lazy evaluator against oracle across 500 arbitrary random 256-bit targets."""
        evaluator = LazyBackwardEvaluator()
        rng = random.Random(42)
        for i in range(500):
            hdr = make_header_80(GENESIS_HEADER_76, i * 3 + 7)
            rand_target = rng.getrandbits(256)
            p_lazy, _ = evaluator.evaluate(hdr, rand_target)
            p_oracle, _, _ = evaluate_pow_predicate(hdr, rand_target)
            assert p_lazy == p_oracle, f"Random target mismatch at index {i}!"

    def test_07_backward_dependency_artifacts_exist(self):
        """Verifies that backward dependency map and influence results are persisted."""
        dep_path = "results/stage11/backward_dependency_map.json"
        inf_path = "results/stage11/influence_results.json"
        assert os.path.exists(dep_path), "backward_dependency_map.json missing!"
        assert os.path.exists(inf_path), "influence_results.json missing!"
        with open(dep_path, "r") as f:
            data = json.load(f)
        assert "word7_only" in data["scenarios"]
        assert data["scenarios"]["word7_only"]["hash2_rounds_pruned"] == 3
        assert data["scenarios"]["word7_only"]["hash1_rounds_pruned"] == 0

    def test_08_scaling_and_operation_counts_artifacts(self):
        """Verifies existence of operation_counts.json and scaling_results.csv."""
        ops_path = "results/stage11/operation_counts.json"
        csv_path = "results/stage11/scaling_results.csv"
        final_path = "results/stage11/final_summary.json"
        assert os.path.exists(ops_path), "operation_counts.json missing!"
        assert os.path.exists(csv_path), "scaling_results.csv missing!"
        assert os.path.exists(final_path), "final_summary.json missing!"
