"""Tests for Stage 75 (honest, artifact-verified implementation)."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage75.stage75_final_audit import run_stage75


def test_stage75_execution_and_invariants() -> None:
    res = run_stage75()
    assert res["stage"] == "Stage 75"
    assert res["outcome"] == "PASS"
    assert res["hypothesis_status"] == "VERIFIED"
    assert res["aggregate_summary"]["exactness_verified"] is True
    assert res['aggregate_summary']['canonical_ops_primitive'] == 4592
    assert res['aggregate_summary']['stage64_ops_primitive'] == 4233
    assert res['aggregate_summary']['stage70_ops_primitive'] == 3987


def test_stage75_artifacts_exist() -> None:
    root = Path(__file__).resolve().parent.parent / "research" / "stage75"
    res_path = root / "stage75_results.json"
    led_path = root / "stage75_operation_ledger.json"
    rep_path = root / "stage75_report.md"
    assert res_path.exists()
    assert led_path.exists()
    assert rep_path.exists()
    data = json.loads(res_path.read_text(encoding="utf-8"))
    assert data["stage"] == "Stage 75"
    assert data["outcome"] == "PASS"
