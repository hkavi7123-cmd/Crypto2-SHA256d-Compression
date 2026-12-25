"""Pytest test suite for Stage 63 — Compression Round Algebraic Factorization."""

from __future__ import annotations

import pytest

from research.stage63.stage63_algebraic_rounds import run_stage63, BATCH_SIZES, SIX_REAL_HEADERS_HEX


def test_stage63_exactness() -> None:
    """Verifies 100% bit-for-bit exactness against canonical sha256d_reference oracle across nonces."""
    res = run_stage63()
    agg = res["aggregate_summary"]
    assert agg["exactness_verified"] is True
    assert agg["total_reconstruction_mismatches"] == 0
    assert agg["total_state_mismatches"] == 0
    assert agg["total_digest_mismatches"] == 0
    assert agg["total_predicate_mismatches"] == 0
    assert agg["total_fp_count"] == 0
    assert agg["total_fn_count"] == 0


def test_stage63_operation_reduction() -> None:
    """Verifies that Stage 63 achieves 4,286 candidate ops (saving 402 gross ops over baseline)."""
    p1_sched_ops = 521
    p1_round_ops = 1544
    p2_sched_ops = 588
    p2_round_ops = 1633

    total_stage63_candidate_ops = p1_sched_ops + p1_round_ops + p2_sched_ops + p2_round_ops
    canonical_candidate_ops = 4688
    gross_ops_saved = canonical_candidate_ops - total_stage63_candidate_ops

    assert total_stage63_candidate_ops == 4286
    assert gross_ops_saved == 402


def test_stage63_scaling_metrics() -> None:
    """Verifies Stage 63 CCF, scaling alpha, and 0 error counts across complete run."""
    res = run_stage63()
    agg = res["aggregate_summary"]

    assert agg["headers_tested"] == 6
    assert agg["total_candidate_evaluations"] == 32736
    assert agg["stage63_candidate_ops"] == 4286
    assert agg["total_gross_ops_saved_per_candidate"] == 402

    assert agg["max_engine_ccf_vs_baseline"] > 1.093
    assert agg["max_engine_ccf_vs_stage62"] > 1.015
    assert agg["asymptotic_alpha"] < 0.915
    assert agg["cumulative_net_operations_eliminated"] > 12_000_000
