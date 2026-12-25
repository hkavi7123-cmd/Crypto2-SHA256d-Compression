"""Focused exactness and message-schedule factorization tests for Stage 55 Part 1."""

from __future__ import annotations

from research.stage55.part1.stage55_part1_message_schedule import run_stage55_part1


def test_two_headers_evaluated():
    result = run_stage55_part1()
    agg = result["aggregate"]
    assert agg["headers_tested"] == 2
    assert agg["candidates_tested"] == 512
    templates = {hr["template_name"] for hr in result["header_results"]}
    assert templates == {"genesis", "block1"}


def test_canonical_oracle_and_reconstruction_integrity():
    result = run_stage55_part1()
    agg = result["aggregate"]
    assert agg["digest_mismatches"] == 0
    assert agg["predicate_mismatches"] == 0
    assert agg["state_mismatches"] == 0
    assert agg["schedule_reconstruction_mismatches"] == 0
    assert agg["exact"] is True


def test_zero_false_positives_and_false_negatives():
    result = run_stage55_part1()
    agg = result["aggregate"]
    assert agg["FP"] == 0
    assert agg["FN"] == 0


def test_reusable_groups_and_schedule_words():
    result = run_stage55_part1()
    agg = result["aggregate"]
    assert agg["schedule_words_evaluated"] == 65536
    assert agg["reusable_intermediate_groups"] == 4
    assert agg["largest_reusable_group"] == 256


def test_actual_sha256_operations_eliminated():
    result = run_stage55_part1()
    agg = result["aggregate"]
    assert agg["schedule_operations_eliminated"] == 14280
    assert agg["total_sha256_operations_eliminated"] == 14280


def test_work_accounting_and_alpha():
    result = run_stage55_part1()
    agg = result["aggregate"]
    assert agg["same_model_canonical_baseline_work"] == 2404944
    assert agg["factorized_execution_work"] == 2390720
    assert agg["same_model_canonical_baseline_work"] - agg["factorized_execution_work"] == 14224
    assert agg["alpha_measured"] < 1.0
    assert abs(agg["alpha_measured"] - (2390720 / 2404944)) < 1e-6
    assert agg["CCF_factorized_engine"] > 1.0
    assert abs(agg["CCF_factorized_engine"] - (2404944 / 2390720)) < 1e-6
