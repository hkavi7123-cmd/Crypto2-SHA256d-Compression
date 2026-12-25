"""Focused exactness and work-accounting tests for Stage 52 Part 1."""

from __future__ import annotations

from research.stage52.part1.nonce_subspace_partition import (
    BIT_ORDERS,
    run_stage52_part1,
)


def test_three_recursive_nonce_bit_orders_are_configured():
    assert set(BIT_ORDERS) == {"low_to_high", "high_to_low", "alternating_ends"}
    assert all(sorted(order) == list(range(8)) for order in BIT_ORDERS.values())


def test_every_candidate_matches_the_canonical_predicate():
    result = run_stage52_part1()
    aggregate = result["aggregate"]
    assert aggregate["tested_candidates"] == 512
    assert aggregate["digest_mismatches"] == 0
    assert aggregate["predicate_mismatches"] == 0
    assert aggregate["FP"] == 0
    assert aggregate["FN"] == 0
    assert aggregate["exact"] is True


def test_partition_sizes_cover_each_cube_at_every_depth():
    result = run_stage52_part1()
    for partition in result["benchmark_cases"]:
        for depth in partition["depth_summaries"]:
            assert depth["subspace_count"] == 1 << depth["depth"]
            assert sum(
                int(size) * count
                for size, count in depth["subspace_size_histogram"].items()
            ) == 256
            assert depth["homogeneous_subspaces"] + depth["heterogeneous_subspaces"] == depth["subspace_count"]


def test_no_post_hoc_signature_is_credited_as_actual_work_saved():
    aggregate = run_stage52_part1()["aggregate"]
    assert aggregate["sha_work_actually_eliminated"] == 0
    assert aggregate["total_work"] > aggregate["same_model_canonical_baseline_work"]
    assert aggregate["work_saved_vs_canonical_baseline"] < 0


def test_zero_false_positives_and_false_negatives():
    result = run_stage52_part1()
    aggregate = result["aggregate"]
    assert aggregate["FP"] == 0
    assert aggregate["FN"] == 0
    assert aggregate["digest_mismatches"] == 0
    assert aggregate["predicate_mismatches"] == 0


def test_two_deterministic_bitcoin_headers_evaluated():
    result = run_stage52_part1()
    templates_tested = {b["template"] for b in result["benchmark_cases"]}
    assert templates_tested == {"genesis", "block1"}


def test_ccf_and_work_accounting_metrics():
    result = run_stage52_part1()
    agg = result["aggregate"]
    assert agg["same_model_canonical_baseline_work"] == 2404944
    assert agg["total_work"] == 39213648
    assert abs(agg["CCF"] - (2404944 / 39213648)) < 1e-6
    assert agg["CCF"] < 1.0