"""Tests for Stage 73 (honest, artifact-verified implementation)."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage73.stage73_formal_verification import run_stage73


def test_stage73_execution_and_invariants() -> None:
    res = run_stage73()
    assert res["stage"] == "Stage 73"
    assert res["outcome"] == "PASS"
    assert res["hypothesis_status"] == "VERIFIED"
    assert res["aggregate_summary"]["exactness_verified"] is True
    assert res['aggregate_summary']['total_reconstruction_mismatches'] == 0
    assert res['aggregate_summary']['total_digest_mismatches'] == 0
    assert res['aggregate_summary']['total_predicate_mismatches'] == 0


def test_stage73_artifacts_exist() -> None:
    root = Path(__file__).resolve().parent.parent / "research" / "stage73"
    res_path = root / "stage73_results.json"
    led_path = root / "stage73_operation_ledger.json"
    rep_path = root / "stage73_report.md"
    assert res_path.exists()
    assert led_path.exists()
    assert rep_path.exists()
    data = json.loads(res_path.read_text(encoding="utf-8"))
    assert data["stage"] == "Stage 73"
    assert data["outcome"] == "PASS"
