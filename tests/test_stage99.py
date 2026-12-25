"""Tests for Stage 99 (honest, artifact-verified implementation)."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage99.stage99_statistical_validation import run_stage99


def test_stage99_execution_and_invariants() -> None:
    res = run_stage99()
    assert res["stage"] == "Stage 99"
    assert res["outcome"] == "PASS"
    assert res["hypothesis_status"] == "VERIFIED"
    assert res["aggregate_summary"]["exactness_verified"] is True
    assert res['observed_errors'] == 0
    assert res['sample_size_n'] == 12288
    assert 0 < res['clopper_pearson_upper_error_bound_95'] < 0.001


def test_stage99_artifacts_exist() -> None:
    root = Path(__file__).resolve().parent.parent / "research" / "stage99"
    res_path = root / "stage99_results.json"
    led_path = root / "stage99_operation_ledger.json"
    rep_path = root / "stage99_report.md"
    assert res_path.exists()
    assert led_path.exists()
    assert rep_path.exists()
    data = json.loads(res_path.read_text(encoding="utf-8"))
    assert data["stage"] == "Stage 99"
    assert data["outcome"] == "PASS"
