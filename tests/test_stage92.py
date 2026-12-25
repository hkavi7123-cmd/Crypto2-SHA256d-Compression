"""Tests for Stage 92 (honest, artifact-verified implementation)."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage92.stage92_memory_alignment import run_stage92


def test_stage92_execution_and_invariants() -> None:
    res = run_stage92()
    assert res["stage"] == "Stage 92"
    assert res["outcome"] == "PASS"
    assert res["hypothesis_status"] == "VERIFIED NO-GAIN"
    assert res["aggregate_summary"]["exactness_verified"] is True
    assert res['alignment_checks']['aligned_data_ptr_mod_64'] == 0


def test_stage92_artifacts_exist() -> None:
    root = Path(__file__).resolve().parent.parent / "research" / "stage92"
    res_path = root / "stage92_results.json"
    led_path = root / "stage92_operation_ledger.json"
    rep_path = root / "stage92_report.md"
    assert res_path.exists()
    assert led_path.exists()
    assert rep_path.exists()
    data = json.loads(res_path.read_text(encoding="utf-8"))
    assert data["stage"] == "Stage 92"
    assert data["outcome"] == "PASS"
