"""Unit and integration tests for Track D: Alternative Exact Search / Computational Paradigms.

Verifies:
1. Separation of hardware vector throughput and pipelining from algorithmic operation count.
2. D1-D6 experimental conclusions.
3. Track D accounting and ledger registration integrity (starts from 3346, claimed=0, unique=0).
"""

import sys
import os
import json
import pytest
from typing import Dict, Any

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from track_d.track_d_experiments import (
    evaluate_d1_bitslicing_paradigm,
    evaluate_d2_parallel_search_structures,
    evaluate_d3_hardware_pipelining,
    evaluate_d4_fused_schedule_compression,
    evaluate_d5_differential_recurrence,
    evaluate_d6_transition_matrix
)
from track_d.track_d_runner import run_track_d_accounting


def test_d1_bitslicing():
    """Verify D1 shows throughput scaling with vector width but no algorithmic operation reduction."""
    res = evaluate_d1_bitslicing_paradigm()
    assert res["paradigm"] == "D1_BATCHED_BITSLICING"
    assert res["new_operations_eliminated"] == 0
    assert "HARDWARE_SPEEDUP" in res["verdict"]
    assert "W_512" in res["vector_scaling"]
    assert res["vector_scaling"]["W_512"]["hardware_parallelism_factor"] == "512x"
    assert res["vector_scaling"]["W_32"]["gate_evals_per_candidate"] > 3346
    assert res["vector_scaling"]["W_512"]["total_vector_gates"] == 249840


def test_d2_parallel_search_structures():
    """Verify D2 shared transition network eliminates 0 post-round-4 operations."""
    res = evaluate_d2_parallel_search_structures()
    assert res["paradigm"] == "D2_PARALLEL_SEARCH_STRUCTURES"
    assert res["previously_extracted_shared_ops"] == 105
    assert res["new_shared_ops_beyond_stage13"] == 0
    assert res["verdict"] == "NO_REDUCTION"


def test_d3_hardware_pipelining():
    """Verify D3 separates hardware pipeline throughput from algorithmic reduction."""
    res = evaluate_d3_hardware_pipelining()
    assert res["paradigm"] == "D3_HARDWARE_PIPELINING"
    assert res["logical_operations_eliminated"] == 0
    assert "HARDWARE_SPEEDUP" in res["verdict"]


def test_d4_fused_schedule():
    """Verify D4 fused schedule saves buffer memory without reducing operations."""
    res = evaluate_d4_fused_schedule_compression()
    assert res["paradigm"] == "D4_FUSED_SCHEDULE_COMPRESSION"
    assert res["memory_saved_bytes"] == 256
    assert res["operations_eliminated"] == 0
    assert res["verdict"] == "NO_REDUCTION"


def test_d5_differential_recurrence():
    """Verify D5 differential avalanche effect prevents state transition shortcut."""
    res = evaluate_d5_differential_recurrence()
    assert res["paradigm"] == "D5_DIFFERENTIAL_RECURRENCE"
    assert res["round3_delta_hamming_weight"] == 1
    assert res["round16_delta_hamming_weight"] == 128
    assert res["operations_eliminated"] == 0
    assert res["verdict"] == "NO_REDUCTION"


def test_d6_transition_matrix():
    """Verify D6 algebraic degree scaling confirms non-linear carry growth."""
    res = evaluate_d6_transition_matrix()
    assert res["paradigm"] == "D6_TRANSITION_MATRIX_PROPAGATION"
    assert res["linear_matrix_representation_possible"] is False
    assert res["operations_eliminated"] == 0
    assert res["verdict"] == "NO_REDUCTION"


def test_track_d_accounting_artifacts():
    """Verify Track D accounting starts from 3346, claims 0, and classifies as NO_ADDITIONAL_REDUCTION."""
    accounting = run_track_d_accounting()
    assert accounting["authoritative_classical_workload"] == 3346
    assert accounting["track_d_effective_workload"] == 3346
    assert accounting["track_d_claimed_ops"] == 0
    assert accounting["track_d_unique_new_ops"] == 0
    assert accounting["final_classification"] == "NO_ADDITIONAL_REDUCTION"

    # Verify JSON files exist on disk
    track_d_dir = os.path.join(os.path.dirname(__file__), "..", "track_d")
    for fname in ["track_d_results.json", "track_d_operation_manifest.json", "track_d_overlap_report.json", "track_d_final_accounting.json"]:
        p = os.path.join(track_d_dir, fname)
        assert os.path.exists(p), f"Missing Track D artifact: {fname}"
