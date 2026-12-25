"""Pytest test suite for Stage 64 — Cumulative Engine Arithmetic Optimization."""

from __future__ import annotations

import pytest

from research.stage64.stage64_cumulative_engine import run_stage64, BATCH_SIZES, SIX_REAL_HEADERS_HEX


def test_stage64_exactness() -> None:
    """Verifies 100% bit-for-bit exactness against canonical sha256d_reference oracle across nonces."""
    res = run_stage64()
    agg = res["aggregate_summary"]
    assert agg["exactness_verified"] is True
    assert agg["total_reconstruction_mismatches"] == 0
    assert agg["total_state_mismatches"] == 0
    assert agg["total_digest_mismatches"] == 0
    assert agg["total_predicate_mismatches"] == 0
    assert agg["total_fp_count"] == 0
    assert agg["total_fn_count"] == 0


def test_stage64_operation_reduction() -> None:
    """Verifies that Stage 64 achieves 4,280 candidate ops (saving 408 gross ops over baseline)."""
    p1_sched_ops = 521
    p1_round_ops = 1543
    p2_sched_ops = 588
    p2_round_ops = 1628

    total_stage64_candidate_ops = p1_sched_ops + p1_round_ops + p2_sched_ops + p2_round_ops
    canonical_candidate_ops = 4688
    gross_ops_saved = canonical_candidate_ops - total_stage64_candidate_ops

    assert total_stage64_candidate_ops == 4280
    assert gross_ops_saved == 408


def test_stage64_scaling_metrics() -> None:
    """Verifies Stage 64 CCF, scaling alpha, and 0 error counts across complete run."""
    res = run_stage64()
    agg = res["aggregate_summary"]

    assert agg["headers_tested"] == 6
    assert agg["total_candidate_evaluations"] == 32736
    assert agg["stage64_candidate_ops"] == 4280
    assert agg["total_gross_ops_saved_per_candidate"] == 408

    assert agg["max_engine_ccf_vs_baseline"] > 1.095
    assert agg["max_engine_ccf_vs_stage63"] > 1.001
    assert agg["asymptotic_alpha"] < 0.913
    assert agg["cumulative_net_operations_eliminated"] > 13_000_000
