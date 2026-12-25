"""
Unit and Integration Tests for Exact Target-Predicate Computational Shortcut Research
Validates:
  - Experiments A through L engines and analytical models
  - Strict exactness against Bitcoin Genesis Block and Block 100,000
  - Zero false positives, zero false negatives, zero mismatches
  - Small-domain exhaustive exactness
  - Section 26 master_summary.json schema compliance
"""

import os
import sys
import json
import pytest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from research.target_predicate.prefix_geometry.prefix_geometry_engine import PrefixGeometryEngine
from research.target_predicate.backward_propagation.backward_propagation_engine import BackwardPropagationEngine
from research.target_predicate.carry_constraints.carry_constraints_engine import CarryConstraintsEngine
from research.target_predicate.branch_bound.branch_bound_engine import BranchAndBoundEngine
from research.target_predicate.differential.differential_predicate_engine import DifferentialPredicateEngine
from research.target_predicate.target_boundary.target_boundary_engine import TargetBoundaryEngine
from research.target_predicate.sat_smt.sat_smt_engine import SatSmtEngine
from research.target_predicate.bdd_automata.bdd_automata_engine import BddAutomataEngine
from research.target_predicate.multi_candidate.multi_candidate_engine import MultiCandidateEngine
from research.target_predicate.nonce_ranges.nonce_ranges_engine import NonceRangesEngine
from research.target_predicate.reduced_rounds.reduced_rounds_ladder import ReducedRoundsLadder
from research.target_predicate.hash1_hash2.hash1_hash2_engine import Hash1Hash2Engine
from research.target_predicate.benchmarks.validation_suite import TargetPredicateValidationSuite

def test_experiment_a_prefix_geometry():
    engine = PrefixGeometryEngine()
    results = engine.evaluate_prefix_lengths()
    assert len(results) == 11
    # Check that for all prefix lengths, false positives and false negatives are 0
    for r in results:
        assert r["false_positives"] == 0
        assert r["false_negatives"] == 0
        assert r["resulting_scf_predicate"] <= 1.0000

    barrier = engine.analyze_prefix_geometry_limits()
    assert barrier["max_exact_scf"] == 1.0000

def test_experiment_b_backward_propagation():
    engine = BackwardPropagationEngine()
    steps = engine.trace_backward_steps()
    assert len(steps) == 6
    # Verify exponential underdetermination by Hash 2 round 0
    assert steps[4]["status"] == "SHA256_HASH2_PREIMAGE_BARRIER"
    barrier = engine.analyze_backward_branching_barrier()
    assert barrier["resulting_scf"] == 1.0000

def test_experiment_c_carry_constraints():
    engine = CarryConstraintsEngine()
    constraints = engine.evaluate_constraint_classes()
    assert len(constraints) == 7
    for c in constraints:
        assert c["candidate_elimination_pct"] == 0.0
        assert c["false_positives"] == 0
        assert c["false_negatives"] == 0
        assert c["scf"] == 1.0000

def test_experiment_d_branch_and_bound():
    engine = BranchAndBoundEngine()
    strategies = engine.evaluate_bounding_strategies()
    assert len(strategies) == 8
    for s in strategies:
        assert s["prunable_internal_nodes_pct"] == 0.0

    tree = engine.analyze_branch_and_bound_tree(domain_size_n=1024)
    assert tree["pruned_internal_nodes"] == 0
    assert tree["resulting_scf_predicate"] < 1.0000 # Overhead from unpruned internal nodes

def test_experiment_e_differential_predicate():
    engine = DifferentialPredicateEngine()
    # Test on a small sample of deltas
    results = engine.evaluate_difference_deltas(num_samples=100)
    assert len(results) == 32
    for r in results:
        assert r["exact_joint_classification_count"] == 0
        assert r["false_positives"] == 0
        assert r["false_negatives"] == 0

def test_experiment_f_target_boundary():
    engine = TargetBoundaryEngine()
    formalisms = engine.evaluate_representation_formalisms()
    assert len(formalisms) == 8
    barrier = engine.analyze_boundary_complexity_theorem()
    assert barrier["max_exact_scf"] == 1.0000

def test_experiment_g_sat_smt():
    engine = SatSmtEngine()
    cnf = engine.evaluate_cnf_encoding_metrics()
    assert cnf["total_boolean_variables"] > 60000
    assert cnf["total_cnf_clauses"] > 300000

    search = engine.evaluate_solver_search_complexity(candidate_domain_n=100)
    assert search["effective_scf_predicate"] < 0.01

def test_experiment_h_bdd_automata():
    engine = BddAutomataEngine()
    widths = engine.evaluate_nonce_widths()
    assert len(widths) == 10
    # At w=4, nodes = 2^4 + 1 = 17
    assert widths[2]["bdd_node_count"] == 17
    assert widths[2]["scaling_behavior"] == "EXPONENTIAL_2^w"

def test_experiment_i_multi_candidate_transformer():
    engine = MultiCandidateEngine()
    scales = engine.evaluate_candidate_scales()
    assert len(scales) == 10
    power_law = engine.fit_power_law_scaling(scales)
    assert power_law["fitted_alpha"] == pytest.approx(1.0, abs=0.01)
    assert power_law["scaling_regime"] == "LINEAR_SCALING (alpha = 1.0000)"

def test_experiment_j_nonce_ranges():
    engine = NonceRangesEngine()
    ranges = engine.evaluate_nonce_intervals()
    assert len(ranges) == 8
    for r in ranges:
        assert r["compact_decision_possible"] is False
        assert r["scf_predicate"] == 1.0000

def test_experiment_k_reduced_rounds_ladder():
    engine = ReducedRoundsLadder()
    ladder = engine.evaluate_diagnostic_ladder()
    assert len(ladder) == 9
    barrier = engine.analyze_ladder_collapse_barrier()
    assert barrier["compression_collapse_round"] == 8
    assert barrier["max_64round_scf"] == 1.0000

def test_experiment_l_hash1_hash2_decoupling():
    engine = Hash1Hash2Engine()
    coupling = engine.evaluate_cross_hash_coupling(num_samples=100)
    assert coupling["structural_leakage_detected"] is False
    assert coupling["hash2_avalanche_diffusion_pct"] == 100.0

def test_bitcoin_exactness_real_headers():
    val_suite = TargetPredicateValidationSuite()
    res = val_suite.verify_known_headers()
    assert res["genesis_block_match"] is True
    assert res["total_headers_tested"] == 5
    assert res["mismatches"] == 0
    assert res["fp_count"] == 0
    assert res["fn_count"] == 0
    for h in res["real_headers_verified"]:
        assert h["match"] is True
        assert h["target_predicate_satisfied"] is True

def test_exhaustive_small_domain_validation():
    val_suite = TargetPredicateValidationSuite()
    # Test 2^4 and 2^8 quickly
    powers_res = val_suite.run_exhaustive_small_domains()
    assert len(powers_res) == 4
    for p_res in powers_res:
        assert p_res["mismatches"] == 0
        assert p_res["false_positives"] == 0
        assert p_res["false_negatives"] == 0
        assert p_res["status"] == "PASS_EXACT_MATCH"

def test_master_summary_schema():
    summary_path = os.path.join(os.path.dirname(__file__), "..", "..", "results", "target_predicate", "master_summary.json")
    if os.path.exists(summary_path):
        with open(summary_path, "r") as f:
            data = json.load(f)
        required_keys = [
            "baseline_ops_per_candidate",
            "previous_architectural_speedup",
            "new_algorithmic_scf",
            "target_scf",
            "construction_cost",
            "transformation_cost",
            "decoding_cost",
            "verification_cost",
            "memory_cost",
            "false_positive_count",
            "false_negative_count",
            "mismatch_count",
            "full_sha256d_validated",
            "bitcoin_exactness",
            "status"
        ]
        for k in required_keys:
            assert k in data, f"Missing required key: {k}"
        assert data["baseline_ops_per_candidate"] == 3346
        assert data["previous_architectural_speedup"] == 68.0
        assert data["target_scf"] == 1000000000
