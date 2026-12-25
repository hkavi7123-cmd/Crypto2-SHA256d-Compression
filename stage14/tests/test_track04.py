"""Tests for Track 04: Exact Target-Specific Filters."""

from ..track04_threshold_filters.word_filters import TargetWordFilter, get_hash2_msw_from_e60
from ..track04_threshold_filters.filter_composer import CascadedTargetPipeline
from ..oracle.oracle import Stage14Oracle, GENESIS_HEADER_76
from ..oracle.oracle_vectors import (
    GENESIS_TARGET_INT, GENESIS_NONCE, TARGET_EASY
)


def test_hash2_round60_early_abort_math():
    oracle = Stage14Oracle(GENESIS_HEADER_76)
    pipeline = CascadedTargetPipeline(GENESIS_HEADER_76, GENESIS_TARGET_INT)

    # Winning nonce must survive and be valid
    survived, is_valid, ops = pipeline.evaluate_candidate(GENESIS_NONCE)
    assert survived is True
    assert is_valid is True

    # Failed nonces should be pruned with early abort
    survived_0, is_valid_0, ops_0 = pipeline.evaluate_candidate(0)
    assert is_valid_0 is False
    assert survived_0 is False
    assert ops_0 < 3472  # Early abort saved operations!


def test_cascaded_pipeline_domain():
    pipeline = CascadedTargetPipeline(GENESIS_HEADER_76, GENESIS_TARGET_INT)
    test_pool = [GENESIS_NONCE, 1, 2, 3, 4]
    res = pipeline.evaluate_domain(test_pool)

    assert res["is_exact"] is True
    assert res["false_negatives"] == 0
    assert res["valid_pow_count"] == 1
    assert res["candidates_passed"] == 1
    assert res["candidates_rejected"] == 4
