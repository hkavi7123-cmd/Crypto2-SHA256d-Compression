"""Tests for Stage 79 (honest, artifact-verified implementation)."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage79.stage79_subgraph_isomorphism import run_stage79


def test_stage79_execution_and_invariants() -> None:
    res = run_stage79()
    assert res["stage"] == "Stage 79"
    assert res["outcome"] == "PASS"
    assert res["hypothesis_status"] == "VERIFIED NO-GAIN"
    assert res["aggregate_summary"]["exactness_verified"] is True
    assert res['aggregate_summary']['total_isomorphic_cse_hits'] == 0


def test_stage79_artifacts_exist() -> None:
    root = Path(__file__).resolve().parent.parent / "research" / "stage79"
    res_path = root / "stage79_results.json"
    led_path = root / "stage79_operation_ledger.json"
    rep_path = root / "stage79_report.md"
    assert res_path.exists()
    assert led_path.exists()
    assert rep_path.exists()
    data = json.loads(res_path.read_text(encoding="utf-8"))
    assert data["stage"] == "Stage 79"
    assert data["outcome"] == "PASS"
