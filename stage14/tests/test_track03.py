"""Tests for Track 03: SAT/SMT Necessary Conditions."""

from ..track03_sat_smt.filter_generator import FilterGenerator
from ..track03_sat_smt.filter_validator import FilterValidator
from ..oracle.oracle import Stage14Oracle, GENESIS_HEADER_76
from ..oracle.oracle_vectors import TARGET_EASY


def test_pass_all_filter():
    oracle = Stage14Oracle(GENESIS_HEADER_76)
    validator = FilterValidator(oracle)
    pass_all = FilterGenerator.get_pass_all_filter()

    res = validator.validate_filter(pass_all, list(range(100)), TARGET_EASY)
    assert res["is_exact"] is True
    assert res["false_negatives"] == 0
    assert res["classification"] == "EXACT"


def test_heuristic_filter_fails_exactness():
    oracle = Stage14Oracle(GENESIS_HEADER_76)
    validator = FilterValidator(oracle)
    lsb_filter = FilterGenerator.get_heuristic_lsb_filter()

    res = validator.validate_filter(lsb_filter, list(range(200)), TARGET_EASY)
    # Target easy has solutions on odd nonces, so false negatives > 0
    assert res["false_negatives"] > 0
    assert res["is_exact"] is False
    assert res["classification"] == "INVALID"
