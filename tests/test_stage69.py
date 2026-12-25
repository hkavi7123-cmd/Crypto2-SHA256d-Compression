"""Tests for Stage 69 (honest, artifact-verified implementation)."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage69.stage69_carry_algebra import run_stage69


def test_stage69_execution_and_invariants() -> None:
    res = run_stage69()
    assert res["stage"] == "Stage 69"
    assert res["outcome"] == "PASS"
    assert res["hypothesis_status"] == "FALSIFIED"
    assert res["aggregate_summary"]["exactness_verified"] is True
    assert res['total_false_grouping_classes'] > 0
    assert res['aggregate_summary']['additional_ops_saved'] == 0


def test_stage69_artifacts_exist() -> None:
    root = Path(__file__).resolve().parent.parent / "research" / "stage69"
    res_path = root / "stage69_results.json"
    led_path = root / "stage69_operation_ledger.json"
    rep_path = root / "stage69_report.md"
    assert res_path.exists()
    assert led_path.exists()
    assert rep_path.exists()
    data = json.loads(res_path.read_text(encoding="utf-8"))
    assert data["stage"] == "Stage 69"
    assert data["outcome"] == "PASS"
