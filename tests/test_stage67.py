"""Tests for Stage 67 (honest, artifact-verified implementation)."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage67.stage67_cross_header_invariants import run_stage67


def test_stage67_execution_and_invariants() -> None:
    res = run_stage67()
    assert res["stage"] == "Stage 67"
    assert res["outcome"] == "PASS"
    assert res["hypothesis_status"] == "FALSIFIED"
    assert res["aggregate_summary"]["exactness_verified"] is True
    assert res['aggregate_summary']['additional_ops_saved_beyond_stage64'] == 0
    assert res['aggregate_summary']['total_digest_mismatches'] == 0


def test_stage67_artifacts_exist() -> None:
    root = Path(__file__).resolve().parent.parent / "research" / "stage67"
    res_path = root / "stage67_results.json"
    led_path = root / "stage67_operation_ledger.json"
    rep_path = root / "stage67_report.md"
    assert res_path.exists()
    assert led_path.exists()
    assert rep_path.exists()
    data = json.loads(res_path.read_text(encoding="utf-8"))
    assert data["stage"] == "Stage 67"
    assert data["outcome"] == "PASS"
