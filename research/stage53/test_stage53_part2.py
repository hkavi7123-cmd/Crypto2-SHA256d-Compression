"""Focused exactness and reduced-state equivalence tests for Stage 53 Part 2."""

from __future__ import annotations

from research.stage53.part2.stage53_part2_reduced_state import run_stage53_part2


def test_two_headers_evaluated():
    result = run_stage53_part2()
    agg = result["aggregate"]
    assert agg["headers_tested"] == 2
    assert agg["candidates_tested"] == 512
    assert agg["reduced_state_definitions_tested"] == 3


def test_canonical_oracle_and_exactness():
    result = run_stage53_part2()
    agg = result["aggregate"]
    assert agg["digest_mismatches"] == 0
    assert agg["predicate_mismatches"] == 0
    assert agg["state_mismatches"] == 0
    assert agg["FP"] == 0
    assert agg["FN"] == 0
    assert agg["exact"] is True


def test_reduced_state_group_counts():
    result = run_stage53_part2()
    agg = result["aggregate"]
    assert agg["transition_points"] == 66560
    assert agg["candidate_groups"] == 64010
    assert agg["groups_containing_multiple_candidates"] == 10
    assert agg["largest_reusable_group"] == 256
    assert agg["candidates_covered_by_reusable_groups"] == 512


def test_sha256_operations_eliminated_and_overhead():
    result = run_stage53_part2()
    agg = result["aggregate"]
    assert agg["sha256_operations_eliminated"] == 0
    assert agg["grouping_reconstruction_overhead"] == 66560
    assert agg["net_operations_eliminated"] == -66560
    assert agg["alpha_measured"] is None


def test_work_accounting_and_ccf():
    result = run_stage53_part2()
    agg = result["aggregate"]
    assert agg["same_model_canonical_baseline_work"] == 2404944
    assert agg["canonical_oracle_verification_work"] == 3604992
    assert agg["grouping_reconstruction_overhead"] == 66560
    assert agg["total_experimental_work"] == 6076496
    assert abs(agg["CCF"] - (2404944 / 6076496)) < 1e-6
    assert agg["CCF"] < 1.0
