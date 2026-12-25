"""Tests for Stage 68 (honest, artifact-verified implementation)."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage68.stage68_dependency_graph import run_stage68


def test_stage68_execution_and_invariants() -> None:
    res = run_stage68()
    assert res["stage"] == "Stage 68"
    assert res["outcome"] == "PASS"
    assert res["hypothesis_status"] == "FALSIFIED"
    assert res["aggregate_summary"]["exactness_verified"] is True
    assert res['aggregate_summary']['total_reconstruction_mismatches'] == 0
    assert res['aggregate_summary']['total_digest_mismatches'] == 0


def test_stage68_artifacts_exist() -> None:
    root = Path(__file__).resolve().parent.parent / "research" / "stage68"
    res_path = root / "stage68_results.json"
    led_path = root / "stage68_operation_ledger.json"
    rep_path = root / "stage68_report.md"
    assert res_path.exists()
    assert led_path.exists()
    assert rep_path.exists()
    data = json.loads(res_path.read_text(encoding="utf-8"))
    assert data["stage"] == "Stage 68"
    assert data["outcome"] == "PASS"
