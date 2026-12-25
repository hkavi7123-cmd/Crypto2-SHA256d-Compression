"""Tests for Stage 71 (honest, artifact-verified implementation)."""

from __future__ import annotations

import json
from pathlib import Path

from research.stage71.stage71_bit_algebra import run_stage71


def test_stage71_execution_and_invariants() -> None:
    res = run_stage71()
    assert res["stage"] == "Stage 71"
    assert res["outcome"] == "PASS"
    assert res["hypothesis_status"] == "FALSIFIED"
    assert res["aggregate_summary"]["exactness_verified"] is True
    assert res['reduced_width_anf']['ch_anf_degree'] == 2
    assert res['reduced_width_anf']['maj_anf_degree'] == 2
    assert res['aggregate_summary']['additional_ops_saved'] == 0


def test_stage71_artifacts_exist() -> None:
    root = Path(__file__).resolve().parent.parent / "research" / "stage71"
    res_path = root / "stage71_results.json"
    led_path = root / "stage71_operation_ledger.json"
    rep_path = root / "stage71_report.md"
    assert res_path.exists()
    assert led_path.exists()
    assert rep_path.exists()
    data = json.loads(res_path.read_text(encoding="utf-8"))
    assert data["stage"] == "Stage 71"
    assert data["outcome"] == "PASS"
