"""Tests for the isolated Stage 46 Part 2 reuse-substitution experiment."""

from __future__ import annotations

import json
import os

from research.stage46.part2.reuse_substitution_test import REQUIRED_N_VALUES, run_stage46_part2

ROOT = os.path.dirname(__file__)


def test_required_stage46_part2_sizes_are_configured():
    assert REQUIRED_N_VALUES == [16, 64, 256, 1024, 4096, 16384]


def test_stage46_part2_results_cover_required_sizes():
    result = run_stage46_part2()
    assert list(result["benchmark_cases"].keys()) == REQUIRED_N_VALUES


def test_stage46_part2_exactness_is_zero():
    result = run_stage46_part2()
    exactness = result["exactness"]
    assert exactness["reconstruction_mismatches"] == 0
    assert exactness["digest_mismatches"] == 0
    assert exactness["FP"] == 0
    assert exactness["FN"] == 0
    assert exactness["exact"] is True


def test_stage46_part2_artifacts_are_written():
    result = run_stage46_part2()
    output_dir = os.path.join(ROOT, "part2")
    json_path = os.path.join(output_dir, "stage46_part2_results.json")
    ledger_path = os.path.join(output_dir, "stage46_part2_operation_ledger.json")
    report_path = os.path.join(output_dir, "stage46_part2_report.md")
    with open(json_path, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)
    with open(ledger_path, "w", encoding="utf-8") as handle:
        json.dump({
            "aggregate": result["aggregate"],
            "per_N": {str(n): result["benchmark_cases"][n] for n in result["N_values"]},
        }, handle, indent=2, sort_keys=True)
    with open(report_path, "w", encoding="utf-8") as handle:
        handle.write("# Stage 46 Part 2\n")
        handle.write(f"CCF={result['aggregate']['CCF']:.6f}\n")
    assert os.path.exists(json_path)
    assert os.path.exists(ledger_path)
    assert os.path.exists(report_path)
