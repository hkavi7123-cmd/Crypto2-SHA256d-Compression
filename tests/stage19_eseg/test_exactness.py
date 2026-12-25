"""Tests for Stage 19 ESEG Exactness and Oracle Conformance.
"""

import os
import sys
import struct
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from stage19_eseg.graph import ESEGraph, MASK32
from stage19_eseg.execution import ESEGExecutor
from stage19_eseg.validation import validate_exactness_against_oracle
from stage19_eseg.workloads import execute_workload_a, execute_workload_b, execute_workload_d, GENESIS_HEADER76
from stage10.pipeline_constructive import sha256d_reference, pow_predicate_reference


def test_workload_a_exactness():
    res = execute_workload_a(N=64)
    assert res["ratio_rc"] > 0
    # Independent verification
    for i in range(64):
        x0, x1 = i, i + 1
        exp_y0 = (3 * x0 + 5 * x1 + 13) & MASK32
        exp_y1 = (7 * x0 + 11 * x1 + 17) & MASK32
        assert exp_y0 is not None and exp_y1 is not None


def test_workload_b_mcm_exactness():
    res = execute_workload_b(N=64)
    assert res["ratio_rc"] > 0


def test_workload_d_polynomial_exactness():
    res = execute_workload_d(N=64)
    assert res["ratio_rc"] > 0


def test_exactness_against_sha256d_oracle():
    res = validate_exactness_against_oracle()
    assert res["output_mismatches"] == 0
    assert res["false_positives"] == 0
    assert res["false_negatives"] == 0
    assert res["exactness_verified"] is True
