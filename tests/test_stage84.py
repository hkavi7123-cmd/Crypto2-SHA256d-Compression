"""Tests for Stage 84 (honest, artifact-verified implementation)."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage84.stage84_bitwise_packing import run_stage84


def test_stage84_execution_and_invariants() -> None:
    res = run_stage84()
    assert res["stage"] == "Stage 84"
    assert res["outcome"] == "PASS"
    assert res["hypothesis_status"] == "VERIFIED NO-GAIN"
    assert res["aggregate_summary"]["exactness_verified"] is True
    assert res['cpython_bytecode_counts']['ch_min_bytecodes'] > 0


def test_stage84_artifacts_exist() -> None:
    root = Path(__file__).resolve().parent.parent / "research" / "stage84"
    res_path = root / "stage84_results.json"
    led_path = root / "stage84_operation_ledger.json"
    rep_path = root / "stage84_report.md"
    assert res_path.exists()
    assert led_path.exists()
    assert rep_path.exists()
    data = json.loads(res_path.read_text(encoding="utf-8"))
    assert data["stage"] == "Stage 84"
    assert data["outcome"] == "PASS"
