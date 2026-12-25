"""Tests for Stage 57 Part 1: Second-Order Message-Schedule Factorization."""

from __future__ import annotations

from research.stage57.part1.stage57_part1_second_order_schedule import run_stage57_part1


def test_two_headers_evaluated():
    result = run_stage57_part1()
    agg = result["aggregate"]
    assert agg["headers_tested"] == 2
    assert agg["candidates_tested"] == 512
    templates = {hr["template_name"] for hr in result["header_results"]}
    assert templates == {"genesis", "block1"}


def test_integrity_metrics():
    result = run_stage57_part1()
    agg = result["aggregate"]
    assert agg["reconstruction_mismatches"] == 0
    assert agg["state_mismatches"] == 0
    assert agg["digest_mismatches"] == 0
    assert agg["predicate_mismatches"] == 0
    assert agg["FP"] == 0
    assert agg["FN"] == 0
    assert agg["exactness_result"] is True


def test_schedule_operation_breakdown():
    result = run_stage57_part1()
    agg = result["aggregate"]
    assert agg["first_order_reusable_operations"] == 56
    assert agg["second_order_reusable_operations"] == 58
    assert agg["second_order_setup_factorization_operations"] == 114
    assert agg["candidate_specific_operations"] == 610816
    assert agg["gross_operations_eliminated"] == 77312
    assert agg["setup_overhead"] == 114
    assert agg["net_operations_eliminated"] == 77198


def test_work_totals():
    result = run_stage57_part1()
    agg = result["aggregate"]
    assert agg["canonical_schedule_work"] == 688128
    assert agg["second_order_factorized_schedule_work"] == 610930
    assert agg["canonical_schedule_work"] - agg["second_order_factorized_schedule_work"] == 77198
    assert agg["full_sha256d_baseline_work"] == 2404944
    assert agg["optimized_full_sha256d_work"] == 2327746
    assert agg["full_sha256d_baseline_work"] - agg["optimized_full_sha256d_work"] == 77198


def test_ccf_and_alpha():
    result = run_stage57_part1()
    agg = result["aggregate"]
    assert agg["Factorized_Engine_CCF"] > 1.0
    assert abs(agg["Factorized_Engine_CCF"] - (2404944 / 2327746)) < 1e-6
    assert agg["scaling_alpha"] < 1.0
    assert abs(agg["scaling_alpha"] - (2327746 / 2404944)) < 1e-6
