"""Comprehensive audit test enforcing ZERO False Negatives and ZERO False Positives on exact pipelines."""

from ..track04_threshold_filters.filter_composer import CascadedTargetPipeline
from ..oracle.oracle import Stage14Oracle, GENESIS_HEADER_76
from ..oracle.oracle_vectors import GENESIS_TARGET_INT, GENESIS_NONCE, TARGET_EASY


def test_zero_fp_fn_winning_nonce():
    """Validates that winning Genesis nonce is never rejected (FN=0) and non-solutions are never marked valid (FP=0)."""
    pipeline = CascadedTargetPipeline(GENESIS_HEADER_76, GENESIS_TARGET_INT)
    oracle = Stage14Oracle(GENESIS_HEADER_76)

    # Test set: winning nonce, boundary nonces, and sequential nonces
    candidates = [
        GENESIS_NONCE,
        0, 1, 2, 3, 100, 1000, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF
    ]

    for n in candidates:
        survived, is_valid, _ = pipeline.evaluate_candidate(n)
        oracle_valid = oracle.evaluate_pow_reference(n, GENESIS_TARGET_INT)

        # 0 False Negatives: If oracle says valid, filter MUST NOT eliminate it!
        if oracle_valid:
            assert survived is True, f"False Negative detected for nonce {n}!"
            assert is_valid is True, f"Valid nonce {n} not marked valid!"

        # 0 False Positives: If oracle says invalid, pipeline MUST NOT claim valid!
        if not oracle_valid:
            assert is_valid is False, f"False Positive detected for nonce {n}!"


def test_zero_fn_across_easy_target():
    """Under an easy target where many nonces are valid, ensures 0 FN across all candidates."""
    pipeline = CascadedTargetPipeline(GENESIS_HEADER_76, TARGET_EASY)
    oracle = Stage14Oracle(GENESIS_HEADER_76)

    test_candidates = list(range(200))
    for n in test_candidates:
        survived, is_valid, _ = pipeline.evaluate_candidate(n)
        oracle_valid = oracle.evaluate_pow_reference(n, TARGET_EASY)

        if oracle_valid:
            assert survived is True
            assert is_valid is True
        else:
            assert is_valid is False
