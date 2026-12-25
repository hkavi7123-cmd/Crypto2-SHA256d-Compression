"""Tests for Stage 97 (honest, artifact-verified implementation)."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage97.stage97_thermal_stability import run_stage97


def test_stage97_execution_and_invariants() -> None:
    res = run_stage97()
    assert res["stage"] == "Stage 97"
    assert res["outcome"] == "INCONCLUSIVE"
    assert res["hypothesis_status"] == "HARDWARE-LIMITED"
    assert res["aggregate_summary"]["exactness_verified"] is True
    assert res['aggregate_summary']['total_digest_mismatches'] == 0
    assert res['aggregate_summary']['temperature_measured'] is False


def test_stage97_artifacts_exist() -> None:
    root = Path(__file__).resolve().parent.parent / "research" / "stage97"
    res_path = root / "stage97_results.json"
    led_path = root / "stage97_operation_ledger.json"
    rep_path = root / "stage97_report.md"
    assert res_path.exists()
    assert led_path.exists()
    assert rep_path.exists()
    data = json.loads(res_path.read_text(encoding="utf-8"))
    assert data["stage"] == "Stage 97"
    assert data["outcome"] == "INCONCLUSIVE"
