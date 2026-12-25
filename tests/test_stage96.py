"""Tests for Stage 96 (honest, artifact-verified implementation)."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage96.stage96_frequency_scaling import run_stage96


def test_stage96_execution_and_invariants() -> None:
    res = run_stage96()
    assert res["stage"] == "Stage 96"
    assert res["outcome"] == "INCONCLUSIVE"
    assert res["hypothesis_status"] == "HARDWARE-LIMITED"
    assert res["aggregate_summary"]["exactness_verified"] is True
    assert res['aggregate_summary']['total_digest_mismatches'] == 0
    assert res['aggregate_summary']['dvfs_controlled'] is False


def test_stage96_artifacts_exist() -> None:
    root = Path(__file__).resolve().parent.parent / "research" / "stage96"
    res_path = root / "stage96_results.json"
    led_path = root / "stage96_operation_ledger.json"
    rep_path = root / "stage96_report.md"
    assert res_path.exists()
    assert led_path.exists()
    assert rep_path.exists()
    data = json.loads(res_path.read_text(encoding="utf-8"))
    assert data["stage"] == "Stage 96"
    assert data["outcome"] == "INCONCLUSIVE"
