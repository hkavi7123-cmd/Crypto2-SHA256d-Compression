"""Focused exactness and differential component tests for Stage 54 Part 2."""

from __future__ import annotations

from research.stage54.part2.stage54_part2_differential_components import run_stage54_part2


def test_two_headers_evaluated():
    result = run_stage54_part2()
    agg = result["aggregate"]
    assert agg["headers_tested"] == 2
    assert agg["candidates_tested"] == 512


def test_canonical_oracle_and_exactness():
    result = run_stage54_part2()
    agg = result["aggregate"]
    assert agg["digest_mismatches"] == 0
    assert agg["predicate_mismatches"] == 0
    assert agg["state_mismatches"] == 0
    assert agg["FP"] == 0
    assert agg["FN"] == 0
    assert agg["exact"] is True


def test_differential_component_counts():
    result = run_stage54_part2()
    agg = result["aggregate"]
    assert agg["differential_components_tested"] == 524288
    assert agg["largest_reusable_component_class"] == 512
    assert agg["candidates_represented_by_reusable_components"] == 512


def test_sha256_operations_eliminated_and_overhead():
    result = run_stage54_part2()
    agg = result["aggregate"]
    assert agg["gross_sha256_operations_saved"] == 0
    assert agg["factorization_setup_overhead"] == 524288
    assert agg["net_sha256_operations_eliminated"] == -524288
    assert agg["alpha_measured"] is None


def test_work_accounting_and_ccf():
    result = run_stage54_part2()
    agg = result["aggregate"]
    assert agg["same_model_canonical_baseline_work"] == 2404944
    assert agg["canonical_oracle_verification_work"] == 3604992
    assert agg["factorization_setup_overhead"] == 524288
    assert agg["total_experimental_work"] == 6534224
    assert abs(agg["CCF"] - (2404944 / 6534224)) < 1e-6
    assert agg["CCF"] < 1.0
