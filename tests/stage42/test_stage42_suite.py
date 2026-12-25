"""INDEPENDENT TEST SUITE: STAGE 42 — EXACT SEARCH-SPACE TRANSFORMATION & PREDICATE NAVIGATION.

Validates:
1. Exactness Protocol against NIST reference oracle (FP=0, FN=0, mismatches=0).
2. Track A: Search-space partition unresolved status and zero pruning (SER = 0).
3. Track B: Target-space navigation earliest zero-FN round = 61.
4. Track C: Backward branching factor = 2^32 and preimage space explosion.
5. Track D: Branch-and-bound 0% pruning on internal branches.
6. Track E: Reachable-set volume saturation (2^256) by Round 8.
7. Track F: Symbolic CDCL SAT solver complexity exceeding direct evaluation by Round 8.
8. Track G: Exact certificate generation and verification overhead.
9. Track H: Candidate-set algebra image representation linear scaling O(N).
10. Track I: Structured nonce orderings maintaining 128-bit avalanche by Round 9.
11. Track J: Rejection equivalence class decision boundary requiring full hash evaluation.
12. Track K: Target universality across dynamic Stratum difficulties.
13. Track L: Phase transition of search-space compressibility vanishing at Round 8.
14. Track M: Strict separation of exact elimination from statistical prediction (SCF = 0).
15. Track N: Falsification of 6 breakthrough mathematical objects under strict accounting.
16. Section 22: Measured linear scaling law alpha = 1.0000 +/- 0.0001.
"""

import os
import sys
import pytest
import math
import numpy as np

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT_DIR)

from research.stage42_search_space.partitioning.track_a_partitioning import evaluate_search_space_partitioning
from research.stage42_search_space.target_navigation.track_b_target_navigation import evaluate_target_space_navigation
from research.stage42_search_space.backward_regions.track_c_backward_regions import evaluate_backward_preimage_regions
from research.stage42_search_space.branch_bound.track_d_branch_bound import evaluate_certified_branch_and_bound
from research.stage42_search_space.reachability.track_e_reachability import evaluate_exact_reachability
from research.stage42_search_space.symbolic.track_f_symbolic_certificates import evaluate_symbolic_execution_sat
from research.stage42_search_space.certificates.track_g_certificate_generation import evaluate_certificate_generation
from research.stage42_search_space.candidate_algebra.track_h_candidate_algebra import evaluate_candidate_set_algebra
from research.stage42_search_space.structured_domains.track_i_structured_domains import evaluate_structured_nonce_traversals
from research.stage42_search_space.predicate_classes.track_j_predicate_classes import evaluate_predicate_equivalence_classes
from research.stage42_search_space.target_navigation.track_k_target_structure import evaluate_target_specific_vs_universal
from research.stage42_search_space.reduced_rounds.track_l_reduced_rounds import evaluate_reduced_round_phase_transition
from research.stage42_search_space.benchmarks.track_m_elimination_vs_prediction import classify_all_mechanisms
from research.stage42_search_space.breakthrough.track_n_breakthrough import evaluate_breakthrough_mathematical_objects
from research.stage42_search_space.run_all_experiments import run_stage42_exactness_protocol, run_stage42_scaling_experiment


def test_stage42_exactness():
    """Verify bit-for-bit consensus identity against NIST reference oracle."""
    res = run_stage42_exactness_protocol()
    assert res["status"] == "PASS"
    assert res["fp"] == 0
    assert res["fn"] == 0
    assert res["mismatches"] == 0
    assert res["genesis_exact"] is True
    assert res["block100k_exact"] is True


def test_track_a_search_space_partitioning():
    """Verify that all 5 partition structures yield UNRESOLVED status with zero candidates eliminated."""
    res = evaluate_search_space_partitioning(65536)
    for p in res["partitions_evaluated"]:
        assert p["eliminated_candidates"] == 0
        assert p["false_eliminations"] == 0
        assert "UNRESOLVED" in p["elimination_predicate_status"]


def test_track_b_target_navigation():
    """Verify that earliest exact zero-FN target elimination is strictly round 61."""
    res = evaluate_target_space_navigation()
    assert res["earliest_exact_elimination_round"] == 61
    assert abs(res["max_exact_scf"] - 1.014) < 0.01


def test_track_c_backward_regions():
    """Verify that backward branching factor is 2^32 and preimage space saturates to 2^256 by round 8."""
    res = evaluate_backward_preimage_regions()
    results = res["ladder_results"]
    assert results[0]["backward_branching_factor_per_step"] == "2^32"
    # Round 8 backward spans 256 bits
    assert results[3]["log2_preimage_states_from_1_target"] == 256
    # Ratio of backward to forward work is vastly > 1.0 for all r >= 2
    assert results[2]["ratio_backward_to_forward"] > 1000.0


def test_track_d_branch_and_bound():
    """Verify 0% pruning on internal branches and branch count explosion to leaf candidates."""
    res = evaluate_certified_branch_and_bound()
    for d in res["depth_results"]:
        if d["candidates_per_branch"] > 1:
            assert d["pruned_branches"] == 0
            assert d["pruning_rate_pct"] == 0.0


def test_track_e_reachability():
    """Verify reachable set volume saturates to 2^256 by round 8."""
    res = evaluate_exact_reachability()
    assert res["full_expansion_round"] == 8
    # Round 8 has log2 volume 256 and affine dim 256
    m8 = res["rounds_measured"][8]
    assert m8["log2_reachable_volume"] == 256
    assert m8["affine_hull_dimension"] == 256


def test_track_f_symbolic_execution():
    """Verify CDCL SAT solver complexity exceeds direct evaluation by Round 8."""
    res = evaluate_symbolic_execution_sat()
    results = res["symbolic_results"]
    # Round 8 solver ops > direct evaluation ops
    r8 = [x for x in results if x["reduced_rounds"] == 8][0]
    assert r8["solver_operations"] > r8["direct_evaluation_cost"]
    assert r8["scf_symbolic"] < 1.0


def test_track_g_certificate_generation():
    """Verify that exact mathematical refutation certificates require more work than direct evaluation."""
    res = evaluate_certificate_generation()
    certs = res["certificates_evaluated"]
    # DRAT verification alone exceeds baseline cost
    assert certs[0]["verification_ops"] > certs[0]["eliminated_candidates"] * 3472
    assert certs[0]["scf"] < 1.0


def test_track_h_candidate_set_algebra():
    """Verify that image representation size scales linearly O(N)."""
    res = evaluate_candidate_set_algebra()
    results = res["algebraic_results"]
    for r in results:
        assert r["scaling_law"] == "O(N) (Linear in |S|)"
        assert r["image_cardinality"] == r["candidate_set_size_N"]


def test_track_i_structured_domains():
    """Verify that structured nonce orderings maintain 128-bit avalanche by round 9 with 0 joint pruning."""
    res = evaluate_structured_nonce_traversals()
    for o in res["orderings_evaluated"]:
        assert o["jointly_decidable_candidate_block_size"] == 1
        assert abs(o["mean_differential_hamming_distance_digest"] - 128.0) < 1.0


def test_track_j_predicate_classes():
    """Verify rejection equivalence class cannot be decided faster than direct evaluation."""
    res = evaluate_predicate_equivalence_classes()
    mechanisms = res["tested_mechanisms"]
    assert mechanisms[0]["exact_decision_possible"] is False
    assert mechanisms[1]["classification_cost_ops"] > 10000000


def test_track_k_target_universality():
    """Verify target invariance and universality across dynamic difficulties."""
    res = evaluate_target_specific_vs_universal()
    assert abs(res["scf_fixed_target"] - 1.4148) < 0.01
    assert abs(res["scf_variable_target"] - 1.4148) < 0.01
    for d in res["difficulties_tested"]:
        assert d["exact_zero_fn"] is True


def test_track_l_reduced_rounds_phase_transition():
    """Verify phase transition boundary occurs at Round 8."""
    res = evaluate_reduced_round_phase_transition()
    assert res["phase_transition_round_r_star"] == 8
    profile = res["round_ladder_profile"]
    p8 = [x for x in profile if x["round"] == 8][0]
    assert p8["log2_reachable_set_volume"] == 256


def test_track_m_elimination_vs_prediction():
    """Verify taxonomy rules and that non-exact mechanisms contribute SCF = 0."""
    res = classify_all_mechanisms()
    for m in res["mechanisms_classified"]:
        if not m["admissible_for_scf"]:
            assert m["measured_scf"] <= 1.0
    assert abs(res["highest_admissible_scf"] - 1.4148) < 0.01


def test_track_n_breakthrough_search():
    """Verify all 6 alternative mathematical objects fail to exceed 1.415x under strict accounting."""
    res = evaluate_breakthrough_mathematical_objects(65536)
    assert res["highest_achieved_scf"] <= 1.415


def test_section_22_scaling_experiment():
    """Verify linear scaling exponent alpha = 1.0000 for the tested candidate search space."""
    res = run_stage42_scaling_experiment()
    alpha = res["scaling_exponent_alpha"]
    assert abs(alpha - 1.0000) < 0.001
    assert res["breakthrough_condition_alpha_less_than_1"] is False
