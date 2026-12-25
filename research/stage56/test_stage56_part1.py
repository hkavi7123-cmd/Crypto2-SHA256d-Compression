"""Focused exactness and validation tests for Stage 56 Part 1."""

from __future__ import annotations

from research.stage56.part1.stage56_part1_schedule_validation import run_stage56_part1


def test_two_headers_evaluated():
    result = run_stage56_part1()
    agg = result["aggregate"]
    assert agg["headers"] == 2
    assert agg["candidates"] == 512
    templates = {hr["template_name"] for hr in result["header_results"]}
    assert templates == {"genesis", "block1"}


def test_integrity_metrics():
    result = run_stage56_part1()
    agg = result["aggregate"]
    assert agg["reconstruction_mismatches"] == 0
    assert agg["state_mismatches"] == 0
    assert agg["digest_mismatches"] == 0
    assert agg["predicate_mismatches"] == 0
    assert agg["FP"] == 0
    assert agg["FN"] == 0
    assert agg["exact"] is True


def test_schedule_operation_breakdown():
    result = run_stage56_part1()
    agg = result["aggregate"]
    assert agg["reusable_schedule_operations"] == 28
    assert agg["factorization_setup_operations"] == 56
    assert agg["candidate_specific_schedule_operations"] == 673848
    assert agg["gross_operations_eliminated"] == 14280
    assert agg["setup_overhead"] == 56
    assert agg["net_operations_eliminated"] == 14224


def test_canonical_vs_factorized_work():
    result = run_stage56_part1()
    agg = result["aggregate"]
    assert agg["canonical_schedule_work"] == 688128
    assert agg["factorized_schedule_work"] == 673904
    assert agg["canonical_schedule_work"] - agg["factorized_schedule_work"] == 14224
    assert agg["full_sha256d_baseline_work"] == 2404944
    assert agg["full_sha256d_factorized_work"] == 2390720
    assert agg["full_sha256d_baseline_work"] - agg["full_sha256d_factorized_work"] == 14224


def test_ccf_and_alpha_metrics():
    result = run_stage56_part1()
    agg = result["aggregate"]
    assert agg["Factorized_Engine_CCF"] > 1.0
    assert abs(agg["Factorized_Engine_CCF"] - (2404944 / 2390720)) < 1e-6
    assert agg["alpha_measured"] < 1.0
    assert abs(agg["alpha_measured"] - (2390720 / 2404944)) < 1e-6
