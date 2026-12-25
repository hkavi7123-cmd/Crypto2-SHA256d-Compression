"""Unit tests for Semantic Signatures in ENTROPY-IR."""

import sys
import os
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from entropy.signatures import compute_semantic_signature
from entropy.operations import OpType
from entropy.values import Value


def test_signature_determinism_and_types():
    v1 = Value("V1", "UINT32", 32, 10)
    v2 = Value("V2", "UINT32", 32, 20)

    sig1 = compute_semantic_signature(OpType.ADD, [v1, v2], [100], "UINT32", 32)
    sig2 = compute_semantic_signature(OpType.ADD, [v1, v2], [100], "UINT32", 32)
    sig3 = compute_semantic_signature(OpType.ADD, [v1, v2], [200], "UINT32", 32)

    assert sig1 == sig2, "Same inputs and constants must produce identical signature"
    assert sig1 != sig3, "Different constants must produce distinct signatures"


def test_signature_commutativity():
    v_a = Value("VA", "UINT32", 32, 1)
    v_b = Value("VB", "UINT32", 32, 2)

    # ADD is commutative
    sig_add1 = compute_semantic_signature(OpType.ADD, [v_a, v_b], [])
    sig_add2 = compute_semantic_signature(OpType.ADD, [v_b, v_a], [])
    assert sig_add1 == sig_add2

    # SUB is not commutative
    sig_sub1 = compute_semantic_signature(OpType.SUB, [v_a, v_b], [])
    sig_sub2 = compute_semantic_signature(OpType.SUB, [v_b, v_a], [])
    assert sig_sub1 != sig_sub2
