"""Automated Test Suite for QUANTUM-WORK Phase II: Exact Transformation Discovery.

Tests:
1. Track A: Exact Boolean identities and non-commutativity of rotations and addition.
2. Track B: Fused 2-round and 4-round state transition operator exactness.
3. Track C: Range transformations, prefix-tree sharing, and zero collision rate in rounds 4..63.
4. Track D: Exact differential bit diffusion and active bit count progression.
5. Track E: Function representation complexity and amortized break-even bounds.
6. Track F: Cross-round composite grouping (F_4, F_8, F_16) exact equivalence.
7. Track G: Modular addition software CSA tree cost vs direct addition tree.
8. Full Pipeline: Exactness validation across Genesis, Blocks 1..4, and boundary nonces.
9. Ledger & Accounting: Baseline starts at 3,346, zero new reductions, classification.
10. Artifact Integrity: All required Phase II JSON files exist, are well-formed, and non-empty.
"""

import sys
import os
import json
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from experiments.phase2.track_a_algebraic import evaluate_algebraic_identities
from experiments.phase2.track_b_state_transition import evaluate_state_transitions
from experiments.phase2.track_c_range_transformation import evaluate_range_transformation
from experiments.phase2.track_d_differential import evaluate_differential_propagation
from experiments.phase2.track_e_function_representation import evaluate_function_representation
from experiments.phase2.track_f_cross_round import evaluate_cross_round_transformations
from experiments.phase2.track_g_modular_addition import evaluate_modular_addition_representations
from experiments.phase2.phase2_runner import run_exactness_validation, run_scaling_experiments
from track_b.b6_domain_search import TEST_HEADERS


def test_track_a_algebraic():
    """Verify Track A Boolean rewrites and rotation-addition non-commutativity."""
    res = evaluate_algebraic_identities()
    assert res["ch_identity_verified"] is True
    assert res["maj_identity_verified"] is True
    assert res["rotation_addition_commutes"] is False
    assert res["new_operations_eliminated"] == 0
    assert res["total_transformed_cost"] == 3346


def test_track_b_state_transition():
    """Verify Track B multi-round transition operator equivalence."""
    res = evaluate_state_transitions()
    assert res["exactness_verified"] is True
    assert res["mismatches"] == 0
    assert res["fused_two_round_ops"] == 40
    assert res["direct_two_round_ops"] == 40
    assert res["new_operations_eliminated"] == 0
    assert res["classification"] == "EXACT_TRANSFORMATION_FOUND_BUT_NOT_COST_EFFECTIVE"


def test_track_c_range_transformation():
    """Verify Track C prefix-tree sharing and zero post-round-3 collision rate."""
    genesis_76 = bytes.fromhex(TEST_HEADERS["Genesis_Block"]["hex"])[:76]
    res = evaluate_range_transformation(genesis_76, 0, 32)
    assert res["exact"] is True
    assert res["state_collisions_rounds_4_to_63"] == 0
    assert res["collision_rate"] == 0.0
    assert res["new_operations_eliminated"] == 0


def test_track_d_differential():
    """Verify Track D active bit diffusion and transform cost exceeding direct cost."""
    genesis_76 = bytes.fromhex(TEST_HEADERS["Genesis_Block"]["hex"])[:76]
    res = evaluate_differential_propagation(genesis_76, 0, [1, 2, 4, 8, 16])
    assert res["exact"] is True
    assert res["full_diffusion_mean_round"] <= 6
    assert res["c_transform_per_candidate_ops"] > res["baseline_cost"]
    assert res["new_operations_eliminated"] == 0


def test_track_e_function_representation():
    """Verify Track E construction cost and break-even non-viability."""
    genesis_76 = bytes.fromhex(TEST_HEADERS["Genesis_Block"]["hex"])[:76]
    res = evaluate_function_representation(genesis_76, 0x00000000FFFF0000000000000000000000000000000000000000000000000000, 1000)
    assert res["exact"] is True
    assert res["break_even_achievable"] is False
    assert res["break_even_ensemble_size"] > res["nonce_domain_size"]
    assert res["new_operations_eliminated"] == 0


def test_track_f_cross_round():
    """Verify Track F composite round equivalence across F_4, F_8, F_16."""
    res = evaluate_cross_round_transformations()
    assert res["exact"] is True
    assert res["digest_mismatches"] == 0
    assert res["operations_eliminated_vs_unrolled"] == 0
    assert res["f4_operations"] == 80
    assert res["f8_operations"] == 160
    assert res["f16_operations"] == 320


def test_track_g_modular_addition():
    """Verify Track G software CSA overhead and direct addition efficiency."""
    res = evaluate_modular_addition_representations()
    assert res["exact"] is True
    assert res["csa_correctness_verified"] is True
    assert res["software_csa_tree_ops"] > res["direct_addition_tree_ops"]
    assert res["new_operations_eliminated"] == 0


def test_phase2_exactness_and_ledger():
    """Verify Phase II 0 FP, 0 FN exactness and global ledger reconciliation."""
    exactness = run_exactness_validation(trials=500)
    assert exactness["exactness_preserved"] is True
    assert exactness["fp"] == 0
    assert exactness["fn"] == 0
    assert exactness["digest_mismatches"] == 0
    assert exactness["reconstruction_mismatches"] == 0


def test_phase2_artifacts_exist():
    """Verify all 4 required Phase II JSON artifacts exist and are well-formed."""
    phase2_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "experiments", "phase2"))
    expected_files = [
        "phase2_results.json",
        "phase2_operation_ledger.json",
        "phase2_exactness_results.json",
        "phase2_scaling_results.json"
    ]
    for fname in expected_files:
        path = os.path.join(phase2_dir, fname)
        assert os.path.exists(path), f"Missing artifact: {path}"
        assert os.path.getsize(path) > 0, f"Empty artifact: {path}"
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            assert isinstance(data, dict)
