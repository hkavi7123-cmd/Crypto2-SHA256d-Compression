"""Tests for Stage 93 (honest, artifact-verified implementation)."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage93.stage93_port_contention import run_stage93


def test_stage93_execution_and_invariants() -> None:
    res = run_stage93()
    assert res["stage"] == "Stage 93"
    assert res["outcome"] == "INCONCLUSIVE"
    assert res["hypothesis_status"] == "VERIFIED NO-GAIN"
    assert res["aggregate_summary"]["exactness_verified"] is True
    assert res['dynamic_op_mix']['stage70_boolean_min']['total'] == 3987


def test_stage93_artifacts_exist() -> None:
    root = Path(__file__).resolve().parent.parent / "research" / "stage93"
    res_path = root / "stage93_results.json"
    led_path = root / "stage93_operation_ledger.json"
    rep_path = root / "stage93_report.md"
    assert res_path.exists()
    assert led_path.exists()
    assert rep_path.exists()
    data = json.loads(res_path.read_text(encoding="utf-8"))
    assert data["stage"] == "Stage 93"
    assert data["outcome"] == "INCONCLUSIVE"
