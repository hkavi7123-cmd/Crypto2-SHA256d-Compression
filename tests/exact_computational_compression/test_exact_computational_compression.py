"""
Comprehensive Unit and Integration Test Suite for Stage:
Exact Computational Compression of Bitcoin PoW.
Covers Experiments A, B, C, D, complete 16-item accounting ledger, consensus exactness, and regression.
"""

import pytest
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from research.exact_computational_compression.common import (
    REAL_HEADERS_HEX,
    CANONICAL_BASELINE_OPS_PER_CANDIDATE,
    PREVIOUS_ARCHITECTURAL_SPEEDUP,
    sha256d,
    bits_to_target,
    CompleteAccountingLedger
)
from research.exact_computational_compression.experiment_a_shared_dag import run_experiment_a
from research.exact_computational_compression.experiment_b_functional_memoization import run_experiment_b
from research.exact_computational_compression.experiment_c_time_memory_tradeoff import run_experiment_c
from research.exact_computational_compression.experiment_d_sublinear_scaling import run_experiment_d
from research.exact_computational_compression.run_all_experiments import run_consensus_validation

def test_canonical_baseline_and_constants():
    """Verify canonical baseline is strictly preserved at 3,346 operations."""
    assert CANONICAL_BASELINE_OPS_PER_CANDIDATE == 3346
    assert PREVIOUS_ARCHITECTURAL_SPEEDUP == 68.0

def test_consensus_real_headers():
    """Verify bitwise exactness on real Bitcoin block headers."""
    genesis_hex = REAL_HEADERS_HEX[0]
    genesis_h = sha256d(bytes.fromhex(genesis_hex))
    assert genesis_h[::-1].hex() == "000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f"

def test_complete_accounting_ledger_16_items():
    """Verify that CompleteAccountingLedger tracks all 16 cost categories."""
    ledger = CompleteAccountingLedger("TEST_LEDGER")
    ledger.preprocessing_ops = 10
    ledger.precomputation_ops = 20
    ledger.table_construction_ops = 30
    ledger.memory_generation_ops = 40
    ledger.candidate_transformation_ops = 50
    ledger.search_control_ops = 60
    ledger.decoding_ops = 70
    ledger.lookup_ops = 80
    ledger.collision_resolution_ops = 90
    ledger.verification_ops = 100
    ledger.final_sha256d_ops = 110
    ledger.amortization_ops = 120
    ledger.hidden_iteration_ops = 130
    ledger.failed_branches_ops = 140
    ledger.discarded_candidates_ops = 150
    ledger.memory_dependent_ops = 160
    
    expected_sum = sum(range(10, 170, 10)) # 10 + 20 + ... + 160 = 1360
    assert ledger.total_cost == expected_sum
    assert ledger.total_cost == 1360

def test_experiment_a_shared_dag():
    """Verify Experiment A Shared DAG accounting and SCF = 1.0000x."""
    res = run_experiment_a(batch_sizes=[1, 16, 256])
    assert res["status"] == "COMPLETED"
    assert res["asymptotic_scf"] == 1.0
    assert res["new_dag_sharing_ops"] == 0

def test_experiment_b_functional_memoization():
    """Verify Experiment B functional memoization unique state count and 0% hit rate."""
    res = run_experiment_b(num_candidates=500)
    assert res["status"] == "COMPLETED"
    assert res["unique_states_round_4"] == 500
    assert res["unique_states_hash1_output"] == 500
    assert res["cache_hit_rate"] == 0.0
    assert res["scf_logical"] < 1.0 # Net slowdown due to cache overhead

def test_experiment_c_time_memory_tradeoff():
    """Verify Experiment C TMTO analysis shows precomputation is unprofitable for PoW."""
    res = run_experiment_c()
    assert res["status"] == "COMPLETED"
    assert res["tmto_profitable_for_pow"] is False
    for arc in res["architectures"]:
        assert arc["scf"] <= 1.0

def test_experiment_d_sublinear_scaling():
    """Verify Experiment D power-law alpha fit is strictly linear (alpha = 1.000000)."""
    res = run_experiment_d(batch_sizes=[16, 64, 256, 1024])
    assert res["status"] == "COMPLETED"
    assert abs(res["fitted_power_law_alpha"] - 1.0) < 1e-5
    assert res["is_sublinear"] is False

def test_consensus_validation_quick():
    """Verify consensus validation on 1,000 nonces (quick unit test)."""
    res = run_consensus_validation(num_random_nonces=1000, seed=42)
    assert res["validation_passed"] is True
    assert res["mismatches"] == 0
    assert res["false_positives"] == 0
    assert res["false_negatives"] == 0
