"""Tests for Stage 70 (honest, artifact-verified implementation)."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage70.stage70_boolean_circuit import run_stage70


def test_stage70_execution_and_invariants() -> None:
    res = run_stage70()
    assert res["stage"] == "Stage 70"
    assert res["outcome"] == "PASS"
    assert res["hypothesis_status"] == "VERIFIED IMPROVEMENT"
    assert res["aggregate_summary"]["exactness_verified"] is True
    assert res['truth_table_mismatches'] == 0
    assert res['random_32bit_mismatches'] == 0
    assert res['aggregate_summary']['stage70_candidate_ops_primitive'] == 3987
    assert res['aggregate_summary']['additional_ops_saved_over_stage64'] == 246
    assert res['aggregate_summary']['total_digest_mismatches'] == 0


def test_stage70_artifacts_exist() -> None:
    root = Path(__file__).resolve().parent.parent / "research" / "stage70"
    res_path = root / "stage70_results.json"
    led_path = root / "stage70_operation_ledger.json"
    rep_path = root / "stage70_report.md"
    assert res_path.exists()
    assert led_path.exists()
    assert rep_path.exists()
    data = json.loads(res_path.read_text(encoding="utf-8"))
    assert data["stage"] == "Stage 70"
    assert data["outcome"] == "PASS"
