"""Stage 29 Test Suite: Exact Predicate-Centric Computational Compression.

Validates:
1. Target Geometry:
   - Prefix extraction and lexicographical boundary evaluation
   - Exactness: zero false positives (FP = 0) and zero false negatives (FN = 0)
2. Backward Predicate Frontier:
   - Output-word dependency mapping (D_7 at round 60, D_6 at round 61)
   - Full backward dependency chain of e_61
   - Pruning accounting: 88 logical ops saved (3088 -> 3000 ops)
3. Range / Interval Propagation:
   - Sound modular interval arithmetic, rotation, and non-linear mixing
   - Rapid explosion to full 32-bit range [0, 2^32-1]
   - Falsification of interval rejection shortcut (0.0% rejection rate)
4. Symbolic Bounds Without State Enumeration:
   - Progression across 1, 2, 4, 8, 16, 32, 64 rounds
   - Verification that cost(bound) + cost(survivors) > baseline
5. Decision Frontier & Output-Centric Mining:
   - Target comparison decision BDD has 256 nodes, 2.0 expected bit checks
   - Information asymmetry ratio 1 / 32,768 (3.05e-5)
6. Nonce-Order Optimization:
   - Invariance of algorithmic operations across sequential, Gray, bit-reversal orders
7. Exact Rejection Ladder:
   - Genesis block winning nonce
   - Exactness across all 5 targets (easy, moderate, realistic, difficult, boundary)
   - FP = 0, FN = 0, Mismatches = 0
8. Full Computational Accounting & Power-Law Fit:
   - CCF = 1.0293x
   - Power-law scaling alpha = 1.000000 (Case B: Constant-Factor Optimization)
9. Safety & Memory Compliance:
   - Host memory <= 16 GB system limit, process RAM << 500 MB
"""

import sys
import os
import struct
import pytest

sys.path.insert(0, os.path.abspath("."))

from research.stage12_fpga.oracle.fpga_oracle import sha256d_oracle
from research.stage28_nexus.core.sha256_exact import precompute_chunk0_midstate
from research.stage29_predicate_compression.target_geometry.target_geometry_engine import TargetGeometryEngine
from research.stage29_predicate_compression.backward_frontier.backward_frontier_engine import BackwardFrontierEngine
from research.stage29_predicate_compression.interval_bounds.interval_engine import IntervalEngine, Interval32
from research.stage29_predicate_compression.symbolic_bounds.symbolic_bounds_engine import SymbolicBoundsEngine
from research.stage29_predicate_compression.decision_frontier.decision_frontier_engine import DecisionFrontierEngine
from research.stage29_predicate_compression.nonce_order.nonce_order_engine import NonceOrderEngine
from research.stage29_predicate_compression.survivor_scaling.exact_ladder_engine import ExactLadderEngine
from research.stage29_predicate_compression.benchmarks.computational_accounting import ComputationalAccounting
from research.stage29_predicate_compression.benchmarks.progressive_safety import ProgressiveSafety

GENESIS_HEX = (
    "010000000000000000000000000000000000000000000000000000000000000000000000"
    "3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49"
    "ffff001d1dac2b7c"
)
GENESIS_RAW = bytes.fromhex(GENESIS_HEX)
GENESIS_H76 = GENESIS_RAW[:76]
GENESIS_NONCE = int.from_bytes(GENESIS_RAW[76:80], "little")


def test_target_geometry_prefix_extraction():
    """Unit test: Target geometry prefix extraction and decision logic."""
    target_diff1 = ExactLadderEngine.TARGETS["Target_3_Realistic_Diff1"]
    
    # Digest strictly above target
    high_digest = (0xFF << (256 - 8)).to_bytes(32, "little")
    dec, _ = TargetGeometryEngine.evaluate_prefix_decision(high_digest, target_diff1, k=8)
    assert dec == "CERTAIN_REJECT"

    # Digest strictly below target (at k=64, target has 0xFFFF while low_digest has 0)
    low_digest = (0x01).to_bytes(32, "little")
    dec, _ = TargetGeometryEngine.evaluate_prefix_decision(low_digest, target_diff1, k=64)
    assert dec == "CERTAIN_ACCEPT"


def test_backward_frontier_dependencies():
    """Unit test: Output word dependencies and round 60 pruning accounting."""
    deps = BackwardFrontierEngine.get_output_word_dependencies()
    assert len(deps) == 5
    assert deps[0]["earliest_round_available"] == 60
    assert deps[0]["rounds_pruned"] == 3
    assert deps[0]["logical_ops_saved"] == 88

    acc = BackwardFrontierEngine.get_pruning_accounting()
    assert acc["baseline_ops"] == 3088
    assert acc["early_reject_ops"] == 3000
    assert acc["ops_saved"] == 88
    assert acc["theoretical_ccf"] == 1.0293


def test_interval_bounds_soundness_and_explosion():
    """Unit test: Sound interval arithmetic and rapid domain explosion."""
    # Sound add
    i1 = Interval32(10, 20)
    i2 = Interval32(5, 15)
    i3 = Interval32.add(i1, i2)
    assert i3.low == 15 and i3.high == 35

    # Rotation sound expansion
    i_rot = Interval32.rotr(Interval32(0, 1), 6)
    assert i_rot.is_full()

    # Propagation explosion in SHA rounds (by round 8, all 8 state words are full)
    trace = IntervalEngine.simulate_nonce_interval_propagation(0, 10, max_rounds=10)
    final_step = trace[-1]
    assert final_step["all_state_words_full"] is True
    assert final_step["can_reject_early"] is False

    # Rejection power verdict
    verdict = IntervalEngine.evaluate_rejection_power(ExactLadderEngine.TARGETS["Target_3_Realistic_Diff1"])
    assert verdict["falsification_status"] == "FALSIFIED"
    assert verdict["candidates_rejected"] == 0


def test_symbolic_bounds_progression():
    """Unit test: Symbolic bounds term growth and baseline comparison."""
    results = SymbolicBoundsEngine.evaluate_rounds_progression()
    assert len(results) == 7
    for r in results:
        assert r["exactness"] == "PERFECT"
        assert r["is_useful"] is False # All bounds cost more than baseline
        assert r["verdict"] == "FALSIFIED"


def test_decision_frontier_analysis():
    """Unit test: Compact target comparison BDD vs internal state asymmetry."""
    target_diff1 = ExactLadderEngine.TARGETS["Target_3_Realistic_Diff1"]
    frontier = DecisionFrontierEngine.evaluate_target_comparison_frontier(target_diff1)
    assert frontier["frontier_nodes"] == 256
    assert frontier["expected_bit_evaluations"] == 2.0

    asym = DecisionFrontierEngine.evaluate_output_centric_asymmetry()
    assert asym["total_internal_state_bits"] == 32768
    assert asym["mining_decision_bits"] == 1
    assert asym["min_info_to_prove_reject"]["operations_saved_vs_baseline"] == 88


def test_nonce_order_algorithmic_invariance():
    """Unit test: Candidate ordering does not alter cryptographic operation counts."""
    order_results = NonceOrderEngine.benchmark_ordering_strategies(GENESIS_NONCE, 1024)
    assert len(order_results) == 5
    for o in order_results:
        assert o["algorithmic_ops_per_candidate"] == 3000
        assert o["ccf"] == 1.0293
        assert o["alpha"] == 1.0


def test_exact_ladder_genesis_winning_nonce():
    """Exactness test: Genesis block winning nonce exact evaluation."""
    midstate = precompute_chunk0_midstate(GENESIS_H76[:64])
    tail12 = GENESIS_H76[64:76]
    target_diff1 = ExactLadderEngine.TARGETS["Target_3_Realistic_Diff1"]

    passed, terminal, ops, meta = ExactLadderEngine.evaluate_candidate_ladder(
        midstate, tail12, GENESIS_NONCE, target_diff1
    )

    # Reference oracle
    hdr = bytearray(80)
    hdr[:76] = GENESIS_H76
    struct.pack_into("<I", hdr, 76, GENESIS_NONCE)
    ref_d = sha256d_oracle(bytes(hdr))
    ref_int = int.from_bytes(ref_d, "little")
    ref_passed = (ref_int <= target_diff1)

    assert passed == ref_passed
    assert passed is True # Genesis nonce is a valid winning block!


def test_exact_ladder_multi_target_exactness():
    """Exactness test: Evaluates ladder across all 5 targets with FP=0, FN=0."""
    suite = ExactLadderEngine.evaluate_target_suite(GENESIS_H76, GENESIS_NONCE, 200)
    assert len(suite) == 5
    for target_name, data in suite.items():
        assert data["false_positives"] == 0
        assert data["false_negatives"] == 0
        assert data["mismatches"] == 0
        assert data["exactness"] == "PERFECT"
        assert data["avg_cost_per_hash"] <= 3088.0


def test_computational_accounting_and_power_law():
    """Unit test: Operational accounting and power law fitting."""
    cost = ComputationalAccounting.calculate_workload_cost(1000000)
    assert cost["C_total"] == 3000000000
    assert cost["ccf"] == 1.0293

    # Fit scaling points
    pts = [(2**p, 3000 * (2**p)) for p in range(10, 24, 2)]
    fit = ComputationalAccounting.fit_power_law(pts)
    assert fit["alpha"] == 1.0
    assert fit["r_squared"] == 1.0
    assert "Constant-Factor Algorithmic Optimization" in fit["classification"]


def test_progressive_safety_and_memory_limit():
    """Safety test: Verifies process stays strictly under host limits (<= 16 GB)."""
    safe, msg, telemetry = ProgressiveSafety.check_system_safety()
    assert safe is True
    assert telemetry["total_system_ram_mb"] <= 16384 # 16 GB machine class
    assert telemetry["process_rss_mb"] < 500.0 # Streamlined memory footprint
