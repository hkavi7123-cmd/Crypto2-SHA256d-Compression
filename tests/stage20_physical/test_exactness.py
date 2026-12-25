"""
Unit and integration tests for stage20_physical/validation.py
"""

from stage20_physical.validation import ExactnessValidator

def test_exactness_all_workloads():
    validator = ExactnessValidator()
    results = validator.validate_all_workloads()
    assert results["all_passed"] is True
    assert results["mismatches"] == 0
    assert results["false_positives"] == 0
    assert results["false_negatives"] == 0
    for w_name, w_res in results["workloads"].items():
        assert w_res["passed"] is True, f"Failed exactness on {w_name}"
