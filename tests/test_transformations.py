"""Unit tests for Transformation Evaluation & Metrics."""

import sys
import os
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from entropy.metrics import compute_compression_metrics, compute_marginal_cost, CompressionClassification


def test_compression_metrics_and_rejection():
    # Successful compression
    m_good = compute_compression_metrics(
        w_independent=100.0,
        w_shared=10.0,
        w_residual=40.0,
        w_construction=5.0,
        w_lookup=5.0,
        w_verification=2.0
    )
    assert m_good["ccr"] > 1.0
    assert m_good["classification"] == CompressionClassification.COMPRESSION_DEMONSTRATED.value

    # Rejected compression: C_total >= C_baseline
    m_bad = compute_compression_metrics(
        w_independent=100.0,
        w_shared=20.0,
        w_residual=70.0,
        w_construction=10.0,
        w_lookup=10.0,
        w_verification=5.0
    )
    assert m_bad["ccr"] < 1.0
    assert m_bad["classification"] == CompressionClassification.OVERHEAD_DOMINATED.value


def test_marginal_cost_metric():
    # Constant cost: C(N) = 3346 * N -> mu(N) = 1.0
    mu1 = compute_marginal_cost(c_n=3346*100, c_half_n=3346*50, n=100, c_single=3346)
    assert mu1 == 1.0

    # Sublinear cost: C(100) = 500, C(50) = 400 with C(1) = 10 -> delta = 100, expected = 50 * 10 = 500 -> mu = 0.2
    mu2 = compute_marginal_cost(c_n=500, c_half_n=400, n=100, c_single=10)
    assert mu2 == 0.2
