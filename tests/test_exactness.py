"""Unit tests for Exactness Framework."""

import sys
import os
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from entropy.exactness import ExactnessValidator


def test_integer_exactness_validator():
    val = ExactnessValidator("INTEGER")
    assert val.verify_pair(0x12345678, 0x12345678) is True
    assert val.verify_pair(0x12345678, 0x12345679) is False
    assert val.mismatches == 1
    assert val.is_exact() is False


def test_predicate_exactness_validator():
    val = ExactnessValidator("INTEGER")
    # Reference True, Candidate False -> False Negative
    assert val.verify_pair(True, False, is_predicate=True) is False
    assert val.fn == 1
    # Reference False, Candidate True -> False Positive
    assert val.verify_pair(False, True, is_predicate=True) is False
    assert val.fp == 1


def test_float_exactness_validator():
    val = ExactnessValidator("FLOAT", float_atol=1e-6)
    assert val.verify_pair(1.0000001, 1.0000002) is True
    assert val.verify_pair(1.0, 1.1) is False
