"""Test suite for Stage 61: Pass 2 Message-Schedule Factorization.

Verifies exactness, Pass 2 schedule expansion bit-for-bit match, CCF metrics,
and zero mismatches across all candidate evaluations.
"""

from __future__ import annotations

import pytest

from research.stage61.stage61_pass2_schedule import (
    BATCH_SIZES,
    SIX_REAL_HEADERS_HEX,
    expand_pass2_schedule_canonical,
    expand_pass2_schedule_factorized,
    run_stage61,
)


def test_stage61_headers_and_batch_sizes():
    """Verify that Stage 61 tests 6 real Bitcoin headers and batch sizes up to N=4096."""
    assert len(SIX_REAL_HEADERS_HEX) == 6
    assert BATCH_SIZES == [16, 64, 256, 1024, 4096]


def test_stage61_pass2_schedule_expansion_exactness():
    """Test that factorized Pass 2 schedule expansion matches canonical expansion bit-for-bit across all 64 words."""
    dummy_digest = bytes(range(32))
    U_canon, canon_ops = expand_pass2_schedule_canonical(dummy_digest)
    U_fact, fact_ops = expand_pass2_schedule_factorized(dummy_digest)

    assert U_fact == U_canon
    assert canon_ops == 672
    assert fact_ops == 588
    assert (canon_ops - fact_ops) == 84


def test_stage61_full_run_and_metrics():
    """Test full Stage 61 evaluation and verify metrics, CCF, scaling alpha, and zero mismatches."""
    results = run_stage61()

    agg = results["aggregate"]
    assert agg["exactness"] is True
    assert agg["total_reconstruction_mismatches"] == 0
    assert agg["total_state_mismatches"] == 0
    assert agg["total_digest_mismatches"] == 0
    assert agg["total_predicate_mismatches"] == 0
    assert agg["total_FP"] == 0
    assert agg["total_FN"] == 0

    assert agg["pass1_chunk2_gross_ops_saved_per_candidate"] == 151
    assert agg["pass2_gross_ops_saved_per_candidate"] == 84
    assert agg["total_gross_ops_saved_per_candidate"] == 235
    assert agg["header_setup_ops"] == 57

    assert agg["canonical_baseline_candidate_ops"] == 4688
    assert agg["stage61_candidate_ops"] == 4453

    # Check CCF vs baseline (~ 1.05276334x)
    assert agg["max_engine_ccf_vs_baseline"] == pytest.approx(1.05276334, abs=1e-5)
    # Check scaling alpha (< 1.0)
    assert agg["asymptotic_alpha"] < 1.0
