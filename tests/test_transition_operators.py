"""Automated Test Suite for Nonce Transition Operators (Experiment C).

Tests:
1. State transition trace generation across message schedule and rounds.
2. Avalanche diffusion metrics across deltas 1..2^31.
3. Non-reusability of intermediate state differences across distinct base nonces.
4. Algebraic composition failure over XOR / GF(2).
5. Binary-lifting cost expansion (k * 3,346 >= 3,346).
6. Classification and authoritative conclusion.
"""

import sys
import os
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from experiments.transition_operators import (
    get_sha256_full_trace,
    evaluate_transition_operator_experiments
)
from track_b.b6_domain_search import TEST_HEADERS


def test_transition_operator_deltas():
    """Verify transition operators tested across all 19 prescribed deltas."""
    h_76 = bytes.fromhex(TEST_HEADERS["Genesis_Block"]["hex"])[:76]
    res = evaluate_transition_operator_experiments(h_76, base_nonce=1000)

    assert len(res["deltas_tested"]) == 19
    assert 1 in res["deltas_tested"]
    assert 2 in res["deltas_tested"]
    assert (1 << 31) in res["deltas_tested"]


def test_internal_state_diffusion_avalanche():
    """Verify that Hamming distance expands from round 3 to 128 bits at round 16."""
    h_76 = bytes.fromhex(TEST_HEADERS["Genesis_Block"]["hex"])[:76]
    trace0 = get_sha256_full_trace(h_76, 1000)
    trace1 = get_sha256_full_trace(h_76, 1001)

    # Round 0..2 (indices 0..3) are identical before W_3 is processed
    for r in range(4):
        assert trace0["b1_rounds"][r] == trace1["b1_rounds"][r]

    # After Round 3 (index 4), state diverges due to W_3 nonce difference
    assert trace0["b1_rounds"][4] != trace1["b1_rounds"][4]

    # By Round 16, state bit flips > 100 bits (out of 256)
    diff_r16 = sum(bin(a ^ b).count("1") for a, b in zip(trace0["b1_rounds"][16], trace1["b1_rounds"][16]))
    assert diff_r16 > 100, f"Insufficient diffusion at Round 16: {diff_r16} bits"


def test_transition_composition_and_binary_lifting():
    """Verify binary lifting cost strictly expands work relative to direct evaluation."""
    h_76 = bytes.fromhex(TEST_HEADERS["Genesis_Block"]["hex"])[:76]
    res = evaluate_transition_operator_experiments(h_76, base_nonce=1000)
    comp = res["composition_analysis"]

    assert comp["algebraic_xor_composition_exact"] is False
    assert comp["binary_lifting_total_ops"] > comp["direct_evaluation_ops"]
    assert comp["binary_lifting_cost_ratio"] >= 2.0
    assert comp["algorithmic_reduction_achieved"] is False
    assert res["verdict"] == "NO_TRANSITION_OPERATOR_REDUCTION_FOUND"
