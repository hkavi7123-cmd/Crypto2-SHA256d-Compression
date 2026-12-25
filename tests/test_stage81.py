"""Tests for Stage 81 (honest, artifact-verified implementation)."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage81.stage81_register_allocation import run_stage81


def test_stage81_execution_and_invariants() -> None:
    res = run_stage81()
    assert res["stage"] == "Stage 81"
    assert res["outcome"] == "PASS"
    assert res["hypothesis_status"] == "VERIFIED NO-GAIN"
    assert res["aggregate_summary"]["exactness_verified"] is True
    assert res['aggregate_summary']['endian_equivalence_verified'] is True


def test_stage81_artifacts_exist() -> None:
    root = Path(__file__).resolve().parent.parent / "research" / "stage81"
    res_path = root / "stage81_results.json"
    led_path = root / "stage81_operation_ledger.json"
    rep_path = root / "stage81_report.md"
    assert res_path.exists()
    assert led_path.exists()
    assert rep_path.exists()
    data = json.loads(res_path.read_text(encoding="utf-8"))
    assert data["stage"] == "Stage 81"
    assert data["outcome"] == "PASS"
