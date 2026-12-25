"""Tests for Stage 57 Part 2: Second-Order Message-Schedule Factorization Scaling."""

from __future__ import annotations

from research.stage57.part2.stage57_part2_scaling import BATCH_SIZES, run_stage57_part2


def test_batch_sizes_evaluated():
    result = run_stage57_part2()
    agg = result["aggregate"]
    assert agg["headers_tested"] == 6
    assert agg["batch_sizes_tested"] == BATCH_SIZES
    assert agg["total_candidate_evaluations"] == 32736
    assert len(result["batch_results"]) == 5


def test_integrity_metrics_across_scaling():
    result = run_stage57_part2()
    agg = result["aggregate"]
    assert agg["total_reconstruction_mismatches"] == 0
    assert agg["total_state_mismatches"] == 0
    assert agg["total_digest_mismatches"] == 0
    assert agg["total_predicate_mismatches"] == 0
    assert agg["total_FP"] == 0
    assert agg["total_FN"] == 0
    assert agg["exactness"] is True


def test_scaling_op_elimination_and_overhead():
    result = run_stage57_part2()
    batch_results = result["batch_results"]

    # Check N=16 batch result
    b16 = batch_results[0]
    assert b16["batch_size"] == 16
    assert b16["total_candidates"] == 96
    assert b16["first_order_setup_operations"] == 168
    assert b16["second_order_setup_operations"] == 174
    assert b16["total_setup_overhead"] == 342
    assert b16["gross_operations_eliminated"] == 14496
    assert b16["net_operations_eliminated"] == 14154

    # Check N=4096 batch result
    b4096 = batch_results[4]
    assert b4096["batch_size"] == 4096
    assert b4096["total_candidates"] == 24576
    assert b4096["total_setup_overhead"] == 342
    assert b4096["gross_operations_eliminated"] == 3710976
    assert b4096["net_operations_eliminated"] == 3710634

    # Cumulative net eliminated across all batch runs
    assert result["aggregate"]["cumulative_net_operations_eliminated"] == 4941426


def test_scaling_ccf_and_alpha():
    result = run_stage57_part2()
    batch_results = result["batch_results"]

    ccfs = [br["Factorized_Engine_CCF"] for br in batch_results]
    alphas = [br["scaling_alpha"] for br in batch_results]

    # CCF increases monotonically as setup overhead is amortized
    for i in range(len(ccfs) - 1):
        assert ccfs[i + 1] > ccfs[i]

    # Scaling alpha decreases monotonically
    for i in range(len(alphas) - 1):
        assert alphas[i + 1] < alphas[i]

    assert ccfs[0] > 1.031
    assert ccfs[-1] > 1.0332
    assert alphas[0] < 0.970
    assert alphas[-1] < 0.968
