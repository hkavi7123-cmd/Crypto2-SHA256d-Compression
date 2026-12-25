"""Tests for Stage 74 (honest, artifact-verified implementation)."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage74.stage74_independent_crosscheck import run_stage74


def test_stage74_execution_and_invariants() -> None:
    res = run_stage74()
    assert res["stage"] == "Stage 74"
    assert res["outcome"] == "PASS"
    assert res["hypothesis_status"] == "VERIFIED"
    assert res["aggregate_summary"]["exactness_verified"] is True
    assert res['aggregate_summary']['standard_vector_mismatches'] == 0
    assert res['aggregate_summary']['total_cleanroom_3way_mismatches'] == 0
    assert res['aggregate_summary']['total_candidate_evaluations'] == 512


def test_stage74_artifacts_exist() -> None:
    root = Path(__file__).resolve().parent.parent / "research" / "stage74"
    res_path = root / "stage74_results.json"
    led_path = root / "stage74_operation_ledger.json"
    rep_path = root / "stage74_report.md"
    assert res_path.exists()
    assert led_path.exists()
    assert rep_path.exists()
    data = json.loads(res_path.read_text(encoding="utf-8"))
    assert data["stage"] == "Stage 74"
    assert data["outcome"] == "PASS"
