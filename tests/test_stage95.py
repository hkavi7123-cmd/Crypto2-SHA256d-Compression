"""Tests for Stage 95 (honest, artifact-verified implementation)."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage95.stage95_joules_per_hash import run_stage95


def test_stage95_execution_and_invariants() -> None:
    res = run_stage95()
    assert res["stage"] == "Stage 95"
    assert res["outcome"] == "INCONCLUSIVE"
    assert res["hypothesis_status"] == "HARDWARE-LIMITED"
    assert res["aggregate_summary"]["exactness_verified"] is True
    assert res['aggregate_summary']['physical_energy_measured'] is False
    assert 'NOT MEASURED' in res['physical_measurements']['joules_per_hash']


def test_stage95_artifacts_exist() -> None:
    root = Path(__file__).resolve().parent.parent / "research" / "stage95"
    res_path = root / "stage95_results.json"
    led_path = root / "stage95_operation_ledger.json"
    rep_path = root / "stage95_report.md"
    assert res_path.exists()
    assert led_path.exists()
    assert rep_path.exists()
    data = json.loads(res_path.read_text(encoding="utf-8"))
    assert data["stage"] == "Stage 95"
    assert data["outcome"] == "INCONCLUSIVE"
