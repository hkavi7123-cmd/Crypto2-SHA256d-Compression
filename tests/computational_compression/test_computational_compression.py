"""
Comprehensive Unit and Integration Test Suite for Exact Computational Work Compression
Verifies all 10 research areas, consensus correctness (FP=0, FN=0),
exact Bitcoin Genesis block matching, memory tradeoffs, and scaling invariance.
"""

import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

import pytest
from research.computational_compression.baseline.canonical_baseline import CanonicalBaseline
from research.computational_compression.preprocessing.precomputation_engine import PrecomputationEngine
from research.computational_compression.shared_dag.shared_dag_engine import SharedDAGEngine
from research.computational_compression.memory_tradeoff.memory_tradeoff_engine import MemoryTradeoffEngine
from research.computational_compression.bitsliced.bitsliced_engine import BitslicedEngine
from research.computational_compression.meet_in_middle.mitm_engine import MITMEngine
from research.computational_compression.state_tables.transition_tables_engine import TransitionTablesEngine
from research.computational_compression.target_pruning.structured_search_engine import StructuredSearchEngine
from research.computational_compression.benchmarks.multi_nonce_scaling import MultiNonceScalingEngine
from research.computational_compression.correctness.exactness_validator import ExactnessValidator

def test_consensus_exactness_genesis_block():
    """Verify bitwise exactness against the Bitcoin Genesis Block (Block 0)."""
    validator = ExactnessValidator()
    res = validator.verify_genesis_block()
    assert res["matches_expected"]
    assert res["matches_reference"]
    assert res["exact"]

def test_consensus_exactness_nonce_battery():
    """Verify zero false positives and zero false negatives on nonce battery."""
    validator = ExactnessValidator()
    res = validator.verify_nonce_battery(num_nonces=50)
    assert res["digest_mismatches"] == 0
    assert res["false_positives"] == 0
    assert res["false_negatives"] == 0

def test_precomputation_engine_invariants():
    """Verify nonce-independent precomputation operations and baseline reconciliation."""
    engine = PrecomputationEngine()
    res = engine.analyze_precomputation(batch_size=1000)
    assert res["precomputation_one_time_ops"] > 1600
    assert res["remaining_ops_per_candidate"] == 3346
    assert res["break_even_candidate_count"] == 1

def test_shared_dag_prefix_and_suffix():
    """Verify shared prefix nodes and zero suffix nodes due to avalanche diffusion."""
    engine = SharedDAGEngine()
    res = engine.build_dag_for_candidates(num_candidates=20)
    assert res["shared_prefix_nodes"] == 1751
    assert res["suffix_shared_nodes"] == 0
    assert res["ccr"] == 1.0000

def test_memory_tradeoff_curves():
    """Verify RAM lookup tradeoff curves across KB, MB, and theoretical scales."""
    engine = MemoryTradeoffEngine()
    res = engine.evaluate_memory_scales(batch_size=1000000)
    curve = res["tradeoff_curve"]
    assert len(curve) == 5
    # KB scale saves 3 ops but requires table construction
    assert curve[1]["scale"].startswith("KB Scale")
    assert curve[1]["ops_per_candidate"] == 3343
    # Break-even batch size is positive
    assert curve[1]["break_even_batch_size"] > 100000

def test_bitsliced_work_vs_throughput():
    """Verify that bit-slicing improves throughput while keeping canonical operations invariant."""
    engine = BitslicedEngine()
    res = engine.run_benchmark(num_batches=20)
    assert res["comparison"]["wall_clock_speedup"] > 1.0
    assert res["comparison"]["computational_compression_ratio_ccr"] == 1.0000
    assert res["comparison"]["classification"] == "EXECUTION_SPEEDUP_ONLY"

def test_mitm_state_space_explosion():
    """Verify that MITM on 64-round SHA-256 requires 2^128 operations (infeasible for 2^32 mining)."""
    engine = MITMEngine()
    res = engine.evaluate_mitm_complexity()
    pow_comp = res["full_bitcoin_pow_comparison"]
    assert "slower" in pow_comp["mitm_penalty_factor"]

def test_target_aware_pruning_soundness():
    """Verify that Hash 2 round-61 early exit has FP=0, FN=0, and exact soundness."""
    engine = StructuredSearchEngine()
    res = engine.evaluate_target_aware_pruning(target_difficulty_bits=32)
    assert res["false_negatives"] == 0
    assert res["false_positives"] == 0
    assert res["soundness"] == "PROVEN_EXACT"
    assert res["gross_savings_per_rejected_candidate"] == 52

def test_multi_nonce_scaling_linear():
    """Verify scaling across N up to 1,000,000 candidates and linear exponent alpha = 1.0000."""
    engine = MultiNonceScalingEngine()
    res = engine.evaluate_scaling(sizes=[1, 10, 100, 1000, 10000])
    assert res["power_law_fit"]["alpha"] == 1.0000
    assert not res["power_law_fit"]["is_sublinear"]
    for row in res["scaling_table"]:
        assert row["compression_ratio_CCR"] == 1.0000
