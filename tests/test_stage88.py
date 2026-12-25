"""Tests for Stage 88 (honest, artifact-verified implementation)."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage88.stage88_multicore_affinity import run_stage88


def test_stage88_execution_and_invariants() -> None:
    res = run_stage88()
    assert res["stage"] == "Stage 88"
    assert res["outcome"] == "PASS"
    assert res["hypothesis_status"] == "VERIFIED NO-GAIN"
    assert res["aggregate_summary"]["exactness_verified"] is True
    assert res['aggregate_summary']['total_digest_mismatches'] == 0


def test_stage88_artifacts_exist() -> None:
    root = Path(__file__).resolve().parent.parent / "research" / "stage88"
    res_path = root / "stage88_results.json"
    led_path = root / "stage88_operation_ledger.json"
    rep_path = root / "stage88_report.md"
    assert res_path.exists()
    assert led_path.exists()
    assert rep_path.exists()
    data = json.loads(res_path.read_text(encoding="utf-8"))
    assert data["stage"] == "Stage 88"
    assert data["outcome"] == "PASS"
