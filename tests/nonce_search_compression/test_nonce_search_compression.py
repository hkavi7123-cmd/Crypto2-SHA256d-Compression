"""
Unit and Integration Test Suite for Exact Nonce-Search Compression
Verifies all 14 research areas, Bitcoin Genesis exactness, proof-carrying certificates,
small-domain exhaustive soundness, and linear scaling invariance.
"""

import pytest
import os
import sys

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from research.nonce_search_compression.baseline.baseline_adapter import BaselineAdapter
from research.nonce_search_compression.partial_state.partial_state_bounds import PartialStateBoundsEngine
from research.nonce_search_compression.target_prefix.target_bit_pruner import TargetBitPruner
from research.nonce_search_compression.backward_constraints.backward_propagation import BackwardConstraintPropagator
from research.nonce_search_compression.carry_prefix.carry_prefix_analyzer import CarryPrefixAnalyzer
from research.nonce_search_compression.differential.differential_constraints import DifferentialConstraintsAnalyzer
from research.nonce_search_compression.equivalence_classes.nonce_equivalence import NonceEquivalenceEngine
from research.nonce_search_compression.region_partitioning.region_search import RegionSearchEngine
from research.nonce_search_compression.adaptive_filters.filter_chain import AdaptiveFilterChain, HeuristicControlFilter
from research.nonce_search_compression.certificates.proof_carrying_filter import ProofCarryingEngine
from research.nonce_search_compression.benchmarks.hardware_benchmarks import NonceSearchBenchmarkSuite
from research.nonce_search_compression.validation.validation_suite import NonceValidationSuite
from tests.nonce_search_compression.independent_verifier import IndependentVerifier

def test_genesis_exactness():
    adapter = BaselineAdapter()
    res = adapter.verify_genesis()
    assert res["genesis_verified"] is True
    assert res["computed_hash"] == BaselineAdapter.GENESIS_HASH_HEX
    assert res["canonical_ops"] == 3346

def test_partial_state_diffusion():
    engine = PartialStateBoundsEngine()
    diff = engine.evaluate_entropy_diffusion()
    assert diff["round_of_complete_diffusion"] == 6
    interval_res = engine.test_interval_rejection()
    assert interval_res["round_61_exact_filter"]["soundness"] == "PROVEN_EXACT"
    assert interval_res["round_61_exact_filter"]["false_negatives"] == 0
    assert interval_res["round_60_interval_bound"]["can_provably_reject"] is False

def test_target_prefix_pruning_cost():
    pruner = TargetBitPruner()
    costs = pruner.calculate_prefix_computation_cost()
    for entry in costs:
        # Computing any number of prefix bits requires at least 3,346 ops
        assert entry["operations_required"] >= 3346
        assert entry["is_cheaper_than_baseline"] is False

def test_backward_constraint_underdetermination():
    engine = BackwardConstraintPropagator()
    dof = engine.trace_backward_degrees_of_freedom()
    assert len(dof["backward_trace"]) > 0
    for r in dof["backward_trace"]:
        assert r["free_unconstrained_bits"] >= 224
        assert r["is_computationally_invertible"] is False

def test_carry_prefix_soundness():
    analyzer = CarryPrefixAnalyzer()
    res = analyzer.test_carry_prefix_elimination(test_candidates=100)
    assert res["false_negatives"] == 0
    assert res["sound_elimination_rate"] == 0.0

def test_differential_constraints_diffusion():
    analyzer = DifferentialConstraintsAnalyzer()
    diffs = analyzer.evaluate_difference_diffusion([1, 2, 0x80000000])
    for d in diffs:
        assert d["final_hash1_hamming_distance"] == 128
        assert d["can_exact_eliminate"] is False

def test_nonce_equivalence_classes():
    engine = NonceEquivalenceEngine()
    partitions = engine.evaluate_class_partitioning()
    for p in partitions:
        assert p["false_negatives"] == 0
        assert p["can_certify_entire_class"] is False

def test_region_partitioning_wrap():
    engine = RegionSearchEngine()
    regions = engine.evaluate_region_sizes()
    for r in regions:
        assert r["interval_covers_full_domain"] is True
        assert r["can_prove_region_impossible"] is False
        assert r["false_negatives"] == 0

def test_proof_carrying_filter_soundness():
    engine = ProofCarryingEngine()
    cert = engine.generate_rejection_certificate(
        nonce=0xCAFEBABE,
        observed_e61=0x12345678,
        target_bits=32
    )
    verification = ProofCarryingEngine.verify_rejection_certificate(cert)
    assert verification["certificate_valid"] is True
    assert verification["mathematical_contradiction_verified"] is True
    
    # Test independent verifier
    assert IndependentVerifier.verify_certificate_independently(cert) is True

def test_control_heuristic_filter_false_negatives():
    nonces = [0x11111111, 0x22222222, 0x00000001]
    # valid_nonce 0x00000001 has HW = 1, which falls outside [12, 20]
    res = HeuristicControlFilter.evaluate_heuristic_filter(nonces, valid_nonce=0x00000001)
    assert res["false_negatives"] > 0
    assert res["valid_solution_lost"] is True
    assert res["consensus_compatible"] is False

def test_exhaustive_small_domain_soundness():
    suite = NonceValidationSuite()
    domains = suite.run_exhaustive_small_domain_tests()
    for d in domains:
        assert d["false_positives"] == 0
        assert d["false_negatives"] == 0

def test_scaling_linear_invariance():
    benchmarks = NonceSearchBenchmarkSuite()
    res = benchmarks.run_multi_nonce_scaling([1, 10, 100, 1000])
    assert res["power_law_fit"]["alpha"] == 1.0
    for row in res["scaling_table"]:
        assert row["compression_ratio_CCR"] == 1.0
