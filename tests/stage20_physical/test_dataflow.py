"""
Unit tests for stage20_physical/dataflow.py
"""

from stage20_physical.dataflow import DataMovementExperiment

def test_data_movement_experiment():
    exp = DataMovementExperiment()
    res = exp.compare_all_versions(n=1024)
    assert res["comparisons"]["exactness_verified"] is True
    # Verify memory traffic reduction of Version B vs Version A (32 bytes vs 8 bytes = 4.0x)
    assert res["comparisons"]["memory_traffic_reduction_ratio_b"] == 4.0
    assert "version_a_high_traffic" in res
    assert "version_b_reordered_locality" in res
    assert "version_c_batched_reuse" in res
    assert "version_d_vectorized" in res
