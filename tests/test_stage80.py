"""Tests for Stage 80 (honest, artifact-verified implementation)."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage80.stage80_compression_floor_proof import run_stage80


def test_stage80_execution_and_invariants() -> None:
    res = run_stage80()
    assert res["stage"] == "Stage 80"
    assert res["outcome"] == "INCONCLUSIVE"
    assert res["hypothesis_status"] == "VERIFIED NO-GAIN"
    assert res["aggregate_summary"]["exactness_verified"] is True
    assert res['universal_theorem_claimed'] is False
    assert res['exponential_scaling_demonstrated'] is False
    assert res['aggregate_summary']['best_observed_ops_primitive'] == 3987


def test_stage80_artifacts_exist() -> None:
    root = Path(__file__).resolve().parent.parent / "research" / "stage80"
    res_path = root / "stage80_results.json"
    led_path = root / "stage80_operation_ledger.json"
    rep_path = root / "stage80_report.md"
    assert res_path.exists()
    assert led_path.exists()
    assert rep_path.exists()
    data = json.loads(res_path.read_text(encoding="utf-8"))
    assert data["stage"] == "Stage 80"
    assert data["outcome"] == "INCONCLUSIVE"
