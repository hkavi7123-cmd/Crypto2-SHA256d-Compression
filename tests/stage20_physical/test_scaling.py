"""
Unit tests for stage20_physical/benchmark.py
"""

from stage20_physical.benchmark import (
    PhysicalScalingBenchmark,
    fit_power_law_alpha
)

def test_fit_power_law_alpha():
    n_vals = [1024, 4096, 16384, 65536]
    # Linear cost
    c_vals = [10240, 40960, 163840, 655360]
    alpha, _, r2 = fit_power_law_alpha(n_vals, c_vals)
    assert abs(alpha - 1.0) < 1e-4
    assert r2 > 0.999

def test_benchmark_workload_j():
    bench = PhysicalScalingBenchmark()
    # Test on small batch sizes for speed
    res = bench.benchmark_workload_j(batch_sizes=[1024, 4096])
    assert len(res["scaling_points"]) == 2
    assert "alpha_instructions" in res
    assert "alpha_energy" in res
    assert abs(res["alpha_instructions"] - 1.0) < 1e-4

def test_evaluate_10e9_target():
    bench = PhysicalScalingBenchmark()
    res = bench.benchmark_workload_j(batch_sizes=[1024, 4096])
    audit = bench.evaluate_10e9_target(res)
    assert audit["target_achieved"] is False
    assert audit["verdict"] == "TARGET_10E9_NOT_REACHED"

def test_evaluate_16gb_device_model():
    bench = PhysicalScalingBenchmark()
    model = bench.evaluate_16gb_device_model()
    assert "device_hardware" in model
    assert "server_comparison" in model
    assert model["server_comparison"]["can_16gb_pc_replace_server_farm"] is False
