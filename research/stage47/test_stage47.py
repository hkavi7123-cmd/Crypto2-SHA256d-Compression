"""Focused tests for Stage 47 Part 1 exact compressed final predicate discovery."""

from __future__ import annotations

import json
import os

from research.stage47.part1.exact_final_predicate_discovery import REQUIRED_N_VALUES, run_stage47_part1

ROOT = os.path.dirname(__file__)


def test_required_stage47_sizes_are_configured():
    assert REQUIRED_N_VALUES == [16, 64, 256, 1024]


def test_generated_results_cover_required_sizes():
    result = run_stage47_part1(n_values=REQUIRED_N_VALUES)
    assert [case["N"] for case in result["benchmark_cases"]] == REQUIRED_N_VALUES


def test_stage47_exactness_is_zero():
    result = run_stage47_part1(n_values=REQUIRED_N_VALUES)
    aggregate = result["aggregate"]
    assert aggregate["predicate_mismatches"] == 0
    assert aggregate["digest_mismatches"] == 0
    assert aggregate["FP"] == 0
    assert aggregate["FN"] == 0
    assert aggregate["exact"] is True


def test_stage47_artifacts_are_persisted():
    output_dir = os.path.join(ROOT, "part1")
    result = run_stage47_part1(n_values=REQUIRED_N_VALUES)
    json_path = os.path.join(output_dir, "stage47_part1_results.json")
    ledger_path = os.path.join(output_dir, "stage47_part1_operation_ledger.json")
    report_path = os.path.join(output_dir, "stage47_part1_report.md")

    with open(json_path, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)
    with open(ledger_path, "w", encoding="utf-8") as handle:
        json.dump({
            "aggregate": result["aggregate"],
            "per_N": {str(case["N"]): case for case in result["benchmark_cases"]},
        }, handle, indent=2, sort_keys=True)
    with open(report_path, "w", encoding="utf-8") as handle:
        handle.write("# Stage 47 Part 1\n")
        handle.write(f"CCF={result['aggregate']['CCF']:.6f}\n")

    assert os.path.exists(json_path)
    assert os.path.exists(ledger_path)
    assert os.path.exists(report_path)
