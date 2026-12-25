"""Tests for Stage 94 (honest, artifact-verified implementation)."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage94.stage94_pipeline_bound import run_stage94


def test_stage94_execution_and_invariants() -> None:
    res = run_stage94()
    assert res["stage"] == "Stage 94"
    assert res["outcome"] == "PASS"
    assert res["hypothesis_status"] == "VERIFIED NO-GAIN"
    assert res["aggregate_summary"]["exactness_verified"] is True
    assert res['roofline_metrics']['arithmetic_intensity_cached_ops_per_byte'] > 0


def test_stage94_artifacts_exist() -> None:
    root = Path(__file__).resolve().parent.parent / "research" / "stage94"
    res_path = root / "stage94_results.json"
    led_path = root / "stage94_operation_ledger.json"
    rep_path = root / "stage94_report.md"
    assert res_path.exists()
    assert led_path.exists()
    assert rep_path.exists()
    data = json.loads(res_path.read_text(encoding="utf-8"))
    assert data["stage"] == "Stage 94"
    assert data["outcome"] == "PASS"
