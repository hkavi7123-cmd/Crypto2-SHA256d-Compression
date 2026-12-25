"""Tests for Stage 91 (honest, artifact-verified implementation)."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage91.stage91_cache_footprint import run_stage91


def test_stage91_execution_and_invariants() -> None:
    res = run_stage91()
    assert res["stage"] == "Stage 91"
    assert res["outcome"] == "PASS"
    assert res["hypothesis_status"] == "VERIFIED NO-GAIN"
    assert res["aggregate_summary"]["exactness_verified"] is True
    assert res['aggregate_summary']['precomp_peak_bytes'] > 0


def test_stage91_artifacts_exist() -> None:
    root = Path(__file__).resolve().parent.parent / "research" / "stage91"
    res_path = root / "stage91_results.json"
    led_path = root / "stage91_operation_ledger.json"
    rep_path = root / "stage91_report.md"
    assert res_path.exists()
    assert led_path.exists()
    assert rep_path.exists()
    data = json.loads(res_path.read_text(encoding="utf-8"))
    assert data["stage"] == "Stage 91"
    assert data["outcome"] == "PASS"
