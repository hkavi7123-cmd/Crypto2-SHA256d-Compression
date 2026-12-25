"""Focused exactness and adaptive subspace compression tests for Stage 52 Part 2."""

from __future__ import annotations

from research.stage52.part2.stage52_part2_adaptive_partition import run_stage52_part2


def test_two_headers_evaluated():
    result = run_stage52_part2()
    agg = result["aggregate"]
    assert agg["headers_tested"] == 2
    assert agg["candidates_tested"] == 512


def test_canonical_oracle_and_exactness():
    result = run_stage52_part2()
    agg = result["aggregate"]
    assert agg["digest_mismatches"] == 0
    assert agg["predicate_mismatches"] == 0
    assert agg["state_mismatches"] == 0
    assert agg["FP"] == 0
    assert agg["FN"] == 0
    assert agg["exact"] is True


def test_adaptive_subspace_tree_counts():
    result = run_stage52_part2()
    agg = result["aggregate"]
    assert agg["total_subspaces"] == 34
    assert agg["homogeneous_subspaces"] == 18
    assert agg["heterogeneous_subspaces"] == 16
    assert agg["maximum_recursion_depth"] == 8
    assert agg["largest_final_homogeneous_subspace"] == 128
    assert agg["candidates_covered_by_homogeneous_subspaces"] == 512


def test_sha256_operations_eliminated_and_overhead():
    result = run_stage52_part2()
    agg = result["aggregate"]
    assert agg["reusable_sha256_operations"] == 0
    assert agg["gross_sha256_operations_eliminated"] == 0
    assert agg["partition_construction_overhead"] == 12390
    assert agg["net_sha256_operations_eliminated"] == -12390
    assert agg["alpha_measured"] is None


def test_work_accounting_and_ccf():
    result = run_stage52_part2()
    agg = result["aggregate"]
    assert agg["same_model_canonical_baseline_work"] == 2404944
    assert agg["canonical_oracle_verification_work"] == 3604992
    assert agg["partition_construction_overhead"] == 12390
    assert agg["total_experimental_work"] == 6022326
    assert abs(agg["CCF"] - (2404944 / 6022326)) < 1e-6
    assert agg["CCF"] < 1.0
