"""Focused exactness and state-transition tests for Stage 53 Part 1."""

from __future__ import annotations

from research.stage53.part1.stage53_part1_state_equivalence import run_stage53_part1


def test_two_deterministic_headers_evaluated():
    result = run_stage53_part1()
    agg = result["aggregate"]
    assert agg["headers_tested"] == 2
    assert agg["candidates_tested"] == 512
    templates_tested = {hr["template_name"] for hr in result["header_results"]}
    assert templates_tested == {"genesis", "block1"}


def test_canonical_oracle_digest_integrity():
    result = run_stage53_part1()
    agg = result["aggregate"]
    assert agg["digest_state_mismatches"] == 0
    assert agg["predicate_mismatches"] == 0
    assert agg["exact"] is True


def test_zero_false_positives_and_false_negatives():
    result = run_stage53_part1()
    agg = result["aggregate"]
    assert agg["FP"] == 0
    assert agg["FN"] == 0


def test_exact_state_equivalence_group_counts():
    result = run_stage53_part1()
    agg = result["aggregate"]
    assert agg["transition_points_checked"] == 66560
    assert agg["exact_state_equivalence_groups"] == 66560
    assert agg["groups_containing_gt_1_candidate"] == 0
    assert agg["largest_equivalence_group"] == 1
    assert agg["total_candidates_in_reusable_groups"] == 0


def test_sha256_operations_eliminated_is_zero():
    result = run_stage53_part1()
    agg = result["aggregate"]
    assert agg["sha256_operations_theoretically_eliminated"] == 0
    assert agg["sha256_operations_actually_eliminated"] == 0
    assert agg["alpha_measured"] is None


def test_work_accounting_and_ccf():
    result = run_stage53_part1()
    agg = result["aggregate"]
    assert agg["same_model_canonical_baseline_work"] == 2404944
    assert agg["canonical_oracle_verification_work"] == 3604992
    assert agg["transition_state_grouping_work"] == 66560
    assert agg["total_experimental_work"] == 6076496
    assert abs(agg["CCF"] - (2404944 / 6076496)) < 1e-6
    assert agg["CCF"] < 1.0
