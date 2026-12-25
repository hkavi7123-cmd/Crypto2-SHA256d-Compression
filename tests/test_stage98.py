"""Tests for Stage 98 (honest, artifact-verified implementation)."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage98.stage98_cleanroom_3way import run_stage98


def test_stage98_execution_and_invariants() -> None:
    res = run_stage98()
    assert res["stage"] == "Stage 98"
    assert res["outcome"] == "PASS"
    assert res["hypothesis_status"] == "VERIFIED"
    assert res["aggregate_summary"]["exactness_verified"] is True
    assert res['aggregate_summary']['total_cleanroom_mismatches'] == 0
    assert res['aggregate_summary']['total_predicate_mismatches'] == 0
    assert res['aggregate_summary']['total_fp_count'] == 0
    assert res['aggregate_summary']['total_fn_count'] == 0


def test_stage98_artifacts_exist() -> None:
    root = Path(__file__).resolve().parent.parent / "research" / "stage98"
    res_path = root / "stage98_results.json"
    led_path = root / "stage98_operation_ledger.json"
    rep_path = root / "stage98_report.md"
    assert res_path.exists()
    assert led_path.exists()
    assert rep_path.exists()
    data = json.loads(res_path.read_text(encoding="utf-8"))
    assert data["stage"] == "Stage 98"
    assert data["outcome"] == "PASS"
