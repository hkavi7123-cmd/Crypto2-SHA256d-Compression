"""Tests for Stage 77 (honest, artifact-verified implementation)."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage77.stage77_carry_bound_proof import run_stage77


def test_stage77_execution_and_invariants() -> None:
    res = run_stage77()
    assert res["stage"] == "Stage 77"
    assert res["outcome"] == "PASS"
    assert res["hypothesis_status"] == "FALSIFIED"
    assert res["aggregate_summary"]["exactness_verified"] is True
    assert res['aggregate_summary']['additional_ops_saved'] == 0


def test_stage77_artifacts_exist() -> None:
    root = Path(__file__).resolve().parent.parent / "research" / "stage77"
    res_path = root / "stage77_results.json"
    led_path = root / "stage77_operation_ledger.json"
    rep_path = root / "stage77_report.md"
    assert res_path.exists()
    assert led_path.exists()
    assert rep_path.exists()
    data = json.loads(res_path.read_text(encoding="utf-8"))
    assert data["stage"] == "Stage 77"
    assert data["outcome"] == "PASS"
