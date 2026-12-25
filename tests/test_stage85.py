"""Tests for Stage 85 (honest, artifact-verified implementation)."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage85.stage85_ilp_bound import run_stage85


def test_stage85_execution_and_invariants() -> None:
    res = run_stage85()
    assert res["stage"] == "Stage 85"
    assert res["outcome"] == "PASS"
    assert res["hypothesis_status"] == "VERIFIED NO-GAIN"
    assert res["aggregate_summary"]["exactness_verified"] is True
    assert res['ilp_critical_path_model']['serial_depth_64_rounds_unit_ops'] > 0


def test_stage85_artifacts_exist() -> None:
    root = Path(__file__).resolve().parent.parent / "research" / "stage85"
    res_path = root / "stage85_results.json"
    led_path = root / "stage85_operation_ledger.json"
    rep_path = root / "stage85_report.md"
    assert res_path.exists()
    assert led_path.exists()
    assert rep_path.exists()
    data = json.loads(res_path.read_text(encoding="utf-8"))
    assert data["stage"] == "Stage 85"
    assert data["outcome"] == "PASS"
