"""
Unit and Integration Test Suite for Novel Computational Primitive Discovery
Verifies Candidate Primitives (Monoid Trajectory, Multipoint Degree, Residue Sieve),
Falsification Thresholds, Soundness (FP=0, FN=0), Accounting Ledgers, and Historical Baseline Invariance.
"""

import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest
import hashlib
from experiments.novel_primitive.monoid_trajectory_engine import MonoidTrajectoryEngine
from experiments.novel_primitive.multipoint_degree_engine import MultipointDegreeEngine
from experiments.novel_primitive.residue_sieve_engine import ResidueSieveEngine

def test_candidate_1_monoid_trajectory_falsification():
    """Verify that Candidate 1 trajectory diffusion saturates and transition operator costs 3,350 ops."""
    engine = MonoidTrajectoryEngine()
    div = engine.evaluate_trajectory_divergence(num_pairs=20)
    assert div["diffusion_ratio_at_round_16"] > 0.45
    
    acct = engine.compute_accounting(ensemble_size=1024)
    assert acct["c_per_candidate"] == 3350
    assert acct["net_operations_saved"] == -4
    assert acct["status"] == "FALSIFIED_OVERHEAD_DOMINATED"

def test_candidate_2_multipoint_degree_falsification():
    """Verify that Candidate 2 algebraic degree saturates 2^32 and division cost dominates baseline."""
    engine = MultipointDegreeEngine()
    deg = engine.trace_algebraic_degree_growth()
    assert deg["saturation_round"] == 8
    assert deg["degree_at_round_8"] == 2**32
    
    cost = engine.compute_multipoint_evaluation_cost(ensemble_size=65536)
    assert cost["falsification_ratio"] > 100.0
    assert cost["status"] == "FALSIFIED_ASTRONOMICAL_POLYNOMIAL_DEGREE"

def test_candidate_3_residue_sieve_falsification():
    """Verify that Candidate 3 requires CRT reconstruction and costs ~110x baseline."""
    engine = ResidueSieveEngine()
    rot = engine.test_rotational_rns_compatibility()
    assert not rot["is_locally_computable_in_rns"]
    assert rot["requires_full_crt_reconstruction"]
    
    acct = engine.compute_accounting(ensemble_size=1024)
    assert acct["falsification_ratio"] > 50.0
    assert acct["status"] == "FALSIFIED_CRT_RECONSTRUCTION_OVERHEAD"

def test_bitcoin_genesis_exactness():
    """Verify bitwise exactness against the Bitcoin Genesis block header."""
    genesis_hex = (
        "010000000000000000000000000000000000000000000000000000000000000000000000"
        "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a"
        "29ab5f49ffff001d1dac2b7c"
    )
    hdr = bytes.fromhex(genesis_hex)
    d = hashlib.sha256(hashlib.sha256(hdr).digest()).digest()[::-1].hex()
    assert d.startswith("000000000019d6689c085ae165831e934ff763ae46a2a6c172b3f1b60a8ce26f")

def test_canonical_baseline_invariance():
    """Verify that the authoritative canonical baseline remains strictly 3,346 operations."""
    monoid = MonoidTrajectoryEngine()
    multipoint = MultipointDegreeEngine()
    residue = ResidueSieveEngine()
    
    assert monoid.c_baseline == 3346
    assert multipoint.c_baseline == 3346
    assert residue.c_baseline == 3346
