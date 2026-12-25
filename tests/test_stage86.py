"""Tests for Stage 86 (honest, artifact-verified implementation)."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage86.stage86_bitsliced_simd import run_stage86


def test_stage86_execution_and_invariants() -> None:
    res = run_stage86()
    assert res["stage"] == "Stage 86"
    assert res["outcome"] == "PASS"
    assert res["hypothesis_status"] == "VERIFIED NO-GAIN"
    assert res["aggregate_summary"]["exactness_verified"] is True
    assert res['aggregate_summary']['total_digest_mismatches'] == 0


def test_stage86_artifacts_exist() -> None:
    root = Path(__file__).resolve().parent.parent / "research" / "stage86"
    res_path = root / "stage86_results.json"
    led_path = root / "stage86_operation_ledger.json"
    rep_path = root / "stage86_report.md"
    assert res_path.exists()
    assert led_path.exists()
    assert rep_path.exists()
    data = json.loads(res_path.read_text(encoding="utf-8"))
    assert data["stage"] == "Stage 86"
    assert data["outcome"] == "PASS"
