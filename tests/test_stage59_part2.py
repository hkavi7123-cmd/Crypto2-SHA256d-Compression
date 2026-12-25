"""Test suite for Stage 59 Part 2: Residual Operator Compression (Transition Operator).

Verifies exactness, transition operator constructions (1 through 4), OAF, CCF,
and falsification audit for Stage 59 Part 2.
"""

from __future__ import annotations

import pytest

from research.stage59.part2.stage59_part2_transition_operator import (
    BATCH_SIZES,
    BLOCK_SIZES_K,
    SIX_REAL_HEADERS_HEX,
    run_stage59_part2_transition_operator,
)


def test_stage59_part2_headers_and_batch_sizes():
    """Verify that Stage 59 Part 2 tests 6 real Bitcoin headers, batch sizes up to N=4096, and block sizes k."""
    assert len(SIX_REAL_HEADERS_HEX) == 6
    assert BATCH_SIZES == [16, 64, 256, 1024, 4096]
    assert BLOCK_SIZES_K == [2, 4, 8, 16]


def test_stage59_part2_full_run_and_falsification():
    """Test full Stage 59 Part 2 transition operator execution and verify exactness and falsification report."""
    results = run_stage59_part2_transition_operator()

    agg = results["aggregate"]
    assert agg["exactness"] is True
    assert agg["total_reconstruction_mismatches"] == 0
    assert agg["total_state_mismatches"] == 0
    assert agg["total_digest_mismatches"] == 0
    assert agg["total_predicate_mismatches"] == 0
    assert agg["total_FP"] == 0
    assert agg["total_FN"] == 0

    assert agg["average_OAF"] == pytest.approx(1.0, abs=1e-4)

    # Verify all 4 constructions are marked unsuccessful for additional compression
    assert agg["construction_1_successful"] is False
    assert agg["construction_2_successful"] is False
    assert agg["construction_3_successful"] is False
    assert agg["construction_4_successful"] is False
    assert agg["overall_roc_part2_hypothesis_supported"] is False

    assert "FALSIFIED" in results["falsification_report"]
