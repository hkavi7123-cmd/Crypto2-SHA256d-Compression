"""Tests for Stage 72 (honest, artifact-verified implementation)."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage72.stage72_multi_header_reuse import run_stage72


def test_stage72_execution_and_invariants() -> None:
    res = run_stage72()
    assert res["stage"] == "Stage 72"
    assert res["outcome"] == "PASS"
    assert res["hypothesis_status"] == "FALSIFIED"
    assert res["aggregate_summary"]["exactness_verified"] is True
    assert res['total_cross_header_reuse_mismatches'] > 0
    assert res['aggregate_summary']['total_own_header_mismatches'] == 0


def test_stage72_artifacts_exist() -> None:
    root = Path(__file__).resolve().parent.parent / "research" / "stage72"
    res_path = root / "stage72_results.json"
    led_path = root / "stage72_operation_ledger.json"
    rep_path = root / "stage72_report.md"
    assert res_path.exists()
    assert led_path.exists()
    assert rep_path.exists()
    data = json.loads(res_path.read_text(encoding="utf-8"))
    assert data["stage"] == "Stage 72"
    assert data["outcome"] == "PASS"
