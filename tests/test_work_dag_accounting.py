"""Automated Test Suite for Work-DAG Operation Accounting & Ledger Integration.

Tests:
1. Authoritative baseline starts strictly at 3,346 operations/candidate.
2. Anti-double-counting: Stage 10, Stage 13, Stage 14 overlap detection.
3. Fail-closed rejection of unknown operation IDs.
4. Set-union accounting: |S_new U S_prev| - |S_prev|.
5. Verification of all required JSON artifacts on disk.
"""

import sys
import os
import json
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from combined_audit.work_dag_operation_ledger import WorkDAGOperationLedger


def test_work_dag_ledger_start_condition():
    """Verify ledger starts strictly from 3,346."""
    wdl = WorkDAGOperationLedger()
    report = wdl.audit_work_dag_claims([])

    assert report["current_authoritative_classical_baseline"] == 3346
    assert report["historical_stage10_baseline"] == 3472
    assert report["historical_provenance_ops"]["stage10_integrated_ops"] == 384
    assert report["historical_provenance_ops"]["stage13_unique_ops"] == 105
    assert report["historical_provenance_ops"]["stage14_unique_ops"] == 21
    assert report["final_accounting"]["new_unique_reduction"] == 0
    assert report["final_accounting"]["final_canonical_workload"] == 3346
    assert report["final_accounting"]["classification"] == "LINEAR_NO_MEANINGFUL_REUSE"


def test_work_dag_anti_double_counting():
    """Verify claiming an already-credited operation gives 0 new reduction."""
    wdl = WorkDAGOperationLedger()
    # Claim a known Stage 10 provenance operation
    p_op_id = list(wdl.ledger.provenance_ops.keys())[0]
    claims = [{
        "wq_id": "WQ.TEST.CLAIM",
        "canonical_op_id": p_op_id,
        "description": "Attempting to claim historical Stage 10 work"
    }]
    report = wdl.audit_work_dag_claims(claims)

    assert report["work_dag_claims_summary"]["already_credited_overlap_count"] == 1
    assert report["work_dag_claims_summary"]["newly_eliminated_count"] == 0
    assert report["final_accounting"]["final_canonical_workload"] == 3346


def test_work_dag_unknown_id_rejection():
    """Verify unknown operation IDs are rejected (fail closed)."""
    wdl = WorkDAGOperationLedger()
    claims = [{
        "wq_id": "WQ.INVALID.NODE",
        "canonical_op_id": "NON_EXISTENT_OP_ID_9999",
        "description": "Invalid operation ID"
    }]
    report = wdl.audit_work_dag_claims(claims)

    assert report["work_dag_claims_summary"]["unknown_rejected_count"] == 1
    assert report["final_accounting"]["classification"] == "INCONCLUSIVE"


def test_work_dag_artifacts_exist():
    """Verify required JSON artifacts exist and are well-formed."""
    repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    required_files = [
        os.path.join(repo_root, "experiments", "work_dag_results.json"),
        os.path.join(repo_root, "experiments", "work_quantum_results.json"),
        os.path.join(repo_root, "experiments", "scaling_results.json"),
        os.path.join(repo_root, "combined_audit", "work_dag_operation_ledger.json")
    ]
    for path in required_files:
        assert os.path.exists(path), f"Missing artifact: {path}"
        assert os.path.getsize(path) > 0, f"Empty artifact: {path}"
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
            assert isinstance(data, dict)
