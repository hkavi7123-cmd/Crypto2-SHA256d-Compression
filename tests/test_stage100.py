"""Tests for Stage 100 (honest, artifact-verified implementation)."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage100.stage100_final_audit import run_stage100


def test_stage100_execution_and_invariants() -> None:
    res = run_stage100()
    assert res["stage"] == "Stage 100"
    assert res["outcome"] == "PASS"
    assert res["hypothesis_status"] == "FINAL AUDIT VERIFIED"
    assert res["aggregate_summary"]["exactness_verified"] is True
    assert res['exponential_scaling_demonstrated'] is False
    assert res['aggregate_summary']['stages_67_99_fail'] == 0
    assert res['aggregate_summary']['stages_67_99_missing'] == 0
    assert res['verified_operation_counts_primitive_model']['stage70_boolean_min_ops'] == 3987


def test_stage100_artifacts_exist() -> None:
    root = Path(__file__).resolve().parent.parent / "research" / "stage100"
    res_path = root / "stage100_results.json"
    led_path = root / "stage100_operation_ledger.json"
    rep_path = root / "stage100_report.md"
    assert res_path.exists()
    assert led_path.exists()
    assert rep_path.exists()
    data = json.loads(res_path.read_text(encoding="utf-8"))
    assert data["stage"] == "Stage 100"
    assert data["outcome"] == "PASS"
