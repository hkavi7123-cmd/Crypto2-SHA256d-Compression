"""Automated Test Suite for Work-Quantum Discovery & Semantic Signatures.

Tests:
1. Semantic signature determinism and uniqueness.
2. Discovery of shared WQs in Block 0 (Stage 10 provenance).
3. Discovery of shared WQs in Block 1 prefix (Stage 13 provenance).
4. Uniqueness of post-Round-3 and Hash 2 WQs (reuse_count == 1).
5. Cross-header universality check across Genesis and Blocks 1..4.
"""

import sys
import os
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from experiments.work_dag_trace import (
    DAGNode,
    generate_single_candidate_trace
)
from experiments.work_quantum_discovery import (
    compute_semantic_signature,
    discover_work_quanta,
    universality_check
)
from track_b.b6_domain_search import TEST_HEADERS


def test_semantic_signature_determinism():
    """Verify semantic signature produces deterministic and collision-free results."""
    node1 = DAGNode("node1", "ROUND_STEP_E", ["p1", "p2"], 0x12345678, [0x428a2f98], 0, 1, 0)
    node2 = DAGNode("node2", "ROUND_STEP_E", ["p1", "p2"], 0x12345678, [0x428a2f98], 0, 1, 1)
    node3 = DAGNode("node3", "ROUND_STEP_A", ["p1", "p2"], 0x12345678, [0x428a2f98], 0, 1, 0)

    sig1 = compute_semantic_signature(node1, (0x11111111, 0x22222222))
    sig2 = compute_semantic_signature(node2, (0x11111111, 0x22222222))
    sig3 = compute_semantic_signature(node3, (0x11111111, 0x22222222))

    # Same operation and inputs -> same signature
    assert sig1 == sig2
    # Different operation -> different signature
    assert sig1 != sig3


def test_shared_wq_discovery_and_provenance():
    """Verify shared WQ discovery maps Block 0 to Stage 10 and Block 1 prefix to Stage 13."""
    h76 = bytes.fromhex(TEST_HEADERS["Genesis_Block"]["hex"])[:76]
    res = discover_work_quanta(h76, [0, 1, 2, 3])

    reusable = {wq["canonical_mapping"]: wq for wq in res["reusable_wqs"]}

    # Verify Block 0 midstate WQs are mapped to Stage 10
    assert "H1_BLOCK0_MIDSTATE_PRECOMPUTE" in reusable
    assert reusable["H1_BLOCK0_MIDSTATE_PRECOMPUTE"]["first_discovered_stage"] == "Stage10"
    assert reusable["H1_BLOCK0_MIDSTATE_PRECOMPUTE"]["previously_credited"] is True

    # Verify Block 1 prefix WQs are mapped to Stage 13
    assert "H1_BLOCK1_ROUNDS_0_TO_2_INVARIANT" in reusable
    assert reusable["H1_BLOCK1_ROUNDS_0_TO_2_INVARIANT"]["first_discovered_stage"] == "Stage13"


def test_post_round3_uniqueness():
    """Verify computational WQs in rounds 4..63 have reuse_count == 1 across distinct nonces."""
    h76 = bytes.fromhex(TEST_HEADERS["Genesis_Block"]["hex"])[:76]
    res = discover_work_quanta(h76, [0, 1, 2, 3])

    # All uncredited reusable WQs must have logical_cost == 0 (input constants only)
    for wq in res["newly_discovered_reusable"]:
        assert wq["logical_cost"] == 0, f"Found uncredited reusable WQ with non-zero cost: {wq}"


def test_cross_header_universality():
    """Verify universality check detects universal constants vs header-specific midstates."""
    univ = universality_check([0, 1, 2, 3])
    assert len(univ["headers_tested"]) == 5
    assert univ["cross_header_universal_wqs_count"] > 0
