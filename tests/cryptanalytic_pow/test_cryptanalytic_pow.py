"""
Comprehensive Unit and Integration Test Suite for Stage:
Cryptanalytic Structure -> Exact PoW Search Reduction.
Covers Experiments A through L, consensus exactness, work accounting, and regression.
"""

import pytest
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from research.cryptanalytic_pow.common import (
    REAL_HEADERS_HEX,
    CANONICAL_BASELINE_OPS_PER_CANDIDATE,
    PREVIOUS_ARCHITECTURAL_SPEEDUP,
    sha256d,
    bits_to_target,
    diff_xor,
    diff_add,
    WorkAccountingLedger
)
from research.cryptanalytic_pow.experiment_a_diff_path import run_experiment_a
from research.cryptanalytic_pow.experiment_b_additive_diff import run_experiment_b
from research.cryptanalytic_pow.experiment_c_local_collision import run_experiment_c
from research.cryptanalytic_pow.experiment_d_message_modification import run_experiment_d
from research.cryptanalytic_pow.experiment_e_target_differential import run_experiment_e
from research.cryptanalytic_pow.experiment_f_candidate_skipping import run_experiment_f
from research.cryptanalytic_pow.experiment_g_equivalence_classes import run_experiment_g
from research.cryptanalytic_pow.experiment_h_full_survival import run_experiment_h
from research.cryptanalytic_pow.experiment_i_pool_search import run_experiment_i
from research.cryptanalytic_pow.experiment_j_diff_schedule import run_experiment_j
from research.cryptanalytic_pow.experiment_k_second_hash import run_experiment_k
from research.cryptanalytic_pow.experiment_l_null_control import run_experiment_l
from research.cryptanalytic_pow.run_all_experiments import run_consensus_validation

def test_canonical_baseline_and_constants():
    """Verify canonical baseline is strictly preserved at 3,346 operations."""
    assert CANONICAL_BASELINE_OPS_PER_CANDIDATE == 3346
    assert PREVIOUS_ARCHITECTURAL_SPEEDUP == 68.0
    assert diff_xor(0x12345678, 0x12345678) == 0
    assert diff_add(10, 15) == 5

def test_consensus_real_headers():
    """Verify bitwise exactness on real Bitcoin block headers."""
    genesis_hex = REAL_HEADERS_HEX[0]
    genesis_h = sha256d(bytes.fromhex(genesis_hex))
    assert genesis_h[::-1].hex() == "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"

def test_experiment_a_diff_path():
    """Verify Experiment A path probability decay across round ladder."""
    res = run_experiment_a(num_trials=100)
    assert res["status"] == "COMPLETED"
    assert res["category"] == "CATEGORY_B_REDUCED_ROUND_ONLY"
    assert res["max_surviving_step_count"] == 20
    assert res["full_sha256d_transfer_possible"] is False

def test_experiment_b_additive_diff():
    """Verify Experiment B additive difference entropy dispersion."""
    res = run_experiment_b(num_pairs=100, target_bits=6)
    assert res["status"] == "COMPLETED"
    assert res["exact_additive_elimination_possible"] is False
    # At round 16, unique diffs should approach num_pairs
    for r in res["additive_results"]:
        assert r["unique_round_16_diff_count"] >= 80

def test_experiment_c_local_collision():
    """Verify Experiment C local collision inversion failure and cost."""
    res = run_experiment_c(domain_size=1000)
    assert res["status"] == "COMPLETED"
    assert res["local_collision_invertible"] is False
    assert res["scf_logical"] < 1.0

def test_experiment_d_message_modification():
    """Verify Experiment D degrees of freedom deficit in Bitcoin Block 1."""
    res = run_experiment_d(num_candidates=500, target_bits=6)
    assert res["status"] == "COMPLETED"
    assert res["available_degrees_of_freedom_bits"] == 32
    assert res["message_modification_deficit_bits"] == 480
    assert res["basic_message_modification_applicable"] is False

def test_experiment_e_target_differential():
    """Verify Experiment E lack of exact target-differential implication."""
    res = run_experiment_e(num_candidates=1000, target_bits=6)
    assert res["status"] == "COMPLETED"
    assert res["exact_target_differential_found"] is False

def test_experiment_f_candidate_skipping():
    """Verify Experiment F candidate skipping sound filter has SCF <= 1.0."""
    res = run_experiment_f(domain_size=1000, target_bits=6)
    assert res["status"] == "COMPLETED"
    assert res["exact_filter"]["false_negatives"] == 0
    assert res["exact_filter"]["scf_logical"] < 1.0

def test_experiment_g_equivalence_classes():
    """Verify Experiment G non-trivial equivalence relation search yields discordance."""
    res = run_experiment_g(domain_size=500, target_bits=6)
    assert res["status"] == "COMPLETED"
    assert res["non_trivial_equivalence_relation_found"] is False
    assert res["minimal_exact_class_size"] == 1

def test_experiment_h_full_survival():
    """Verify Experiment H full survival gate verdict is FAILED - REDUCED-ROUND ONLY."""
    res = run_experiment_h(num_trials=50)
    assert res["status"] == "COMPLETED"
    assert res["gate_verdict"] == "FAILED - REDUCED-ROUND ONLY"
    assert res["full_pow_survival"] is False

def test_experiment_i_pool_search():
    """Verify Experiment I pool search work ratio alpha >= 1.0."""
    res = run_experiment_i(pool_sizes=[16, 64])
    assert res["status"] == "COMPLETED"
    assert res["asymptotic_alpha"] >= 1.0
    assert res["algorithmic_gain"] is False

def test_experiment_j_diff_schedule():
    """Verify Experiment J differential schedule overhead ratio > 1.0."""
    res = run_experiment_j(num_pairs=50)
    assert res["status"] == "COMPLETED"
    assert res["mismatches"] == 0
    assert res["differential_overhead_ratio"] > 1.0

def test_experiment_k_second_hash():
    """Verify Experiment K second hash barrier destroys differential by round 12."""
    res = run_experiment_k(num_trials=50)
    assert res["status"] == "COMPLETED"
    assert res["second_hash_barrier_confirmed"] is True

def test_experiment_l_null_control():
    """Verify Experiment L statistical indistinguishability from random oracle."""
    res = run_experiment_l(num_pairs=500, target_bits=6)
    assert res["status"] == "COMPLETED"
    assert res["statistically_indistinguishable_from_random_oracle"] is True

def test_consensus_validation_quick():
    """Verify consensus validation on 1,000 nonces (quick unit test)."""
    res = run_consensus_validation(num_random_nonces=1000, seed=42)
    assert res["validation_passed"] is True
    assert res["mismatches"] == 0
    assert res["false_positives"] == 0
    assert res["false_negatives"] == 0
