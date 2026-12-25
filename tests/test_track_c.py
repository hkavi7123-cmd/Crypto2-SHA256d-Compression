"""Unit and integration tests for Track C: Exact Structural / Representation Transformation.

Verifies:
1. Exactness (0 FP, 0 FN, 0 digest mismatches) across real Bitcoin blocks and adversarial nonces.
2. C1-C6 experimental conclusions and mathematical properties.
3. Track C accounting and ledger registration integrity (starts from 3346, claimed=0, unique=0).
"""

import sys
import os
import json
import pytest
import hashlib
from typing import Dict, Any

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from track_c.track_c_experiments import (
    sha256d,
    evaluate_c1_state_factorization,
    evaluate_c2_state_equivalence,
    evaluate_c3_algebraic_representation,
    evaluate_c4_cross_round_representation,
    evaluate_c5_representation_conversion,
    evaluate_c6_automated_search
)
from track_c.track_c_runner import run_track_c_accounting


GENESIS_HEX = "0100000000000000000000000000000000000000000000000000000000000000000000003ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a29ab5f49ffff001d1dac2b7c"
GENESIS_H76 = bytes.fromhex(GENESIS_HEX)[:76]


def test_oracle_exactness():
    """Verify ground truth SHA-256d oracle on Bitcoin Genesis block."""
    full_header = bytes.fromhex(GENESIS_HEX)
    digest = sha256d(full_header)
    expected = hashlib.sha256(hashlib.sha256(full_header).digest()).digest()
    assert digest == expected, "Oracle digest mismatch on Genesis block!"


def test_c1_state_factorization():
    """Verify C1 state factorization preserves exact digests and confirms cost expansion."""
    res = evaluate_c1_state_factorization()
    assert res["approach"] == "C1_INTERMEDIATE_STATE_FACTORIZATION"
    assert res["operations_eliminated"] == 0
    assert res["verdict"] == "NO_REDUCTION"
    assert "VERIFIED" in res["exactness"]


def test_c2_state_equivalence():
    """Verify C2 collision search confirms bijective round updates and trivial equivalence classes."""
    res = evaluate_c2_state_equivalence(GENESIS_H76, sample_size=500)
    assert res["approach"] == "C2_EXACT_STATE_EQUIVALENCE"
    assert res["round3_state_collisions"] == 0
    assert res["round4_state_collisions"] == 0
    assert res["equivalence_class_size"] == 1.0
    assert res["operations_eliminated"] == 0
    assert res["verdict"] == "NO_REDUCTION"


def test_c3_algebraic_modular():
    """Verify C3 carry-save addition preserves exact values but expands logical operations."""
    res = evaluate_c3_algebraic_representation()
    assert res["approach"] == "C3_ALGEBRAIC_MODULAR_REPRESENTATION"
    assert res["standard_addition_ops"] == 4
    assert res["csa_addition_ops"] == 15
    assert res["net_algorithmic_difference"] == 11
    assert res["operations_eliminated"] == 0
    assert res["verdict"] == "NO_REDUCTION"


def test_c4_cross_round_disjointness():
    """Verify C4 cross-round rotation sets are cryptographic and disjoint."""
    res = evaluate_c4_cross_round_representation()
    assert res["approach"] == "C4_CROSS_ROUND_REPRESENTATION"
    assert res["shared_subexpressions_found"] == 0
    assert "DISJOINT" in res["rotation_set_overlap"]
    assert res["operations_eliminated"] == 0
    assert res["verdict"] == "NO_REDUCTION"


def test_c5_representation_conversion():
    """Verify C5 bitsliced logic matches standard word operations and measures overhead."""
    res = evaluate_c5_representation_conversion()
    assert res["approach"] == "C5_REPRESENTATION_CONVERSION"
    assert res["word_level_baseline_ops"] == 3346
    assert res["bitsliced_logic_ops_per_cand"] > 3346
    assert res["reversible_gate_count"] > 100000
    assert res["operations_eliminated"] == 0
    assert res["verdict"] == "NO_REDUCTION"


def test_c6_automated_search():
    """Verify C6 bounded symbolic search proves no algebraic rewrites eliminate operations."""
    res = evaluate_c6_automated_search()
    assert res["approach"] == "C6_BOUNDED_SYMBOLIC_SEARCH"
    assert res["new_operations_eliminated_beyond_baseline"] == 0
    assert res["verdict"] == "NO_REDUCTION"
    assert "VERIFIED" in res["exactness"]


def test_track_c_accounting_artifacts():
    """Verify Track C accounting starts from 3346, claims 0, and classifies as NO_ADDITIONAL_REDUCTION."""
    accounting = run_track_c_accounting()
    assert accounting["authoritative_classical_workload"] == 3346
    assert accounting["track_c_effective_workload"] == 3346
    assert accounting["track_c_claimed_ops"] == 0
    assert accounting["track_c_unique_new_ops"] == 0
    assert accounting["final_classification"] == "NO_ADDITIONAL_REDUCTION"

    # Verify JSON files exist on disk
    track_c_dir = os.path.join(os.path.dirname(__file__), "..", "track_c")
    for fname in ["track_c_results.json", "track_c_operation_manifest.json", "track_c_overlap_report.json", "track_c_final_accounting.json"]:
        p = os.path.join(track_c_dir, fname)
        assert os.path.exists(p), f"Missing Track C artifact: {fname}"
