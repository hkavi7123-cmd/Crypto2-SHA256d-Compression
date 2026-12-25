"""Focused exactness and scaling tests for Stage 55 Part 2.

Tests the message-schedule factorization W[16]/W[17] across 6 real Bitcoin headers
and 5 batch sizes (16, 64, 256, 1024, 4096).
"""

from __future__ import annotations

import pytest

from research.stage55.part2.stage55_part2_schedule_scaling import (
    BATCH_SIZES,
    SIX_REAL_HEADERS_HEX,
    run_stage55_part2,
)


@pytest.fixture(scope="module")
def part2_result():
    """Run the full Part 2 analysis once for all tests."""
    return run_stage55_part2()


# ── Header coverage ─────────────────────────────────────────────────────

def test_six_headers_tested(part2_result):
    """Verify all 6 Bitcoin headers are evaluated."""
    agg = part2_result["aggregate"]
    assert agg["headers_tested"] == 6
    assert len(SIX_REAL_HEADERS_HEX) == 6


def test_all_batch_sizes_tested(part2_result):
    """Verify all 5 batch sizes are evaluated."""
    agg = part2_result["aggregate"]
    assert agg["batch_sizes_tested"] == [16, 64, 256, 1024, 4096]
    assert len(part2_result["batch_results"]) == 5


def test_total_candidates(part2_result):
    """Total candidates = 6 headers * sum(batch_sizes)."""
    agg = part2_result["aggregate"]
    expected = 6 * sum(BATCH_SIZES)  # 6 * (16+64+256+1024+4096) = 6 * 5456 = 32736
    assert agg["total_candidate_evaluations"] == expected


# ── Zero-mismatch integrity ─────────────────────────────────────────────

def test_zero_reconstruction_mismatches(part2_result):
    """Every factorized W[0..63] must exactly match the canonical schedule."""
    agg = part2_result["aggregate"]
    assert agg["total_reconstruction_mismatches"] == 0


def test_zero_state_mismatches(part2_result):
    """All round-by-round state traces must match the engine reference."""
    agg = part2_result["aggregate"]
    assert agg["total_state_mismatches"] == 0


def test_zero_digest_mismatches(part2_result):
    """Every factorized SHA-256d digest must match independent oracle."""
    agg = part2_result["aggregate"]
    assert agg["total_digest_mismatches"] == 0


def test_zero_predicate_mismatches(part2_result):
    """PoW predicate evaluation must agree with oracle for every candidate."""
    agg = part2_result["aggregate"]
    assert agg["total_predicate_mismatches"] == 0


def test_zero_false_positives_and_negatives(part2_result):
    agg = part2_result["aggregate"]
    assert agg["total_FP"] == 0
    assert agg["total_FN"] == 0


def test_exact_flag(part2_result):
    agg = part2_result["aggregate"]
    assert agg["exact"] is True


# ── Per-batch-size correctness ──────────────────────────────────────────

def test_each_batch_exact(part2_result):
    """Each batch size individually reports exact=True and zero mismatches."""
    for br in part2_result["batch_results"]:
        assert br["exact"] is True
        assert br["schedule_reconstruction_mismatches"] == 0
        assert br["state_mismatches"] == 0
        assert br["digest_mismatches"] == 0
        assert br["FP"] == 0
        assert br["FN"] == 0


def test_candidates_per_batch(part2_result):
    for i, bs in enumerate(BATCH_SIZES):
        br = part2_result["batch_results"][i]
        assert br["candidates_per_batch"] == bs
        assert br["total_candidates"] == 6 * bs
        assert br["headers_tested"] == 6


# ── Operation accounting ────────────────────────────────────────────────

def test_gross_operations_eliminated(part2_result):
    """Gross eliminated = total_candidates * 28 for each batch size."""
    for i, bs in enumerate(BATCH_SIZES):
        br = part2_result["batch_results"][i]
        expected_gross = 6 * bs * 28
        assert br["gross_operations_eliminated"] == expected_gross


def test_net_operations_eliminated(part2_result):
    """Net = gross - setup. Setup = 6 headers * 28 ops = 168."""
    for i, bs in enumerate(BATCH_SIZES):
        br = part2_result["batch_results"][i]
        expected_net = 6 * bs * 28 - 6 * 28
        assert br["net_operations_eliminated"] == expected_net
        assert br["net_operations_eliminated"] == br["gross_operations_eliminated"] - br["setup_overhead"]


def test_setup_overhead(part2_result):
    """Setup overhead = 6 headers * 28 ops = 168 for every batch size."""
    for br in part2_result["batch_results"]:
        assert br["setup_overhead"] == 6 * 28
        assert br["factorization_setup_operations"] == 6 * 28


def test_factorized_schedule_less_than_canonical(part2_result):
    """Factorized schedule work must be strictly less than canonical schedule work."""
    for br in part2_result["batch_results"]:
        assert br["factorized_schedule_work"] < br["canonical_schedule_work"]


def test_factorized_engine_less_than_baseline(part2_result):
    """Factorized full SHA-256d work must be strictly less than canonical baseline."""
    for br in part2_result["batch_results"]:
        assert br["full_sha256d_factorized_work"] < br["full_sha256d_baseline_work"]


# ── CCF and Alpha ───────────────────────────────────────────────────────

def test_alpha_below_one(part2_result):
    """Measured alpha < 1 for all batch sizes (genuine work reduction)."""
    for br in part2_result["batch_results"]:
        assert br["measured_alpha"] < 1.0


def test_engine_ccf_above_one(part2_result):
    """Engine CCF > 1 for all batch sizes."""
    for br in part2_result["batch_results"]:
        assert br["Factorized_Engine_CCF"] > 1.0


def test_alpha_decreases_with_batch_size(part2_result):
    """Alpha should decrease (improve) as batch size increases."""
    alphas = [br["measured_alpha"] for br in part2_result["batch_results"]]
    for i in range(len(alphas) - 1):
        assert alphas[i] >= alphas[i + 1], (
            f"Alpha did not decrease: N={BATCH_SIZES[i]} alpha={alphas[i]:.6f} "
            f"vs N={BATCH_SIZES[i+1]} alpha={alphas[i+1]:.6f}"
        )


def test_ccf_increases_with_batch_size(part2_result):
    """Engine CCF should increase as batch size grows."""
    ccfs = [br["Factorized_Engine_CCF"] for br in part2_result["batch_results"]]
    for i in range(len(ccfs) - 1):
        assert ccfs[i] <= ccfs[i + 1], (
            f"CCF did not increase: N={BATCH_SIZES[i]} ccf={ccfs[i]:.6f} "
            f"vs N={BATCH_SIZES[i+1]} ccf={ccfs[i+1]:.6f}"
        )


def test_no_sublinear_or_100x_claim(part2_result):
    """The factorization provides modest savings; ensure CCF stays modest."""
    agg = part2_result["aggregate"]
    # 2 out of 48 schedule words factorized -> max ~4.2% schedule saving
    # Full SHA-256d has compression rounds + feed-forward beyond schedule
    # So overall CCF should be close to 1.0, not 100x
    assert agg["max_engine_ccf"] < 1.1  # well under 100x
    assert agg["asymptotic_alpha"] > 0.99  # modest reduction


# ── Aggregate consistency ───────────────────────────────────────────────

def test_aggregate_cumulative_net(part2_result):
    """Aggregate net eliminated = sum of per-batch net eliminated."""
    agg = part2_result["aggregate"]
    expected = sum(br["net_operations_eliminated"] for br in part2_result["batch_results"])
    assert agg["cumulative_net_operations_eliminated"] == expected


def test_per_header_records_present(part2_result):
    """Each batch result should have 6 header scaling records."""
    for br in part2_result["batch_results"]:
        assert len(br["header_scaling_records"]) == 6


def test_header_names_include_genesis_and_block1(part2_result):
    """Genesis and Block 1 headers must be among the tested headers."""
    for br in part2_result["batch_results"]:
        names = {hr["template_name"] for hr in br["header_scaling_records"]}
        assert "genesis" in names
        assert "block1" in names
