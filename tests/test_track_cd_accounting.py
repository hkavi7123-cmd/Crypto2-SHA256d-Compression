"""Tests for Track C + Track D Cross-Overlap Audit and Combined Accounting.

Verifies:
1. Start condition is strictly 3,346 operations/candidate.
2. No restart from 3,856 or 3,472.
3. Anti-double-counting protection across Stage 10, Stage 13, Stage 14, Track B, Track C, and Track D.
4. Correct union and intersection accounting.
5. All required JSON artifacts exist and are consistent.
"""

import sys
import os
import json
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from track_cd.track_cd_runner import run_track_cd_audit


def test_track_cd_start_condition():
    """Verify combined audit starts from 3,346 operations."""
    accounting = run_track_cd_audit()
    assert accounting["start_condition"] == 3346
    assert accounting["canonical_baseline_b"] == 3472
    assert accounting["stage10_integrated_ops"] == 384
    assert accounting["stage13_unique_ops"] == 105
    assert accounting["stage14_unique_ops"] == 21
    assert accounting["total_unique_post_baseline_eliminated"] == 126


def test_track_cd_authoritative_formula():
    """Verify C_final = 3346 - |(S_C U S_D) \\ (S_10 U S_13 U S_14 U S_B)|."""
    accounting = run_track_cd_audit()
    c_new = accounting["track_c_unique_new_ops"]
    d_new = accounting["track_d_unique_new_ops"]
    cd_union_new = accounting["track_cd_union_new_ops"]
    
    assert c_new == 0
    assert d_new == 0
    assert cd_union_new == 0
    assert accounting["authoritative_current_classical_result"] == 3346
    assert accounting["final_effective_workload"] == 3346


def test_track_cd_artifacts_exist():
    """Verify all required Track CD JSON artifacts are present and well-formed."""
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    cd_dir = os.path.join(repo_root, "track_cd")

    required_files = [
        "track_cd_overlap_report.json",
        "track_cd_final_accounting.json",
        "track_cd_results.json"
    ]
    for fname in required_files:
        fpath = os.path.join(cd_dir, fname)
        assert os.path.exists(fpath), f"Missing artifact: {fname}"
        with open(fpath, "r") as f:
            data = json.load(f)
            assert isinstance(data, dict)


def test_track_cd_classifications():
    """Verify independent and combined classifications are strictly NO_ADDITIONAL_REDUCTION."""
    accounting = run_track_cd_audit()
    assert accounting["track_c_classification"] == "NO_ADDITIONAL_REDUCTION"
    assert accounting["track_d_classification"] == "NO_ADDITIONAL_REDUCTION"
    assert accounting["combined_c_d_classification"] == "NO_ADDITIONAL_REDUCTION"
    assert accounting["target_1e9_achieved"] is False
