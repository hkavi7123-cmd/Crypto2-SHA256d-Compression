"""
Unit and Integration Test Suite for Exact State-Space Computational Compression
Verifies:
  - Genesis block exactness and oracle consistency
  - Residual-function equivalence collapse across the round ladder
  - Transition algebra non-homomorphism (T_a o T_b != T_{a+b})
  - Compositional degree doubling (d = 2^k)
  - Tensor bond dimension and DFA state explosion
  - Categorization of complexity barriers (PROVEN, EXPERIMENTALLY SUPPORTED)
  - Phase transition ladder across 1..64 rounds
"""

import pytest
import os
import sys

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from research.state_space_compression.residual_functions.residual_engine import (
    ResidualFunctionAnalyzer, ReducedRoundSHA256
)
from research.state_space_compression.transition_algebra.transition_engine import TransitionAlgebraEngine
from research.state_space_compression.quotient_states.quotient_engine import QuotientStateEngine
from research.state_space_compression.compositional_transformers.composition_engine import CompositionalTransformerEngine
from research.state_space_compression.tensor_models.tensor_engine import TensorModelEngine
from research.state_space_compression.automata.automata_engine import AutomataTransducerEngine
from research.state_space_compression.barriers.barrier_engine import BarrierEngine
from research.state_space_compression.benchmarks.phase_transition_ladder import PhaseTransitionLadderEngine
from research.ram_architecture.verification.equivalence_verifier import EquivalenceVerifier

def test_genesis_exactness():
    verifier = EquivalenceVerifier()
    res = verifier.verify_genesis_block()
    assert res["matches_reference"] is True
    assert res["computed_hash"] == EquivalenceVerifier.EXPECTED_GENESIS_HASH

def test_residual_functions_phase_transition():
    engine = ResidualFunctionAnalyzer()
    ladder = engine.measure_residual_equivalence_ladder([1, 2, 4, 6], [1, 2, 4])
    # At round 1 and 2: W3 not in compression state -> N_r = 1
    r1 = next(e for e in ladder if e["rounds"] == 1)
    for m in r1["prefix_metrics"]:
        assert m["distinct_residual_functions_N_r"] == 1
    
    # At round 6: every prefix produces a distinct function signature -> N_r = 2^k
    r6 = next(e for e in ladder if e["rounds"] == 6)
    k4 = next(m for m in r6["prefix_metrics"] if m["prefix_bits_k"] == 4)
    assert k4["distinct_residual_functions_N_r"] == k4["total_prefixes_2_k"]
    assert k4["is_fully_collapsed"] is True

def test_transition_algebra_non_homomorphic():
    engine = TransitionAlgebraEngine()
    pairs = engine.evaluate_transition_composition_law([(1, 1), (1, 2)])
    for p in pairs:
        assert p["composition_holds_homomorphically"] is False
        assert p["operator_is_state_dependent"] is True
        assert p["scf"] == 1.0000

def test_quotient_state_preservation():
    engine = QuotientStateEngine()
    candidates = engine.evaluate_quotient_candidates()
    for c in candidates:
        if not c["preserves_final_pow_predicate"]:
            assert c["status"] == "REJECTED_CONSENSUS_VIOLATION"
        else:
            assert c["scf"] == 1.0000

def test_compositional_degree_doubling():
    engine = CompositionalTransformerEngine()
    compositions = engine.evaluate_multi_round_compositions()
    for c in compositions:
        assert c["algebraic_degree_d"] == 2**(c["rounds_composed_k"])
        if c["rounds_composed_k"] > 1:
            assert c["is_cheaper_than_sequential"] is False
            assert c["scf"] < 1.0

def test_tensor_bond_dimension_growth():
    engine = TensorModelEngine()
    scaling = engine.evaluate_tensor_bond_dimension_scaling()
    r6 = next(s for s in scaling if s["round"] == 6)
    assert r6["bond_dimension_chi"] == 256
    assert r6["is_low_rank_approximable"] is False

def test_automata_myhill_nerode_explosion():
    engine = AutomataTransducerEngine()
    growth = engine.evaluate_automaton_state_growth()
    r4 = next(g for g in growth if g["round"] == 4)
    assert r4["minimized_dfa_states"] > 1000
    r6 = next(g for g in growth if g["round"] == 6)
    assert r6["minimized_dfa_states"] == 2**32

def test_complexity_barriers_classification():
    engine = BarrierEngine()
    barriers = engine.evaluate_all_barriers()
    assert len(barriers) == 5
    for b in barriers:
        assert b["classification"] in ["PROVEN", "EXPERIMENTALLY_SUPPORTED", "STRONGLY_INDICATED", "UNRESOLVED"]

def test_phase_transition_ladder_9_points():
    engine = PhaseTransitionLadderEngine()
    res = engine.run_complete_round_ladder()
    ladder = res["round_ladder_table"]
    assert len(ladder) == 9
    assert res["phase_transition_analysis"]["phase_transition_point"] == "ROUND 6"
    
    # Rounds 6 through 64 must have strictly SCF = 1.0000
    for r in ladder:
        if r["round_count_r"] >= 6:
            assert r["state_compression_factor_scf"] == 1.0000
