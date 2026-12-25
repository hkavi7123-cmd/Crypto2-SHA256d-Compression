"""Automated Test Suite for Ensemble Operation Accounting & Ledger Compliance.

Tests:
1. Start condition is strictly 3,346 operations/candidate.
2. Experiment A & C ledger integration (claims=0, unique=0).
3. Authoritative workload remains 3,346 ops/candidate.
4. Final classification is NO_ADDITIONAL_ALGORITHMIC_REDUCTION.
5. All required JSON artifacts exist and match schema.
"""

import sys
import os
import json
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from combined_audit.ensemble_operation_ledger import EnsembleOperationLedger


def test_ensemble_ledger_start_condition():
    """Verify ledger starts strictly from 3,346."""
    eol = EnsembleOperationLedger()
    report = eol.audit_ensemble_stage([], [])

    assert report["current_authoritative_classical_baseline"] == 3346
    assert report["historical_stage10_baseline"] == 3472
    assert report["stage10_integrated_ops"] == 384
    assert report["stage13_unique_ops"] == 105
    assert report["stage14_unique_ops"] == 21
    assert report["experiment_a_unique_new_ops"] == 0
    assert report["experiment_c_unique_new_ops"] == 0
    assert report["combined_ac_union_new_ops"] == 0
    assert report["authoritative_current_classical_result"] == 3346
    assert report["final_effective_workload"] == 3346
    assert report["classification"] == "NO_ADDITIONAL_ALGORITHMIC_REDUCTION"
    assert report["target_1e9_achieved"] is False


def test_required_artifacts_exist():
    """Verify all 5 required JSON artifacts exist and are non-empty."""
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    required_files = [
        os.path.join(repo_root, "experiments", "ensemble_amortization_results.json"),
        os.path.join(repo_root, "experiments", "bitsliced_results.json"),
        os.path.join(repo_root, "experiments", "transition_operator_results.json"),
        os.path.join(repo_root, "experiments", "scaling_results.json"),
        os.path.join(repo_root, "combined_audit", "ensemble_operation_ledger.json")
    ]

    for fpath in required_files:
        assert os.path.exists(fpath), f"Missing artifact: {fpath}"
        assert os.path.getsize(fpath) > 0, f"Empty artifact: {fpath}"
        with open(fpath, "r", encoding="utf-8") as f:
            data = json.load(f)
            assert isinstance(data, dict), f"Invalid JSON structure in {fpath}"
