"""Tests for Stage 19 ESEG Scaling and Marginal Cost.
"""

import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from stage19_eseg.baselines import (
    ORIGINAL_STAGE10_REFERENCE_OPS,
    STAGE10_OPTIMIZED_EFFECTIVE_OPS,
    fit_power_law_alpha,
    compute_marginal_cost
)
from stage19_eseg.benchmark import run_scaling_benchmark
from stage19_eseg.workloads import execute_workload_b, execute_workload_d, execute_workload_j


def test_power_law_alpha_fitting():
    # Linear data: C(N) = 10 * N -> alpha = 1.0
    ns = [100, 200, 400, 800]
    costs = [1000, 2000, 4000, 8000]
    alpha = fit_power_law_alpha(ns, costs)
    assert abs(alpha - 1.0) < 1e-6
    
    # Sublinear data: C(N) = 10 * sqrt(N) -> alpha = 0.5
    costs_sub = [100, 141.42, 200, 282.84]
    alpha_sub = fit_power_law_alpha(ns, costs_sub)
    assert abs(alpha_sub - 0.5) < 0.01


def test_marginal_cost_computation():
    mu = compute_marginal_cost(c_n=1000, c_next=1400, delta_n=100)
    assert mu == 4.0


def test_workload_b_scaling():
    res = run_scaling_benchmark(execute_workload_b, batch_sizes=[1024, 4096, 16384])
    assert abs(res["alpha_fit"] - 1.0) < 0.01
    assert res["asymptotic_rc"] > 0


def test_workload_j_sha256d_scaling():
    res = run_scaling_benchmark(execute_workload_j, batch_sizes=[64, 256, 1024])
    assert abs(res["alpha_fit"] - 1.0) < 1e-6
    assert res["asymptotic_marginal_cost"] == 3088.0
