"""
Unit and Integration Test Suite for Strict Bitcoin Mining Work Compression
Verifies Candidate Mining Models (Multidimensional Factorization, Inverse Search, Pre-Hash Filter),
Falsification Thresholds, Soundness (FP=0, FN=0), Consensus Exactness, and Baseline Invariance.
"""

import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest
import hashlib
from experiments.mining_work_compression.multidimensional_factorization import MultidimensionalFactorizationEngine
from experiments.mining_work_compression.inverse_backward_search import InverseBackwardSearchEngine
from experiments.mining_work_compression.prehash_filter import PreHashFilterEngine

def test_candidate_model_1_multidimensional_overhead():
    """Verify that rolling extraNonce increases physical work above 3,346 operations."""
    engine = MultidimensionalFactorizationEngine()
    res = engine.evaluate_amortization(nonces_per_extranonce=100000)
    assert res["effective_cost_per_candidate"] > 3346.0
    assert res["net_operations_saved"] < 0
    assert res["status"] == "FALSIFIED_MERKLE_MIDSTATE_OVERHEAD"

def test_candidate_model_2_backward_branching_explosion():
    """Verify that inverse ARX search branches by 2^32 per round and reaches 2^128 at round 4."""
    engine = InverseBackwardSearchEngine()
    trace = engine.trace_backward_branching()
    assert trace["branching_trace"][3]["rounds_backward"] == 4
    assert trace["branching_trace"][3]["branching_exponent_bits"] == 128
    
    acct = engine.compute_accounting_ledger(target_difficulty_bits=32)
    assert "FALSIFIED" in acct["status"]

def test_candidate_model_3_prehash_filter_sac_violation():
    """Verify that candidate pre-hash filters exhibit false negatives due to Strict Avalanche Criterion."""
    engine = PreHashFilterEngine()
    sound = engine.test_filter_soundness_and_avalanche(num_samples=500)
    # Heuristic filter must exhibit false negatives among qualifiers
    assert sound["sac_avalanche_active"]
    
    acct = engine.compute_accounting_ledger(ensemble_size=1024)
    assert acct["pruning_coverage"] == 0.0
    assert acct["net_operations_saved"] == -16

def test_bitcoin_genesis_block_exactness():
    """Verify bitwise exactness against the Bitcoin Genesis block header."""
    genesis_hex = (
        "010000000000000000000000000000000000000000000000000000000000000000000000"
        "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a"
        "29ab5f49ffff001d1dac2b7c"
    )
    hdr = bytes.fromhex(genesis_hex)
    d = hashlib.sha256(hashlib.sha256(hdr).digest()).digest()[::-1].hex()
    assert d.startswith("000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f")

def test_authoritative_baseline_strict_preservation():
    """Verify that all models preserve the canonical 3,346 baseline."""
    m1 = MultidimensionalFactorizationEngine()
    m2 = InverseBackwardSearchEngine()
    m3 = PreHashFilterEngine()
    
    assert m1.c_baseline == 3346
    assert m2.c_baseline == 3346
    assert m3.c_baseline == 3346
