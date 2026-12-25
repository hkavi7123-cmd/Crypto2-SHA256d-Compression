"""Focused tests for isolated Stage 46 Part 1 factorization discovery."""

from __future__ import annotations

import json
import os

from research.stage46.part1.factorization_discovery import REQUIRED_N_VALUES, run_stage46_part1

ROOT = os.path.dirname(__file__)


def test_required_stage46_sizes_are_configured():
    assert REQUIRED_N_VALUES == [16, 64, 256, 1024]


def test_generated_results_cover_required_sizes():
    result = run_stage46_part1(n_values=REQUIRED_N_VALUES)
    actual = [case["N"] for case in result["benchmark_cases"]]
    assert actual == REQUIRED_N_VALUES


def test_exactness_is_zero_for_all_candidates():
    result = run_stage46_part1(n_values=REQUIRED_N_VALUES)
    exactness = result["aggregate_exactness"]
    assert exactness["reconstruction_mismatches"] == 0
    assert exactness["digest_mismatches"] == 0
    assert exactness["FP"] == 0
    assert exactness["FN"] == 0
    assert exactness["exact"] is True


def test_report_and_ledger_are_persisted():
    output_dir = os.path.join(ROOT, "part1")
    result = run_stage46_part1(n_values=REQUIRED_N_VALUES)
    json_path = os.path.join(output_dir, "stage46_part1_results.json")
    ledger_path = os.path.join(output_dir, "stage46_part1_operation_ledger.json")
    report_path = os.path.join(output_dir, "stage46_part1_report.md")
    with open(json_path, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)
    with open(ledger_path, "w", encoding="utf-8") as handle:
        json.dump(result["aggregate_operation_ledger"], handle, indent=2, sort_keys=True)
    with open(report_path, "w", encoding="utf-8") as handle:
        handle.write("# Stage 46 Part 1\n")
        handle.write(f"alpha={result['scaling']['alpha']:.6f}\n")
    assert os.path.exists(json_path)
    assert os.path.exists(ledger_path)
    assert os.path.exists(report_path)
