"""Tests for Stage 83 (honest, artifact-verified implementation)."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage83.stage83_branch_elimination import run_stage83


def test_stage83_execution_and_invariants() -> None:
    res = run_stage83()
    assert res["stage"] == "Stage 83"
    assert res["outcome"] == "PASS"
    assert res["hypothesis_status"] == "VERIFIED NO-GAIN"
    assert res["aggregate_summary"]["exactness_verified"] is True
    assert res['mismatches'] == 0


def test_stage83_artifacts_exist() -> None:
    root = Path(__file__).resolve().parent.parent / "research" / "stage83"
    res_path = root / "stage83_results.json"
    led_path = root / "stage83_operation_ledger.json"
    rep_path = root / "stage83_report.md"
    assert res_path.exists()
    assert led_path.exists()
    assert rep_path.exists()
    data = json.loads(res_path.read_text(encoding="utf-8"))
    assert data["stage"] == "Stage 83"
    assert data["outcome"] == "PASS"
