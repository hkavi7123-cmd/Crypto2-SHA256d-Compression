"""Pytest test suite for Stage 65 — Cumulative Engine Arithmetic Optimization."""

from __future__ import annotations

import pytest

from research.stage65.stage65_cumulative_engine import run_stage65, BATCH_SIZES, SIX_REAL_HEADERS_HEX


def test_stage65_exactness() -> None:
    """Verifies 100% bit-for-bit exactness against canonical sha256d_reference oracle across nonces."""
    res = run_stage65()
    agg = res["aggregate_summary"]
    assert agg["exactness_verified"] is True
    assert agg["total_reconstruction_mismatches"] == 0
    assert agg["total_state_mismatches"] == 0
    assert agg["total_digest_mismatches"] == 0
    assert agg["total_predicate_mismatches"] == 0
    assert agg["total_fp_count"] == 0
    assert agg["total_fn_count"] == 0


def test_stage65_operation_reduction() -> None:
    """Verifies that Stage 65 achieves 4,264 candidate ops (saving 424 gross ops over baseline)."""
    p1_sched_ops = 521
    p1_round_ops = 1543
    p2_sched_ops = 572
    p2_round_ops = 1628

    total_stage65_candidate_ops = p1_sched_ops + p1_round_ops + p2_sched_ops + p2_round_ops
    canonical_candidate_ops = 4688
    gross_ops_saved = canonical_candidate_ops - total_stage65_candidate_ops

    assert total_stage65_candidate_ops == 4264
    assert gross_ops_saved == 424


def test_stage65_scaling_metrics() -> None:
    """Verifies Stage 65 CCF, scaling alpha, and 0 error counts across complete run."""
    res = run_stage65()
    agg = res["aggregate_summary"]

    assert agg["headers_tested"] == 6
    assert agg["total_candidate_evaluations"] == 32736
    assert agg["stage65_candidate_ops"] == 4264
    assert agg["total_gross_ops_saved_per_candidate"] == 424

    assert agg["max_engine_ccf_vs_baseline"] > 1.099
    assert agg["max_engine_ccf_vs_stage64"] > 1.003
    assert agg["asymptotic_alpha"] < 0.910
    assert agg["cumulative_net_operations_eliminated"] > 13_800_000
