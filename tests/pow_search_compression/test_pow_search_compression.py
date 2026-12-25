"""
Comprehensive Unit and Integration Test Suite for Stage:
Exact PoW Search Compression via Cryptanalytic Structure.
Covers Experiments A through J, consensus exactness, work accounting, and regression.
"""

import pytest
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from research.pow_search_compression.common import (
    REAL_HEADERS_HEX,
    CANONICAL_BASELINE_OPS_PER_CANDIDATE,
    PREVIOUS_ARCHITECTURAL_SPEEDUP,
    sha256d,
    bits_to_target,
    WorkAccountingLedger
)
from research.pow_search_compression.experiment_a_geometry import run_experiment_a
from research.pow_search_compression.experiment_b_prefix import run_experiment_b
from research.pow_search_compression.experiment_c_backward import run_experiment_c
from research.pow_search_compression.experiment_d_differential import run_experiment_d
from research.pow_search_compression.experiment_e_symbolic import run_experiment_e
from research.pow_search_compression.experiment_f_carry import run_experiment_f
from research.pow_search_compression.experiment_g_mitm import run_experiment_g
from research.pow_search_compression.experiment_h_inversion import run_experiment_h
from research.pow_search_compression.experiment_i_null_model import run_experiment_i
from research.pow_search_compression.experiment_j_reduced_rounds import run_experiment_j
from research.pow_search_compression.run_all_experiments import run_consensus_validation

def test_canonical_baseline_and_constants():
    """Verify canonical baseline is strictly preserved at 3,346 operations."""
    assert CANONICAL_BASELINE_OPS_PER_CANDIDATE == 3346
    assert PREVIOUS_ARCHITECTURAL_SPEEDUP == 68.0

def test_consensus_real_headers():
    """Verify bitwise exactness on real Bitcoin mainnet block headers."""
    genesis_hex = REAL_HEADERS_HEX[0]
    genesis_h = sha256d(bytes.fromhex(genesis_hex))
    assert genesis_h[::-1].hex() == "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"
    
    # Verify all 5 real headers produce 32-byte hashes without error
    for h_hex in REAL_HEADERS_HEX:
        h = sha256d(bytes.fromhex(h_hex))
        assert len(h) == 32

def test_bits_to_target_genesis():
    """Verify difficulty target conversion from compact bits."""
    # 0x1d00ffff is Genesis target
    t = bits_to_target(0x1d00ffff)
    assert t == 0x00000000FFFF0000000000000000000000000000000000000000000000000000

def test_experiment_a_geometry_quick():
    """Verify Experiment A solution-set geometry on small domain."""
    res = run_experiment_a(domain_sizes=[16, 256, 1024], target_bits=6)
    assert res["status"] == "COMPLETED"
    assert res["evidence_classification"] == "MEASURED"
    assert len(res["results_by_domain"]) == 3
    assert res["geometric_pruning_achieved"] is False

def test_experiment_b_prefix_soundness():
    """Verify Experiment B prefix pruning yields zero sound skipped candidates."""
    res = run_experiment_b(domain_size=4096, target_bits=6)
    assert res["status"] == "COMPLETED"
    assert res["exact_prefix_elimination_possible"] is False
    assert res["soundly_skipped_candidates"] == 0
    assert res["scf_logical"] == 1.0

def test_experiment_c_backward_branching():
    """Verify Experiment C backward constraint branching factor."""
    res = run_experiment_c(target_leading_zero_bits=32)
    assert res["status"] == "COMPLETED"
    assert res["backward_round_branching_bits"] == 32
    assert res["backward_search_feasible"] is False
    assert res["cost_ratio_backward_vs_forward_log2"] > 200

def test_experiment_d_differential_pairs():
    """Verify Experiment D differential pair avalanche and lack of exact invariant."""
    res = run_experiment_d(num_pairs=100, target_bits=6)
    assert res["status"] == "COMPLETED"
    assert res["exact_differential_invariant_found"] is False
    for r in res["results_by_offset"]:
        # Mean Hamming distance should be close to 128 bits
        assert 110.0 <= r["mean_hash_hamming_distance"] <= 145.0

def test_experiment_e_symbolic_recurrence():
    """Verify Experiment E symbolic recurrence cost does not reduce logical ops."""
    res = run_experiment_e(block_sizes=[16, 64])
    assert res["status"] == "COMPLETED"
    assert res["compact_recurrence_achieved"] is False
    assert res["scf_logical"] < 1.0 # Recurrence is more expensive than forward

def test_experiment_f_carry_automaton_growth():
    """Verify Experiment F modular addition carry state growth is Omega(N)."""
    res = run_experiment_f(domain_sizes=[16, 64])
    assert res["status"] == "COMPLETED"
    assert res["asymptotic_state_growth"] == "Omega(N)"
    assert res["sublinear_carry_automaton_possible"] is False

def test_experiment_g_mitm_infeasibility():
    """Verify Experiment G meet-in-the-middle structural infeasibility."""
    res = run_experiment_g()
    assert res["status"] == "COMPLETED"
    assert res["mitm_decomposition_possible"] is False
    assert res["backward_search_complexity_log2"] > 1000

def test_experiment_h_target_directed_inversion():
    """Verify Experiment H early elimination before round 61 is impossible."""
    res = run_experiment_h(num_candidates=200, constraint_depths=[8, 16])
    assert res["status"] == "COMPLETED"
    assert res["pre_round_61_elimination_possible"] is False
    for r in res["results_by_depth"]:
        assert r["exact_eliminated_candidates"] == 0

def test_experiment_i_null_model_comparison():
    """Verify Experiment I random-oracle null model comparison."""
    res = run_experiment_i(domain_size=4096, target_bits=6)
    assert res["status"] == "COMPLETED"
    assert res["statistically_indistinguishable_from_random_oracle"] is True

def test_experiment_j_reduced_round_collapse():
    """Verify Experiment J algebraic shortcut collapse at round 6."""
    res = run_experiment_j(num_samples=50)
    assert res["status"] == "COMPLETED"
    assert res["collapse_threshold_round"] == 6
    assert res["full_sha256d_shortcut_possible"] is False

def test_consensus_validation_100k_quick():
    """Verify consensus validation on 1,000 nonces (quick CI unit test)."""
    res = run_consensus_validation(num_random_nonces=1000, seed=42)
    assert res["validation_passed"] is True
    assert res["mismatches"] == 0
    assert res["false_positives"] == 0
    assert res["false_negatives"] == 0
