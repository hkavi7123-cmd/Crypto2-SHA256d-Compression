"""Tests for Stage 78 (honest, artifact-verified implementation)."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage78.stage78_bit_invariance import run_stage78


def test_stage78_execution_and_invariants() -> None:
    res = run_stage78()
    assert res["stage"] == "Stage 78"
    assert res["outcome"] == "PASS"
    assert res["hypothesis_status"] == "FALSIFIED"
    assert res["aggregate_summary"]["exactness_verified"] is True
    assert res['aggregate_summary']['additional_ops_saved'] == 0


def test_stage78_artifacts_exist() -> None:
    root = Path(__file__).resolve().parent.parent / "research" / "stage78"
    res_path = root / "stage78_results.json"
    led_path = root / "stage78_operation_ledger.json"
    rep_path = root / "stage78_report.md"
    assert res_path.exists()
    assert led_path.exists()
    assert rep_path.exists()
    data = json.loads(res_path.read_text(encoding="utf-8"))
    assert data["stage"] == "Stage 78"
    assert data["outcome"] == "PASS"
