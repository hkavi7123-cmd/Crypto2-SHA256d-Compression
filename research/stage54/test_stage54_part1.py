"""Focused exactness and differential automaton tests for Stage 54 Part 1."""

from __future__ import annotations

from research.stage54.part1.stage54_part1_differential_automaton import run_stage54_part1


def test_two_headers_evaluated():
    result = run_stage54_part1()
    agg = result["aggregate"]
    assert agg["headers"] == 2
    assert agg["candidates"] == 512
    templates = {hr["template_name"] for hr in result["header_results"]}
    assert templates == {"genesis", "block1"}


def test_canonical_oracle_and_diff_state_integrity():
    result = run_stage54_part1()
    agg = result["aggregate"]
    assert agg["digest_mismatches"] == 0
    assert agg["predicate_mismatches"] == 0
    assert agg["state_mismatches"] == 0
    assert agg["exact"] is True


def test_zero_false_positives_and_false_negatives():
    result = run_stage54_part1()
    agg = result["aggregate"]
    assert agg["FP"] == 0
    assert agg["FN"] == 0


def test_unique_differential_states_and_transitions_counts():
    result = run_stage54_part1()
    agg = result["aggregate"]
    assert agg["transition_points"] == 66560
    assert agg["unique_differential_states"] == 66560
    assert agg["unique_differential_transitions"] == 65536


def test_zero_repeated_classes_and_zero_reusable_candidates():
    result = run_stage54_part1()
    agg = result["aggregate"]
    assert agg["repeated_differential_transition_classes"] == 0
    assert agg["largest_reusable_class"] == 1
    assert agg["candidates_represented_by_reusable_classes"] == 0


def test_zero_sha256_operations_eliminated():
    result = run_stage54_part1()
    agg = result["aggregate"]
    assert agg["sha256_operations_actually_eliminated"] == 0
    assert agg["alpha_measured"] is None


def test_work_accounting_and_ccf():
    result = run_stage54_part1()
    agg = result["aggregate"]
    assert agg["same_model_canonical_baseline_work"] == 2404944
    assert agg["canonical_oracle_verification_work"] == 3604992
    assert agg["differential_automaton_state_work"] == 66560
    assert agg["total_experimental_work"] == 6076496
    assert abs(agg["CCF"] - (2404944 / 6076496)) < 1e-6
    assert agg["CCF"] < 1.0
