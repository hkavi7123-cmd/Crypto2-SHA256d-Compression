"""Focused exactness and accounting tests for Stage 51 Part 2."""

from __future__ import annotations

from research.stage51.part2.anf_scaling_sparsity_test import (
    CUBE_BIT_SIZES,
    run_stage51_part2,
)


def test_required_cube_sizes_are_exactly_configured():
    assert CUBE_BIT_SIZES == [8, 10, 12]


def test_all_scaled_anf_predicates_match_the_canonical_oracle():
    result = run_stage51_part2()
    assert len(result["benchmark_cases"]) == 6
    assert {case["cube_bits"] for case in result["benchmark_cases"]} == set(CUBE_BIT_SIZES)
    assert {case["template"] for case in result["benchmark_cases"]} == {"genesis", "block1"}
    for case in result["benchmark_cases"]:
        assert case["candidate_count"] == 1 << case["cube_bits"]
        assert case["predicate_mismatches"] == 0
        assert case["FP"] == 0
        assert case["FN"] == 0
        assert case["exact"] is True


def test_work_ledger_counts_construction_evaluation_and_verification():
    result = run_stage51_part2()
    for case in result["benchmark_cases"]:
        assert case["total_work"] == (
            case["anf_construction_work"]
            + case["anf_evaluation_work"]
            + case["verification_work"]
        )
        assert case["anf_construction_work"] >= case["same_model_canonical_baseline_work"]
        assert case["anf_evaluation_work"] >= case["input_extraction_work"]


def test_monomial_scaling_is_measured_without_full_domain_extrapolation():
    result = run_stage51_part2()
    assert set(result["monomial_count_scaling"]) == {"genesis", "block1"}
    for scaling in result["monomial_count_scaling"].values():
        assert [point["N"] for point in scaling["measured_points"]] == [256, 1024, 4096]
        assert scaling["extrapolation"].startswith("None")