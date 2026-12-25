"""Test suite for Stage 62: Pass 1 Chunk 2 Early Round Specialization.

Verifies exactness, early compression round precomputation states, CCF metrics,
and zero mismatches across all candidate evaluations.
"""

from __future__ import annotations

import pytest

from research.stage44.sha256_engine import prepare_midstate
from research.stage57.part1.stage57_part1_second_order_schedule import expand_schedule_canonical
from research.stage62.stage62_early_rounds import (
    BATCH_SIZES,
    SIX_REAL_HEADERS_HEX,
    precompute_chunk2_early_rounds,
    run_stage62,
    sha256_compress_chunk2_stage62,
)


def test_stage62_headers_and_batch_sizes():
    """Verify that Stage 62 tests 6 real Bitcoin headers and batch sizes up to N=4096."""
    assert len(SIX_REAL_HEADERS_HEX) == 6
    assert BATCH_SIZES == [16, 64, 256, 1024, 4096]


def test_stage62_early_rounds_precomputation_exactness():
    """Test that precomputed early compression rounds match canonical compression states bit-for-bit."""
    header76 = bytes.fromhex(SIX_REAL_HEADERS_HEX[0][:152])
    midstate = prepare_midstate(header76)
    nonce = 123456

    early_precomps, setup_ops = precompute_chunk2_early_rounds(header76)
    W_canon, _ = expand_schedule_canonical(header76, nonce)

    final_state, trace, round_ops = sha256_compress_chunk2_stage62(midstate, W_canon, early_precomps)

    from research.stage57.part1.stage57_part1_second_order_schedule import sha256_compress
    canon_final, canon_trace = sha256_compress(midstate, W_canon)

    assert final_state == canon_final
    assert trace == canon_trace
    assert setup_ops == 100
    assert round_ops == 1571  # 3 + (60 * 26) + 8 = 1571 ops (101 ops saved)


def test_stage62_full_run_and_metrics():
    """Test full Stage 62 evaluation and verify metrics, CCF, scaling alpha, and zero mismatches."""
    results = run_stage62()

    agg = results["aggregate"]
    assert agg["exactness"] is True
    assert agg["total_reconstruction_mismatches"] == 0
    assert agg["total_state_mismatches"] == 0
    assert agg["total_digest_mismatches"] == 0
    assert agg["total_predicate_mismatches"] == 0
    assert agg["total_FP"] == 0
    assert agg["total_FN"] == 0

    assert agg["pass1_chunk2_schedule_gross_ops_saved"] == 151
    assert agg["pass2_schedule_gross_ops_saved"] == 84
    assert agg["chunk2_early_rounds_gross_ops_saved"] == 101
    assert agg["total_gross_ops_saved_per_candidate"] == 336
    assert agg["total_header_setup_ops"] == 157

    assert agg["canonical_baseline_candidate_ops"] == 4688
    assert agg["stage62_candidate_ops"] == 4352

    # Check CCF vs baseline (~ 1.07720588x)
    assert agg["max_engine_ccf_vs_baseline"] == pytest.approx(1.07720588, abs=1e-4)
    # Check scaling alpha (< 1.0)
    assert agg["asymptotic_alpha"] < 1.0
