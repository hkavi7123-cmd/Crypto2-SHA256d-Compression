"""Focused scaling and exactness tests for Stage 56 Part 2."""

from __future__ import annotations

from research.stage56.part2.stage56_part2_scaling import run_stage56_part2


def test_six_headers_and_five_batch_sizes_evaluated():
    result = run_stage56_part2()
    agg = result["aggregate"]
    assert agg["headers_tested"] == 6
    assert agg["batch_sizes_tested"] == [16, 64, 256, 1024, 4096]
    assert agg["total_candidate_evaluations"] == 32736
    assert len(result["batch_results"]) == 5


def test_scaling_integrity_metrics():
    result = run_stage56_part2()
    agg = result["aggregate"]
    assert agg["total_reconstruction_mismatches"] == 0
    assert agg["total_state_mismatches"] == 0
    assert agg["total_digest_mismatches"] == 0
    assert agg["total_predicate_mismatches"] == 0
    assert agg["total_FP"] == 0
    assert agg["total_FN"] == 0
    assert agg["exact"] is True


def test_exact_net_eliminated_operations_scaling():
    result = run_stage56_part2()
    expected_net_ops = {
        16: 2352,
        64: 10416,
        256: 42672,
        1024: 171696,
        4096: 687792,
    }
    for br in result["batch_results"]:
        bs = br["batch_size"]
        assert br["net_operations_eliminated"] == expected_net_ops[bs]
        assert br["gross_operations_eliminated"] - br["setup_factorization_overhead"] == expected_net_ops[bs]
        assert br["full_sha256d_baseline_work"] - br["full_sha256d_factorized_work"] == expected_net_ops[bs]


def test_scaling_alpha_strictly_less_than_one():
    result = run_stage56_part2()
    alphas = [br["measured_scaling_alpha"] for br in result["batch_results"]]
    assert all(a < 1.0 for a in alphas)
    # Monotonic decrease in alpha as batch size increases
    for i in range(len(alphas) - 1):
        assert alphas[i] > alphas[i + 1]


def test_factorized_engine_ccf_scaling():
    result = run_stage56_part2()
    ccfs = [br["Factorized_Engine_CCF"] for br in result["batch_results"]]
    assert all(c > 1.0 for c in ccfs)
    # Monotonic increase in engine CCF as batch size increases
    for i in range(len(ccfs) - 1):
        assert ccfs[i] < ccfs[i + 1]
