"""Tests for Stage 87 (honest, artifact-verified implementation)."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage87.stage87_batch_vectorization import run_stage87


def test_stage87_execution_and_invariants() -> None:
    res = run_stage87()
    assert res["stage"] == "Stage 87"
    assert res["outcome"] == "PASS"
    assert res["hypothesis_status"] == "VERIFIED NO-GAIN"
    assert res["aggregate_summary"]["exactness_verified"] is True
    assert res['aggregate_summary']['total_digest_mismatches'] == 0


def test_stage87_artifacts_exist() -> None:
    root = Path(__file__).resolve().parent.parent / "research" / "stage87"
    res_path = root / "stage87_results.json"
    led_path = root / "stage87_operation_ledger.json"
    rep_path = root / "stage87_report.md"
    assert res_path.exists()
    assert led_path.exists()
    assert rep_path.exists()
    data = json.loads(res_path.read_text(encoding="utf-8"))
    assert data["stage"] == "Stage 87"
    assert data["outcome"] == "PASS"
